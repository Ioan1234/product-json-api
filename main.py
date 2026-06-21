# main.py
import os
import logging
import traceback
import socket
import ipaddress
from urllib.parse import urlparse
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
from celery.result import AsyncResult
from pydantic import BaseModel, HttpUrl, ValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from fastapi import FastAPI, HTTPException, Header, Request
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from core.tasks import scrape_product_task, celery_app

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Product JSON API", version="1.0.0")


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3001",
        "http://127.0.0.1:3001"  # Sometimes browsers use 127.0.0.1 instead of localhost
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "x-api-key", "Authorization"], # Explicitly allow our custom header
)

VALID_API_KEYS = {os.getenv("API_KEY", "dev-key")}


def is_safe_url(url: str) -> bool:
    """Prevent SSRF by blocking internal IPs and non-HTTP schemes"""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False

    hostname = parsed.hostname
    if not hostname:
        return False

    try:
        # Resolve hostname to IP
        ip = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(ip)

        # Block private/internal networks
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
            return False
    except (socket.gaierror, ValueError):
        return False

    return True


class ScrapeRequest(BaseModel):
    # Pydantic validates that it's a proper URL format
    url: HttpUrl

@app.get("/health")
async def health():
    return {"status": "ok"}

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/v1/product")
@limiter.limit("10/minute")
async def create_scrape_job(request: Request, req: ScrapeRequest, x_api_key: str = Header(None)):
    if x_api_key not in VALID_API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # SSRF Check
    if not is_safe_url(str(req.url)):
        raise HTTPException(status_code=400, detail="URL points to a blocked or internal address.")

    try:
        # Send the job to the Celery worker
        task = scrape_product_task.delay(str(req.url))
        return {"job_id": task.id, "status": "processing"}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/v1/product/{job_id}")
async def get_scrape_job(job_id: str, x_api_key: str = Header(None)):
    if x_api_key not in VALID_API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Fetch the result from Celery/Redis using the job_id
    task_result = AsyncResult(job_id, app=celery_app)

    if task_result.state == 'PENDING':
        return {"job_id": job_id, "status": "pending"}
    elif task_result.state == 'FAILURE':
        return {"job_id": job_id, "status": "failed", "error": str(task_result.result)}
    elif task_result.state == 'SUCCESS':
        return {"job_id": job_id, "status": "completed", "data": task_result.result}
    else:
        return {"job_id": job_id, "status": task_result.state.lower()}


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)