from pathlib import Path

from sqlmodel import create_engine

from app.config import PROJECT_ROOT, Settings


def open_database(path: Path):
    # A request and its background task use separate sessions and threads.
    return create_engine(f"sqlite:///{path.as_posix()}", connect_args={
        "check_same_thread": False, "timeout": 30,
    })


engine = open_database((PROJECT_ROOT / Settings().database_path).resolve())
