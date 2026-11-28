from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from core import settings

# Allow importing the app without a configured database URL (e.g. docs generation).
_database_url = settings.SQLALCHEMY_DATABASE_URL or "postgresql://localhost/ecommerce"
engine = create_engine(
    url=_database_url,
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_db_session() -> Session:
    """Create a standalone session for non-request contexts (e.g. token helpers)."""
    return SessionLocal()
