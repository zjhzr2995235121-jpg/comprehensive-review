from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120

    # OpenAI-compatible Chat Completions (admin NL→SQL only)
    llm_api_key: str='sk-658ef4f0d366471fa0793caade5ad395'
    llm_base_url: str = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
    llm_model: str = 'qwen-plus-2025-07-28'
    nl_sql_max_rows: int = 500
    nl_sql_statement_timeout_ms: int = 10_000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
