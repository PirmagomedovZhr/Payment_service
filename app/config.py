from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://payments:payments@postgres:5432/payments"
    RABBITMQ_URL: str = "amqp://guest:guest@rabbitmq:5672/"
    API_KEY: str = "test-api-key-12345"
    OUTBOX_POLL_INTERVAL: float = 1.0

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
