# core/tasks.py
import asyncio
import os
from dotenv import load_dotenv

# MUST be called before importing core.pipeline or core.extractor
load_dotenv()

from celery import Celery
from core.pipeline import scrape_product

# Initialize Celery
import os
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery(
    "worker",
    broker=redis_url,
    backend=redis_url
)
@celery_app.task(name="scrape_product_task")
def scrape_product_task(url: str):
    """
    Celery tasks can't be async by default, so we run the async
    pipeline inside an event loop.
    """
    result = asyncio.run(scrape_product(url))
    return result