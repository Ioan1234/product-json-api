import logging
import json
import hashlib
import asyncio
import redis  # <-- Use synchronous redis, NOT redis.asyncio
from pydantic import ValidationError
from .fetcher import fetch_html
from .cleaner import clean_html
from .extractor import extract_product
from .schemas import Product

logger = logging.getLogger(__name__)

# Initialize Synchronous Redis client
import os
redis_client = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/1"), decode_responses=True)


def get_cache_key(url: str) -> str:
    """Creates a safe, hashed key for Redis based on the URL."""
    return "product:" + hashlib.sha256(url.encode()).hexdigest()


async def scrape_product(url: str, max_retries: int = 2) -> dict:
    cache_key = get_cache_key(url)

    # --- 0. CHECK CACHE ---
    try:
        # Run synchronous redis get in a thread so it doesn't block the async event loop
        cached_data = await asyncio.to_thread(redis_client.get, cache_key)
        if cached_data:
            logger.info(f"Cache HIT for {url}")
            return json.loads(cached_data)
    except Exception as e:
        logger.warning(f"Redis cache read failed: {e}")

    # --- 1 & 2. FETCH AND CLEAN ---
    html = await fetch_html(url)
    cleaned = clean_html(html, base_url=url)

    # --- 3 & 4. EXTRACT AND VALIDATE ---
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            raw = await extract_product(
                cleaned["text"], cleaned["images"], source_url=url
            )
            raw["source_url"] = url
            product = Product.model_validate(raw)
            final_data = product.model_dump()

            # --- 5. SAVE TO CACHE ---
            try:
                # Run synchronous redis setex in a thread
                await asyncio.to_thread(
                    redis_client.setex, cache_key, 86400, json.dumps(final_data)
                )
                logger.info(f"Cache SAVED for {url}")
            except Exception as e:
                logger.warning(f"Redis cache write failed: {e}")

            return final_data

        except ValidationError as e:
            logger.warning(f"Validation failed (attempt {attempt + 1}): {e}")
            last_error = e
        except Exception as e:
            logger.warning(f"Extraction failed (attempt {attempt + 1}): {e}")
            last_error = e

    raise RuntimeError(f"Failed to extract product after retries: {last_error}")