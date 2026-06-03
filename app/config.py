import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    provider_api_key: str = ""
    extraction_engine: str = ""
    upload_dir: str = "./uploads"
    database_url: str = "sqlite:///./invoices.db"
    prompt_path: str = "./prompts/invoice_extraction.txt"
    max_file_size_mb: int = 10
    allowed_extensions: set[str] = {".png", ".jpg", ".jpeg", ".pdf", ".webp", ".tiff", ".tif"}

    # Generation settings
    temperature: float = 0.1
    max_output_tokens: int = 12000

    # Validation tolerances
    arithmetic_tolerance: float = 1.0  # ₹1 tolerance for rounding

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def get_upload_path(self) -> Path:
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_prompt(self) -> str:
        prompt_file = Path(self.prompt_path)
        if not prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {self.prompt_path}")
        return prompt_file.read_text(encoding="utf-8")


settings = Settings()
