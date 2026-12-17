from common.settings import Settings


class Config(Settings):
    service: str = "notification"
    port: int = 8006
    db_path: str = "notification.db"


settings = Config()
