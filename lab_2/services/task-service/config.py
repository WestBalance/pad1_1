from common.settings import Settings


class Config(Settings):
    service: str = "task"
    port: int = 8004
    db_path: str = "task.db"


settings = Config()
