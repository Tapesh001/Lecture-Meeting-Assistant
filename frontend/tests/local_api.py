"""Start a disposable API so browser checks never write into a personal library."""
import socket
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.config import Settings
from app.db import open_database
from app.main import create_app


@contextmanager
def temporary_api(**models):
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        settings = Settings(_env_file=None, gemini_api_key="", upload_dir=Path(folder) / "media", **models)
        engine = open_database(Path(folder) / "test.db")
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(create_app(settings, engine), log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(300):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started, "Temporary API failed to start"
            yield sock.getsockname()[1]
        finally:
            server.should_exit = True
            thread.join(15)
            engine.dispose()


def route_api(page, port):
    page.route("http://127.0.0.1:8000/api/**", lambda route: route.continue_(
        url=route.request.url.replace(":8000/", f":{port}/")))
