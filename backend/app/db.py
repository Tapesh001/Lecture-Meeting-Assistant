from sqlmodel import create_engine

from app.config import PROJECT_ROOT

# The engine opens SQLite lazily when a feature needs its first connection.
engine = create_engine(f"sqlite:///{(PROJECT_ROOT / 'lecturelens.db').as_posix()}")
