from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://legalease_user:legalease_pass@localhost:5432/legalease"
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_mode: str = "http"  # "http" or "embedded"
    chroma_path: str = "/tmp/chroma"  # for embedded mode
    mistral_api_key: str = ""
    environment: str = "development"
    max_file_bytes: int = 10_485_760
    session_ttl_days: int = 7
    audit_log_ttl_days: int = 90
    rate_limit_daily: int = 3
    min_document_chars: int = 100
    chunk_size: int = 512
    chunk_overlap: int = 50
    rag_top_k: int = 5
    llm_model: str = "mistral-large-latest"
    embedding_model: str = "all-MiniLM-L6-v2"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
