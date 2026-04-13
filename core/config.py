from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str

    # Main model for specialist agents; intent classifier uses the cheaper haiku
    model_name: str = "claude-sonnet-4-6"
    intent_model_name: str = "claude-haiku-4-5-20251001"

    # Back-and-forth turns kept in per-session memory (each turn = 1 user + 1 assistant msg)
    max_history_turns: int = 10

    # Directory for feedback JSONL log
    log_dir: str = "logs"


settings = Settings()
