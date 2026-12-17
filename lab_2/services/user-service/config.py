from common.settings import Settings


class Config(Settings):
    service: str = "user"
    port: int = 8002
    db_path: str = "user.db"


settings = Config()
