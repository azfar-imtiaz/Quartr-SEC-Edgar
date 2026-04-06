from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings

# get .env file from project root
BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    output_dir: str
    sec_user_agent: str
    # this is in seconds
    request_delay: float = 0.2

    @field_validator("output_dir")
    @classmethod
    def verify_output_dir_exists(cls, v):
        path = Path(v)
        if not path.exists():
            raise ValueError(f"Output directory '{v}' does not exist")
        if not path.is_dir():
            raise ValueError(f"Output directory '{v}' is not a directory")
        return v

    class Config:
        env_file = BASE_DIR / ".env"


settings = Settings()