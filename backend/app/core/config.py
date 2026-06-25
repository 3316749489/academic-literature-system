from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    # LLM API
    llm_api_base: str = "https://api.openai.com/v1"
    llm_api_key: str = "sk-xxx"
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    # Database paths
    data_dir: Path = Path(__file__).parent.parent.parent / "data"
    sqlite_path: Path = data_dir / "literature.db"
    lancedb_path: Path = data_dir / "lancedb"

    # Upload
    upload_dir: Path = data_dir / "pdfs"
    max_upload_size_mb: int = 50

    # Server
    host: str = "127.0.0.1"
    port: int = 8000


settings = Settings()

# Ensure data directories exist
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.lancedb_path.mkdir(parents=True, exist_ok=True)
