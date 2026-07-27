from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    OPENAI_API_KEY: str = Field(..., description="OpenAI API Key")
    OPENAI_BASE_URL: str = Field("https://api.openai.com/v1", description="OpenAI API base URL")
    OPENAI_CHAT_MODEL: str = Field("gpt-4o-mini", description="Chat model to use")
    DATABASE_URL: str = Field(
    default="sqlite+aiosqlite:///./kotaemon/ktem_app_data/user_data/sql.db",
    description="Database URL (shared with Kotaemon)"
)
    SECRET_KEY: str = Field("your-secret-change-in-production", description="JWT Secret Key")
    FRONTEND_URL: str = Field("http://localhost:3000", description="Frontend CORS whitelist")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
    )


settings = Settings()
