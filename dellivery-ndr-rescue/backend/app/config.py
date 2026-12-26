from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    tms_base_url: str = "https://d2fx6o52qv8n2b.cloudfront.net"
    tms_api_key: str = ""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    database_url: str = "sqlite:///./dellivery_dev.db"

    eval_enabled: bool = False

    # TMS safety controls
    tms_write_enabled: bool = False
    tms_dry_run: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()