import os
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Fetch variables
USER = os.getenv("user")
PASSWORD = os.getenv("password")
HOST = os.getenv("host")
PORT = os.getenv("port")
DBNAME = os.getenv("dbname")

print(USER, PASSWORD)

# Construct the SQLAlchemy connection string
DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"
# ?sslmode=require

print('DATABASE_URL: ', DATABASE_URL)
# DATABASE_URL = f"postgresql+psycopg2://postgres.jkviwiuwvofjnbnsnssv:Jf3VJIN716BCbzCu@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require"

# Create the SQLAlchemy engine
# engine = create_engine(DATABASE_URL)
# If using Transaction Pooler or Session Pooler, we want to ensure we disable SQLAlchemy client side pooling -
# https://docs.sqlalchemy.org/en/20/core/pooling.html#switching-pool-implementations
engine = create_engine(DATABASE_URL, poolclass=NullPool)

# Test the connection
try:
    with engine.connect() as conn:
        print("Connection successful!")
        res = conn.execute(text("SELECT * FROM todos")).first()
        print(f" {res}")
except Exception as e:
    print(f"Failed to connect: {e}")
