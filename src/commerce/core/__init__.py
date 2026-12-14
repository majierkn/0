from pydantic_settings import BaseSettings,SettingsConfigDict
from cryptography.fernet import Fernet

class Config(BaseSettings):
 model_config=SettingsConfigDict(env_file=".env",hide_input_in_errors=True)
 database_url:str
 key:str
 guild:int
 manager:int
 finance:int
 origin:str
 client_id:str=""
 client_secret:str=""
 bot_token:str=""
 mp_token:str=""
 mp_secret:str=""
 account:str=""
 seller:str=""

cfg=Config()
cipher=Fernet(cfg.key)
