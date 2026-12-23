"""EquipScan backend: FastAPI app with the recognition endpoint, the machine list and the admin API (README 7.3).

Run: uvicorn backend.app:app. API docs are served at /docs.
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from sqlalchemy.orm import Session, sessionmaker

from backend import crud, seed
from backend.classifier import load_classifier
from backend.config import Settings
from backend.database import make_engine
from backend.deps import get_db, get_settings
from backend.models import Base
from backend.routers import admin, machines, recognize
from backend.schemas import Health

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

    app.include_router(recognize.router)
    app.include_router(machines.router)
    app.include_router(admin.router)
    app.include_router(admin.protected)

    @app.get("/health", response_model=Health, tags=["service"])
    def health(request: Request, db: Session = Depends(get_db), s: Settings = Depends(get_settings)):
        return Health(status="ok", model=request.app.state.classifier.model_name,
                      threshold=s.confidence_threshold, machines=crud.count(db))

    return app


app = create_app()
