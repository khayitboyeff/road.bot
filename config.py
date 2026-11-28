"""Bot settings loaded exclusively from the project's local .env file."""
import hashlib
import hmac
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env', override=True)

TG_BOT_TOKEN = os.getenv('TG_BOT_TOKEN', '')
ADMIN_TG_ID = int(os.getenv('ADMIN_TG_ID', '0') or 0)
API_BASE_URL = os.getenv('API_BASE_URL', 'http://127.0.0.1:8000').rstrip('/')
# Local convenience fallback: derived from the app secret, never hard-coded.
# Production deployments should still define a separate BOT_API_SECRET.
_root_secret = os.getenv('BOT_API_SECRET') or os.getenv('SECRET_KEY') or os.getenv('JWT_SECRET', '')
BOT_API_SECRET = os.getenv('BOT_API_SECRET') or (hmac.new(_root_secret.encode(), b'cyberroadmap-payment-bot', hashlib.sha256).hexdigest() if _root_secret else '')

def validate() -> None:
    missing = [name for name, value in {
        'TG_BOT_TOKEN': TG_BOT_TOKEN,
        'ADMIN_TG_ID': ADMIN_TG_ID,
    }.items() if not value]
    if missing:
        raise RuntimeError('Missing required .env values: ' + ', '.join(missing))
