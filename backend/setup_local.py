"""Create local secrets without printing them or overwriting an existing .env."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parent
target = root / '.env'
if target.exists():
    print('.env existente conservado.')
else:
    target.write_text('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(48) + '\nDEBUG=True\nDB_NAME=nuam_eva3\nDB_USER=nuam\nDB_PASSWORD=' + secrets.token_urlsafe(24) + '\nDB_HOST=127.0.0.1\nDB_PORT=5432\n', encoding='utf-8')
    print('.env local creado. Configura PostgreSQL con sus valores.')
