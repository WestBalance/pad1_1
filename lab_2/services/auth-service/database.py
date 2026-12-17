from common.storage import database
from .config import settings

engine, session = database(settings.db_path)
