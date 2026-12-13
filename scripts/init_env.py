"""Create local credentials once; never overwrite an existing .env."""

import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / ".env"
if target.exists():
    raise SystemExit(".env already exists and was not changed.")

content = (root / ".env.example").read_text()
for placeholder in (
    "GENERATE_DB_PASSWORD",
    "GENERATE_JWT_SECRET",
    "GENERATE_DEMO_PASSWORD_A",
    "GENERATE_DEMO_PASSWORD_B",
):
    content = content.replace(placeholder, secrets.token_urlsafe(36))
fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
with os.fdopen(fd, "w") as stream:
    stream.write(content)
print(".env created with random credentials. Do not share it or commit it to Git.")
