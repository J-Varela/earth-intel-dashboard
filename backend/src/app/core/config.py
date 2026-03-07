import json
from typing import Annotated, Any

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    # Database
    DATABASE_URL: str
    
    # Server
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    
    # USGS Polling
    USGS_POLL_INTERVAL: int = 10  # seconds
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # CORS
    CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "https://earth-intel-dashboard.vercel.app"
    ]

    # WebSocket
    MAX_WS_CONNECTIONS: int = 100  # 0 = unlimited
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # Data Retention
    DATA_RETENTION_DAYS: int = 30  # 0 = keep forever
    CLEANUP_INTERVAL_HOURS: int = 24

    @model_validator(mode="after")
    def validate_database_url(self) -> "Settings":
        """Validate that DATABASE_URL is not empty and has proper format."""
        if not self.DATABASE_URL or not self.DATABASE_URL.strip():
            raise ValueError(
                "DATABASE_URL is required. Please set it in your .env file or environment variables. "
                "Example: postgresql://user:password@localhost:5432/earth_intel"
            )
        
        # Basic format validation
        if not self.DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
            raise ValueError(
                "DATABASE_URL must be a PostgreSQL connection string starting with 'postgresql://'. "
                f"Got: {self.DATABASE_URL[:20]}..."
            )
        
        return self

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> Any:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return parsed
            return [origin.strip() for origin in raw.split(",") if origin.strip()]
        return value


settings = Settings()
