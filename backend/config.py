"""Settings, read from environment variables so the same code runs locally, in tests and on a host."""
import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
log = logging.getLogger("equipscan")


@dataclass(frozen=True)
class Settings:
    database_url: str = f"sqlite:///{ROOT.parent / 'data' / 'equipscan.db'}"
    seed_path: Path = ROOT / "seed.json"
    model_path: str | None = None          # trained best.pt; None runs the placeholder that always answers "unknown"
    # 0.7 follows the threshold table in training/results/summary.md; to be fixed on validation data (README 9.1)
    confidence_threshold: float = 0.70
    max_upload_bytes: int = 5 * 1024 * 1024
    secret_key: str = ""                   # signs admin tokens; must be set on a real host
    token_minutes: int = 60
    cors_origins: tuple[str, ...] = ()     # origins of the admin panel and other web clients
    demo_photos: Path | None = None        # folder of sample photos for demonstrations, one subfolder per class

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ.get
        secret = env("EQUIPSCAN_SECRET_KEY", "")
        if not secret:
            # a random key works for one run; tokens stop working after a restart
            log.warning("EQUIPSCAN_SECRET_KEY is not set; using a temporary key")
            secret = secrets.token_urlsafe(32)
        return cls(
            database_url=env("EQUIPSCAN_DATABASE_URL", cls.database_url),
            seed_path=Path(env("EQUIPSCAN_SEED", str(cls.seed_path))),
            model_path=env("EQUIPSCAN_MODEL") or None,
            confidence_threshold=float(env("EQUIPSCAN_THRESHOLD", cls.confidence_threshold)),
            max_upload_bytes=int(env("EQUIPSCAN_MAX_UPLOAD_BYTES", cls.max_upload_bytes)),
            secret_key=secret,
            token_minutes=int(env("EQUIPSCAN_TOKEN_MINUTES", cls.token_minutes)),
            cors_origins=tuple(o.strip() for o in env("EQUIPSCAN_CORS_ORIGINS", "").split(",") if o.strip()),
            demo_photos=Path(env("EQUIPSCAN_DEMO_PHOTOS")) if env("EQUIPSCAN_DEMO_PHOTOS") else None,
        )
