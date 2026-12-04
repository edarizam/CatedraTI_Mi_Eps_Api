from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    google_api_key: SecretStr | None = None  # GOOGLE_API_KEY
    llm_model: str | None = None  # LLM_MODEL
    cors_origin: str = "http://localhost:3000"  # CORS_ORIGIN, lista separada por comas
    datos_dir: Path = Path("data/processed")  # DATOS_DIR

    @property
    def origenes_cors(self) -> list[str]:
        # cada valor sin espacios y sin "/" final; se descartan los vacíos
        return [o.strip().rstrip("/") for o in self.cors_origin.split(",") if o.strip()]
