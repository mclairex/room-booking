from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_connection_url,
    isolation_level="READ COMMITTED",
    connect_args={
        "options": f"-c timezone={settings.timezone} -c lock_timeout={settings.database_lock_timeout_ms}",
        "connect_timeout": settings.database_connect_timeout_seconds,
    },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
