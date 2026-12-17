from common.settings import Settings


class Config(Settings):
    service: str = "comment"
    port: int = 8005
    db_path: str = "comment.db"


settings = Config()
