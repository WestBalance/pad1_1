from common.settings import Settings


class Config(Settings):
    service: str = "gateway"
    port: int = 8000
    db_path: str = "gateway.db"


settings = Config()
