import os


def _clean_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip().strip('"').strip("'")


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        self.db_host: str = _clean_env("GLPI_DB_HOST", "db")
        self.db_port: int = int(_clean_env("GLPI_DB_PORT", "3306"))
        self.db_name: str = _clean_env("GLPI_DB_NAME", "db_glpi")
        self.db_user: str = _clean_env("GLPI_DB_USER", "glpi")
        self.db_password: str = _clean_env("GLPI_DB_PASSWORD", "")

        self.llm_base_url: str = (
            _clean_env("OPENAI_BASE_URL")
            or _clean_env("LLM_BASE_URL", "https://api.openai.com/v1")
        ).rstrip("/")
        self.llm_api_key: str = _clean_env("OPENAI_API_KEY") or _clean_env("LLM_API_KEY")
        self.llm_model: str = (
            _clean_env("OPENSRE_MODEL")
            or _clean_env("OPENAI_MODEL")
            or _clean_env("LLM_MODEL", "gpt-4o-mini")
        )

        self.backend_api_key: str = _clean_env("BACKEND_API_KEY")
        self.max_tool_rounds: int = int(_clean_env("MAX_TOOL_ROUNDS", "20"))
        self.sqlite_path: str = _clean_env("SQLITE_DB_PATH", "/app/data/chat_history.db")
        self.strict_glpi_guardrail: bool = _clean_env("STRICT_GLPI_GUARDRAIL", "true").lower() not in ("0", "false", "no")


settings = Settings()
