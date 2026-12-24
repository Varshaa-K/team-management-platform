import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is required. Configure a PostgreSQL connection in .env.")
TESTING = os.getenv("APP_TESTING") == "1"
if DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
elif TESTING and DATABASE_URL.startswith("sqlite://"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    raise RuntimeError("This application requires PostgreSQL. Set DATABASE_URL to a PostgreSQL connection URL.")
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
