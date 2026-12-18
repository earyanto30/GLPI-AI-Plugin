import hmac
import json
from contextlib import asynccontextmanager
from typing import Iterator, Literal

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app import history_db
from app.agent import _is_llm_configured, generate_title, run_agent, run_agent_stream
from app.config import settings
from app.db import check_db
from app.skills import ALL_SKILL_NAMES, WEB_TOOLS, WRITE_TOOLS


@asynccontextmanager
async def lifespan(_app: FastAPI):
    history_db.init_db()
    yield


app = FastAPI(title="GLPI AI Backend", version="1.0.0", lifespan=lifespan)


class HistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AttachmentItem(BaseModel):
    document_id: int
    filename: str = ""
    mime: str = ""
    preview_url: str = ""


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: str | None = None
    attachments: list[AttachmentItem] = Field(default_factory=list)
    history: list[HistoryItem] = Field(default_factory=list)
    user_id: int = 0
    username: str = ""
    profile: str = ""
    enable_db_write: bool = True
    enable_web_search: bool = False
    is_retry: bool = False
    edit_message_id: int | None = None


class CreateConversationRequest(BaseModel):
    user_id: int
    username: str = ""
    title: str = "New Chat"


class RenameConversationRequest(BaseModel):
    user_id: int
    title: str = Field(..., min_length=1)


def _verify_bearer(authorization: str | None) -> None:
    if not settings.backend_api_key:
        return
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = authorization[7:].strip()
    if not hmac.compare_digest(token, settings.backend_api_key):
        raise HTTPException(status_code=401, detail="Invalid Bearer token")


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "db": check_db(),
        "llm_configured": _is_llm_configured(),
        "skills": ALL_SKILL_NAMES,
    }


@app.get("/api/skills")
def list_skills() -> dict[str, object]:
    read_skills = [s for s in ALL_SKILL_NAMES if s not in WRITE_TOOLS and s not in WEB_TOOLS]
    write_skills = sorted(WRITE_TOOLS)
    web_skills = sorted(WEB_TOOLS)
    return {
        "read": read_skills,
        "write": write_skills,
        "web": web_skills,
    }


