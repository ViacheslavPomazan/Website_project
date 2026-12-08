
from os import getenv
from dotenv import load_dotenv

from sqlalchemy.orm import DeclarativeBase

load_dotenv()

SUPABASE_URL = getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = getenv("SUPABASE_SECRET_KEY", "abc")
SUPABASE_BUCKET = getenv("SUPABASE_BUCKET", "product_photos")


class Base(DeclarativeBase):
    pass
