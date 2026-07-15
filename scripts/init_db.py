from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.services.vector_service import Base

settings = get_settings()
engine = create_engine(settings.database_url)
with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
Base.metadata.create_all(engine)
print("Database extension and tables created.")