@app.get("/api/conversations")
def list_conversations(
    user_id: int = Query(...),
    limit: int = Query(50, ge=1, le=200),
    q: str | None = Query(default=None),
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    _verify_bearer(authorization)
    return {"conversations": history_db.list_conversations(user_id=user_id, limit=limit, q=q)}


@app.post("/api/conversations")
def create_conversation(
    req: CreateConversationRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    _verify_bearer(authorization)
    conv = history_db.create_conversation(user_id=req.user_id, username=req.username, title=req.title)
    return {"conversation": conv}


@app.get("/api/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    user_id: int = Query(...),
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    _verify_bearer(authorization)
    data = history_db.get_conversation(conversation_id=conversation_id, user_id=user_id)
    if not data:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return data


@app.patch("/api/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: str,
    req: RenameConversationRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    _verify_bearer(authorization)
    conv = history_db.rename_conversation(conversation_id=conversation_id, user_id=req.user_id, title=req.title)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"conversation": conv}


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    user_id: int = Query(...),
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    _verify_bearer(authorization)
    deleted = history_db.delete_conversation(conversation_id=conversation_id, user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True, "id": conversation_id}


@app.post("/api/glpi-chat")
def glpi_chat(
    req: ChatRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    _verify_bearer(authorization)

    conv_id = req.conversation_id.strip() if req.conversation_id else None
    existing = history_db.get_conversation(conv_id, req.user_id) if conv_id else None
    is_new_conv = existing is None
    if not existing:
        created = history_db.create_conversation(user_id=req.user_id, username=req.username)
        conv_id = created["id"]

    att_dicts = [a.model_dump() for a in req.attachments]
    user_message_id: int | None = None
    edit_ctx = (
        history_db.prepare_edit(conv_id, req.user_id, req.edit_message_id, req.message)
        if (req.edit_message_id is not None and existing)
        else None
    )
    retry_ctx = (
        history_db.prepare_retry(conv_id, req.user_id)
        if (not edit_ctx and req.is_retry and existing)
        else None
    )
    if edit_ctx:
        user_message_id = int(edit_ctx["id"])
        if edit_ctx.get("attachments"):
            att_dicts = edit_ctx["attachments"]
        history = history_db.get_recent_history_before(conv_id, user_message_id, limit=20)
        llm_message = req.message
        if att_dicts:
            att_desc = ", ".join(f"Document #{a['document_id']} ({a['filename']}, {a['mime']})" for a in att_dicts)
            llm_message = f"{req.message}\n\n[Attached GLPI Documents: {att_desc}]"
        final_title = existing["conversation"]["title"]
    elif retry_ctx:
        user_message_id = int(retry_ctx["id"])
        retry_msg = str(retry_ctx["content"])
        if retry_ctx.get("attachments"):
            att_dicts = retry_ctx["attachments"]
        history = history_db.get_recent_history_before(conv_id, user_message_id, limit=20)
        llm_message = retry_msg
        if att_dicts:
            att_desc = ", ".join(f"Document #{a['document_id']} ({a['filename']}, {a['mime']})" for a in att_dicts)
            llm_message = f"{retry_msg}\n\n[Attached GLPI Documents: {att_desc}]"
        final_title = existing["conversation"]["title"]
    else:
        db_history = history_db.get_recent_history(conv_id, limit=20)
        history = db_history if db_history else [{"role": h.role, "content": h.content} for h in req.history]

        llm_message = req.message
        if att_dicts:
            att_desc = ", ".join(f"Document #{a['document_id']} ({a['filename']}, {a['mime']})" for a in att_dicts)
            llm_message = f"{req.message}\n\n[Attached GLPI Documents: {att_desc}]"

        user_saved = history_db.append_message(conv_id, "user", req.message, attachments=att_dicts)
        user_message_id = int(user_saved["id"])
        final_title = user_saved.get("title", "New Chat")

    result = run_agent(
        message=llm_message,
        history=history,
        user_id=req.user_id,
        username=req.username,
        profile=req.profile,
        enable_db_write=req.enable_db_write,
        enable_web_search=req.enable_web_search,
    )
    reply_text = str(result.get("reply", ""))
    history_db.append_message(
        conv_id,
        "assistant",
        reply_text,
        tool_calls=result.get("tool_calls") or [],
    )

    if is_new_conv:
        auto_title = generate_title(req.message, reply_text)
        if auto_title:
            history_db.rename_conversation(conv_id, req.user_id, auto_title)
            final_title = auto_title

    return {
        "conversation_id": conv_id,
        "title": final_title,
        "reply": reply_text,
        "tool_calls": result.get("tool_calls", []),
    }


def _sse(payload: dict[str, object]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@app.post("/api/glpi-chat/stream")
def glpi_chat_stream(
    req: ChatRequest,
    authorization: str | None = Header(default=None),
) -> StreamingResponse:
    _verify_bearer(authorization)

    conv_id = req.conversation_id.strip() if req.conversation_id else None
    existing = history_db.get_conversation(conv_id, req.user_id) if conv_id else None
    is_new_conv = existing is None
    if not existing:
        created = history_db.create_conversation(user_id=req.user_id, username=req.username)
        conv_id = created["id"]

    att_dicts = [a.model_dump() for a in req.attachments]
    user_message_id: int | None = None
    edit_ctx = (
        history_db.prepare_edit(conv_id, req.user_id, req.edit_message_id, req.message)
        if (req.edit_message_id is not None and existing)
        else None
    )
    retry_ctx = (
        history_db.prepare_retry(conv_id, req.user_id)
        if (not edit_ctx and req.is_retry and existing)
        else None
    )
    if edit_ctx:
        user_message_id = int(edit_ctx["id"])
        if edit_ctx.get("attachments"):
            att_dicts = edit_ctx["attachments"]
        history = history_db.get_recent_history_before(conv_id, user_message_id, limit=20)
        llm_message = req.message
        if att_dicts:
            att_desc = ", ".join(f"Document #{a['document_id']} ({a['filename']}, {a['mime']})" for a in att_dicts)
            llm_message = f"{req.message}\n\n[Attached GLPI Documents: {att_desc}]"
        conv_title = existing["conversation"]["title"]
    elif retry_ctx:
        user_message_id = int(retry_ctx["id"])
        retry_msg = str(retry_ctx["content"])
        if retry_ctx.get("attachments"):
            att_dicts = retry_ctx["attachments"]
        history = history_db.get_recent_history_before(conv_id, user_message_id, limit=20)
        llm_message = retry_msg
        if att_dicts:
            att_desc = ", ".join(f"Document #{a['document_id']} ({a['filename']}, {a['mime']})" for a in att_dicts)
            llm_message = f"{retry_msg}\n\n[Attached GLPI Documents: {att_desc}]"
        conv_title = existing["conversation"]["title"]
    else:
        db_history = history_db.get_recent_history(conv_id, limit=20)
        history = db_history if db_history else [{"role": h.role, "content": h.content} for h in req.history]

        llm_message = req.message
        if att_dicts:
            att_desc = ", ".join(f"Document #{a['document_id']} ({a['filename']}, {a['mime']})" for a in att_dicts)
            llm_message = f"{req.message}\n\n[Attached GLPI Documents: {att_desc}]"

        user_saved = history_db.append_message(conv_id, "user", req.message, attachments=att_dicts)
        user_message_id = int(user_saved["id"])
        conv_title = user_saved.get("title", "New Chat")

    def event_generator() -> Iterator[str]:
        yield _sse({"type": "meta", "conversation_id": conv_id, "title": conv_title, "user_message_id": user_message_id})
        try:
            for ev in run_agent_stream(
                message=llm_message,
                history=history,
                user_id=req.user_id,
                username=req.username,
                profile=req.profile,
                enable_db_write=req.enable_db_write,
                enable_web_search=req.enable_web_search,
            ):
                if ev.get("type") == "final":
                    reply = str(ev.get("reply", ""))
                    tcs = ev.get("tool_calls") or []
                    history_db.append_message(conv_id, "assistant", reply, tool_calls=tcs)
                    final_title = conv_title
                    if is_new_conv:
                        auto_title = generate_title(req.message, reply)
                        if auto_title:
                            history_db.rename_conversation(conv_id, req.user_id, auto_title)
                            final_title = auto_title
                    yield _sse(
                        {
                            "type": "done",
                            "conversation_id": conv_id,
                            "title": final_title,
                            "reply": reply,
                            "tool_calls": tcs,
                        }
                    )
                else:
                    yield _sse(ev)
        except Exception as exc:
            yield _sse({"type": "error", "error": str(exc)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
