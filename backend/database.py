from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Hier verwenden wir SQLite, du kannst aber auch eine andere DB konfigurieren
SQLALCHEMY_DATABASE_URL = "sqlite:///./user.db"  # Für PostgreSQL z.B. "postgresql://user:password@localhost/dbname"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}  # Nur für SQLite nötig
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
