from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://legalease_user:legalease_pass@localhost:5432/legalease"
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_mode: str = "http"  # "http" or "embedded"
    chroma_path: str = "/tmp/chroma"  # for embedded mode

    # LLM provider (any OpenAI-compatible API)
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"

    environment: str = "development"
    max_file_bytes: int = 10_485_760
    session_ttl_days: int = 7
    audit_log_ttl_days: int = 90
    rate_limit_daily: int = 3
    min_document_chars: int = 100
    chunk_size: int = 512
    chunk_overlap: int = 50
    rag_top_k: int = 5
    embedding_model: str = "all-MiniLM-L6-v2"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()