from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.endpoints import router
from core import settings
from core.middleware import logger, start_up_db
from task_queue.main import close_queue_pool, init_queue_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)
    if settings.ENVIRONMENT.lower() != "test":
        start_up_db()
        try:
            await init_queue_pool()
        except Exception as exc:
            logger.warning("Queue pool init skipped/failed: %s", exc)
    yield
    if settings.ENVIRONMENT.lower() != "test":
        await close_queue_pool()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A production-oriented e-commerce API with authentication, "
        "product management, cart, orders, and Paystack payments."
    ),
    contact={
        "name": "Pratham Hapani",
        "url": "https://github.com/PrathamHapani/scalable-ecommerce-api",
    },
    license_info={"name": "MIT"},
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
