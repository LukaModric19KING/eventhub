from pathlib import Path

from decouple import AutoConfig

BASE_DIR = Path(__file__).resolve().parent.parent
config = AutoConfig(search_path=str(BASE_DIR / "settings"))
ENV_ID = config("EVENTHUB_ENV_ID", default="local")
if ENV_ID not in {"local", "prod"}:
    raise ValueError("Unsupported environment")
SECRET_KEY = config("EVENTHUB_SECRET_KEY")
ALLOWED_HOSTS = config("EVENTHUB_ALLOWED_HOSTS", default="localhost,127.0.0.1,testserver").split(
    ","
)
DB_PATH = config("EVENTHUB_DB_PATH", default=str(BASE_DIR / "db.sqlite3"))
