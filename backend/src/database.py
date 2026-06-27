import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

from src.config import sqlalchemy_config

logger = logging.getLogger(__name__)

logger.info("Initializing SQLAlchemy database engine")
engine = create_engine(sqlalchemy_config.database_url)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

