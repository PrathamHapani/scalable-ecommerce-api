from typing import Optional

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings
from httpx import AsyncClient

from core import settings
from core.db import create_db_session
from crud import (
    get_crud_auth_user,
    get_crud_cart,
    get_crud_customer,
    get_crud_order,
    get_crud_order_item,
    get_crud_otp,
    get_crud_payment_details,
    get_crud_product,
    get_crud_product_image,
    get_crud_shipping_details,
    get_crud_vendor,
)
from task_queue.cron_jobs.main import get_cron_jobs
from task_queue.tasks import registered_tasks

REDIS_SETTINGS = RedisSettings(host=settings.REDIS_HOST, port=settings.REDIS_PORT)

_queue_pool: Optional[ArqRedis] = None


async def init_queue_pool() -> ArqRedis:
    global _queue_pool
    if _queue_pool is None:
        _queue_pool = await create_pool(REDIS_SETTINGS)
    return _queue_pool


async def close_queue_pool() -> None:
    global _queue_pool
    if _queue_pool is not None:
        await _queue_pool.close()
        _queue_pool = None


async def get_queue_connection() -> ArqRedis:
    if _queue_pool is not None:
        return _queue_pool
    return await init_queue_pool()


async def startup(ctx):
    db = create_db_session()
    ctx["db"] = db
    ctx["session"] = AsyncClient()
    ctx["crud_auth_user"] = get_crud_auth_user(db)
    ctx["crud_otp"] = get_crud_otp(db)
    ctx["crud_product"] = get_crud_product(db)
    ctx["crud_customer"] = get_crud_customer(db)
    ctx["crud_vendor"] = get_crud_vendor(db)
    ctx["crud_cart"] = get_crud_cart(db)
    ctx["crud_order"] = get_crud_order(db)
    ctx["crud_product_image"] = get_crud_product_image(db)
    ctx["crud_shipping_details"] = get_crud_shipping_details(db)
    ctx["crud_payment_details"] = get_crud_payment_details(db)
    ctx["crud_order_item"] = get_crud_order_item(db)


async def shutdown(ctx):
    await ctx["session"].aclose()
    db = ctx.get("db")
    if db is not None:
        db.close()


class WorkerSettings:
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = REDIS_SETTINGS
    functions = registered_tasks
    cron_jobs = get_cron_jobs()
