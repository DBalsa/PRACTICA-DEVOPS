import os

from fastapi import Request
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

# --- DB setup ---
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./usuarios.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

Base = declarative_base()

# Creación de la factoría de sesiones
def create_session_factory(db_engine):
    return sessionmaker(bind=db_engine, autocommit=False, autoflush=False)

# Obtención de una sesión de base de datos
def get_db(request: Request):

    db = request.app.state.SessionLocal()

    try:
        yield db
    finally:
        db.close()

# Inicialización de la base de datos
def init_db(db_engine):
    Base.metadata.create_all(bind=db_engine)