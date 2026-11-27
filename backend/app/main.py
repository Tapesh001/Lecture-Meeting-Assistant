from fastapi import FastAPI

app = FastAPI(title="LectureLens", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """The browser can check the API even before a Gemini key is configured."""
    return {"status": "ok", "service": "LectureLens"}
