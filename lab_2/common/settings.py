from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    service: str
    port: int
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    jwt_minutes: int = Field(60, gt=0)
    internal_secret: str = ""
    http_timeout: float = 5
    check_http_dependencies: bool = True
    log_level: str = "INFO"
    auth_url: str = "http://localhost:8001"
    user_url: str = "http://localhost:8002"
    project_url: str = "http://localhost:8003"
    task_url: str = "http://localhost:8004"
    comment_url: str = "http://localhost:8005"
    notification_url: str = "http://localhost:8006"
    rabbit_host: str = "localhost"
    rabbit_port: int = 5672
    rabbitmq_default_user: str = "taskflow"
    rabbitmq_default_pass: str = ""
