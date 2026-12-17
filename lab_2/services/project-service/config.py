from common.settings import Settings


class Config(Settings):
    service: str = "project"
    port: int = 8003
    db_path: str = "project.db"


settings = Config()
