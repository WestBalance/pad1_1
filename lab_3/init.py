"""Generate local credentials once for Docker Compose and Kustomize."""
import os
from pathlib import Path
from secrets import token_hex

path = Path(__file__).with_name(".env")
try:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print("Keeping existing .env")
else:
    with os.fdopen(fd, "w") as out:
        for name in ("JWT_SECRET", "INTERNAL_SECRET", "RABBITMQ_DEFAULT_PASS"):
            print(f"{name}={token_hex(32)}", file=out)
    print("Created lab_3/.env")
