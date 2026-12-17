"""Application settings, read from environment variables (or a local .env file)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    project_endpoint: str
    model_deployment: str
    di_endpoint: str
    di_key: str            # optional: empty string means "sign in with Entra ID"
    env: str               # "local" or "azure"
    max_output_tokens: int
    single_pass_chars: int  # documents up to this size go to the model in one request
    chunk_chars: int        # size of one part when a long document is split
    max_upload_mb: int


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        project_endpoint=os.getenv("PROJECT_ENDPOINT", ""),
        model_deployment=os.getenv("MODEL_DEPLOYMENT", ""),
        di_endpoint=os.getenv("DOCUMENTINTELLIGENCE_ENDPOINT", ""),
        di_key=os.getenv("DOCUMENTINTELLIGENCE_API_KEY", ""),
        env=os.getenv("ENV", "local"),
        max_output_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", "1500")),
        single_pass_chars=int(os.getenv("SINGLE_PASS_CHARS", "40000")),
        chunk_chars=int(os.getenv("CHUNK_CHARS", "20000")),
        max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "20")),
    )
