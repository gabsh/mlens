"""
FastAPI application entry point.
Models are loaded once at startup via the lifespan context.
"""
import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

load_dotenv()



def client_ip(request: Request) -> str:
    """Address of the visitor behind Traefik and nginx.

    Each proxy appends the address it received the request from to X-Forwarded-For,
    so the second entry from the right is the one Traefik saw. Reading from the
    right means a header forged by the visitor is ignored.
    """
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    return hops[-2] if len(hops) >= 2 else get_remote_address(request)


limiter = Limiter(key_func=client_ip)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP ---
    from src.nlp_classifier.explainer import TextExplainer
    from src.nlp_classifier.inference import ModelRegistry

    model_dir = os.getenv("MODEL_DIR", "./models")
    logger.info(f"Loading models from {model_dir}...")
    app.state.registry = ModelRegistry(model_dir=model_dir)
    app.state.explainer = TextExplainer()
    logger.info(f"Ready. Models loaded: {app.state.registry.available_models()}")

    yield
    # --- SHUTDOWN ---
    logger.info("Shutting down.")


app = FastAPI(
    title="NLP Binary Classifier API",
    description="Multi-embedding × multi-classifier comparison on IMDB sentiment.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://mlens.fr", "https://www.mlens.fr"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

from app.routers import explain, health, metrics, predict, roc  # noqa: E402

app.include_router(health.router)
app.include_router(predict.router)
app.include_router(explain.router)
app.include_router(metrics.router)
app.include_router(roc.router)
