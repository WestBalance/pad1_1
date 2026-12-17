import uvicorn
from .config import settings
from .api import app

if __name__ == "__main__":
    uvicorn.run(
        app, host="0.0.0.0", port=settings.port, access_log=False, log_config=None
    )
