from common.settings import Settings


class Config(Settings):
    service: str = "auth"
    port: int = 8001
    db_path: str = "auth.db"


settings = Config()
