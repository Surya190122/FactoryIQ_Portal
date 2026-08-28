"""
Database configuration for Nexgile-FactoryIQ Manufacturing Excellence Portal.

Uses SQLite for zero-config local development. Swap SQLALCHEMY_DATABASE_URL
for a Postgres/MySQL DSN in production (schema is DB-agnostic).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = "sqlite:///./nexgile_factoryiq.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
