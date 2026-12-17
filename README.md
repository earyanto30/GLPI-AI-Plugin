# GLPI AI Assistant (`glpiai` + FastAPI Backend)

A GLPI plugin (`glpiai/`) and FastAPI AI backend (`app/`) that adds a ChatGPT-style AI Assistant inside GLPI with live SSE streaming, SQLite chat history, image/PDF attachments, and 50+ GLPI ITSM/ITAM management tools.

## Features

- **GLPI-Native Plugin (`glpiai/`)**:
  - Top-level **AI Assistant** sidebar menu (`Chat` & `Settings`) with Tabler/Bootstrap UI.
  - Server-side PHP cURL proxy (`ajax/chat_stream.php`, `ajax/chat.php`, `ajax/conversations.php`, `ajax/upload.php`) — `api_key` and `backend_url` are never exposed to the browser.
  - Live SSE token streaming with tool-execution status badges and collapsible **Tools used** drawer.
  - Persistent SQLite chat history (auto-generated titles, rename, delete, and search).
  - Image & PDF upload/paste registered as native GLPI `Document`s (`glpi_documents`).
  - Zero-dependency Markdown & GFM table renderer with **Copy** (code blocks) and **Export CSV** (tables).
- **AI Backend (`app/`)**:
  - OpenAI-compatible tool-calling agent (`OpenAI`, `Ollama`, `vLLM`, `OpenRouter`, etc.).
  - Strict GLPI-only topic guardrail (`STRICT_GLPI_GUARDRAIL=true`).
  - **Tickets**: `list_tickets`, `get_ticket`, `list_ticket_metadata`, `create_ticket`, `update_ticket`, `add_ticket_followup`, `add_ticket_task`, `add_ticket_solution`, `assign_ticket`, `link_item_to_ticket`, `close_ticket`, `add_ticket_cost`, `update_ticket_cost`, `delete_ticket_cost`, `add_ticket_validation`, `respond_ticket_validation`, `link_ticket_relation`.
  - **Assets & Inventory (11 types)**: `search_assets`, `get_asset` (OS, disks, CPU/RAM/GPU/HDD, network ports/IPs, remote management, racks), `get_asset_summary`, `list_asset_metadata`, `search_by_ip_or_mac`, `get_installed_software`, `get_low_disk_assets`, `list_databases`, `assign_software_license`, `create_asset`, `update_asset`.
  - **Users, Groups & Profiles**: `search_users`, `get_user`, `update_user`, `manage_user_group`, `list_groups`, `list_profiles`, `get_user_tickets`.
  - **Documents**: `list_documents`, `attach_document`, `get_item_documents`, `detach_document`.
  - **ITIL & Management**: `list_itil_items`, `get_itil_item`, `create_itil_item`, `update_itil_item` (Problems, Changes, Projects), `list_contracts`, `create_contract`, `get_infocom`, `upsert_infocom`, `list_reservations`.
  - **Safe Read-Only SQL**: `list_tables`, `describe_table`, `run_readonly_sql` (blocks writes, DDL, and sensitive columns).

## Folder Structure

```text
.
├── app/                    # FastAPI AI backend
│   ├── skills/             # GLPI tool modules
│   ├── agent.py            # OpenAI-compatible streaming & tool loop
│   ├── config.py           # Environment configuration
│   ├── db.py               # MySQL/MariaDB helper
│   ├── history_db.py       # SQLite conversation datastore
│   └── main.py             # FastAPI endpoints (/health, /api/glpi-chat/stream, /api/conversations)
├── glpiai/                 # GLPI plugin (copy/mount to <glpi>/plugins/glpiai)
│   ├── ajax/
│   ├── inc/
│   ├── src/Controller/
│   ├── hook.php
│   └── setup.php
├── compose.example.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Quick Start

1. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your GLPI DB credentials, LLM API key, and BACKEND_API_KEY
   ```
2. **Start `ai-backend`**:
   ```bash
   docker compose -f compose.example.yml up -d --build
   ```
3. **Install the GLPI plugin**:
   - Copy `glpiai/` to `<your-glpi-root>/plugins/glpiai/`.
   - In GLPI, go to **Setup > Plugins > AI Assistant > Install > Enable** (or run `php bin/console plugin:install glpiai && php bin/console plugin:activate glpiai`).
   - Open **AI Assistant > Settings**, set **Backend Webhook/API URL** (e.g. `http://ai-backend:8000/api/glpi-chat`) and **Backend API Key** (matching `BACKEND_API_KEY`), and save.

## License

GPLv3+ — see [LICENSE](LICENSE).
