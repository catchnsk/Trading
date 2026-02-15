from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time

from app.core.config import get_settings
from app.core.logging import setup_logging, get_logger, generate_request_id
from app.api.routes import auth, watchlists, orders, portfolio, market_data, strategies, settings, audit
from app.websockets.endpoints import router as ws_router

setup_logging()
logger = get_logger(__name__)
app_settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("app_starting", environment=app_settings.environment)
    yield
    logger.info("app_shutting_down")


app = FastAPI(
    title=app_settings.app_name,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:3002", "http://127.0.0.1:3000", "http://127.0.0.1:3002"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request ID + timing middleware
@app.middleware("http")
async def add_request_metadata(request: Request, call_next):
    request_id = generate_request_id()
    request.state.request_id = request_id
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{duration:.3f}s"
    logger.info(
        "http_request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration=round(duration, 3),
        request_id=request_id,
    )
    return response


# Health checks
@app.get("/health")
async def health():
    return {"status": "ok", "service": app_settings.app_name}


@app.get("/health/ready")
async def readiness():
    from app.core.redis import redis_client
    try:
        await redis_client.ping()
        redis_ok = True
    except Exception:
        redis_ok = False

    from app.core.database import engine
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    return {
        "status": "ok" if (redis_ok and db_ok) else "degraded",
        "redis": redis_ok,
        "database": db_ok,
    }


# Import text for readiness check
from sqlalchemy import text

# API routes
api_prefix = "/api/v1"
app.include_router(auth.router, prefix=api_prefix)
app.include_router(watchlists.router, prefix=api_prefix)
app.include_router(orders.router, prefix=api_prefix)
app.include_router(portfolio.router, prefix=api_prefix)
app.include_router(market_data.router, prefix=api_prefix)
app.include_router(strategies.router, prefix=api_prefix)
app.include_router(settings.router, prefix=api_prefix)
app.include_router(audit.router, prefix=api_prefix)

# WebSocket routes
app.include_router(ws_router)
