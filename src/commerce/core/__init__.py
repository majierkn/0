from cryptography.fernet import Fernet
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    stripe_webhook: str = ""
    paypal_webhook: str = ""
    allowed_roles: str = ""
    files_enabled: bool = False
    stripe_key: str = ""
    stripe_account: str = ""
    paypal_id: str = ""
    paypal_secret: str = ""
    paypal_merchant: str = ""
    cashback_percent: int = Field(0, ge=0, le=100)
    affiliate_percent: int = Field(0, ge=0, le=100)
    refund_enabled: bool = False
    postgres_password: str = ""
    model_config = SettingsConfigDict(env_file=".env", hide_input_in_errors=True)
    database_url: str
    key: str
    guild: int
    manager: int
    finance: int
    origin: str
    client_id: str = ""
    client_secret: str = ""
    bot_token: str = ""
    mp_token: str = ""
    mp_secret: str = ""
    account: str = ""
    seller: str = ""


cfg = Config()
cipher = Fernet(cfg.key)
