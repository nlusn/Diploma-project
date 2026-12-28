"""EquipScan backend: FastAPI app with the recognition endpoint, the machine list and the admin API (README 7.3).

Run: uvicorn backend.app:app. API docs are served at /docs.
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session, sessionmaker
from starlette.formparsers import MultiPartParser

from backend import crud, seed
from backend.classifier import load_classifier
from backend.config import ROOT, Settings
from backend.database import make_engine
from backend.deps import get_db, get_settings
from backend.models import Base
from backend.routers import admin, demo, machines, recognize
from backend.schemas import Health

MULTIPART_OVERHEAD = 64 * 1024       # form boundaries and headers around the photo


class LimitUploadSize:
    """Refuse an upload above the limit: at once when Content-Length says so, otherwise while the body arrives.

    Phone apps often send photos without Content-Length (chunked), so the bytes are counted as they come in.
    """

    def __init__(self, app, path: str, limit: int):
        self.app, self.path, self.limit = app, path, limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] != self.path:
            return await self.app(scope, receive, send)
        length = dict(scope["headers"]).get(b"content-length")
        if length is not None and (not length.isdigit() or int(length) > self.limit):
            return await JSONResponse({"detail": "file_too_large"}, status_code=413)(scope, receive, send)
        received = 0

        async def counted_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.limit:
                # FastAPI passes an HTTPException raised while it reads the body on as the response
                raise HTTPException(status_code=413, detail="file_too_large")
            return message

        await self.app(scope, counted_receive, send)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = make_engine(settings.database_url)
        Base.metadata.create_all(engine)
        app.state.sessionmaker = sessionmaker(engine, expire_on_commit=False)
        with app.state.sessionmaker() as db:
            seed.seed_if_empty(db, settings.seed_path)
        app.state.classifier = load_classifier(settings.model_path)
        yield
        engine.dispose()

    app = FastAPI(title="EquipScan API", version="0.2.0", lifespan=lifespan,
                  description="Gym machine recognition and usage guidance. Diploma project, Astana IT University.")
    app.state.settings = settings

    # Starlette writes uploads above 1 MB to a temporary file; keep photos up to the limit in memory (NFR4)
    MultiPartParser.spool_max_size = settings.max_upload_bytes + MULTIPART_OVERHEAD

    app.add_middleware(LimitUploadSize, path="/recognize", limit=settings.max_upload_bytes + MULTIPART_OVERHEAD)

    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                           allow_methods=["GET", "POST", "PUT", "DELETE"],
                           allow_headers=["Authorization", "Content-Type"])

    app.include_router(recognize.router)
    app.include_router(machines.router)
    app.include_router(admin.router)
    app.include_router(admin.protected)
    if settings.demo_photos:
        app.include_router(demo.make_router(settings.demo_photos))

    @app.get("/health", response_model=Health, tags=["service"])
    def health(request: Request, db: Session = Depends(get_db), s: Settings = Depends(get_settings)):
        return Health(status="ok", model=request.app.state.classifier.model_name,
                      threshold=s.confidence_threshold, machines=crud.count(db))

    @app.get("/", include_in_schema=False)
    def phone_page():
        """Small test page for a phone on the same Wi-Fi: take a photo and send it to /recognize."""
        return FileResponse(ROOT / "static" / "index.html")

    return app


app = create_app()
