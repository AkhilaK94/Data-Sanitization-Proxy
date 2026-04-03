import os
import time
import math
from typing import List, Optional

from fastapi import FastAPI, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx

UPSTREAM_URL = os.getenv("UPSTREAM_URL", "https://jsonplaceholder.typicode.com/posts")
CACHE_TTL = int(os.getenv("CACHE_TTL", "30"))

app = FastAPI(title="Data Sanitization Proxy")

# Simple CORS for local development and expose the cache header
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Cache-Status"],
)

# Simple in-memory cache (single entry)
cache_data: Optional[List[dict]] = None
cache_ts: float = 0.0


# Check whether an integer is a prime number using trial division.
# Used to assign a "sentiment" label to each post based on its ID.
def is_prime(n: int) -> bool:
    if n <= 1:
        return False
    if n <= 3:
        return True
    if n % 2 == 0:
        return False
    limit = int(math.isqrt(n))
    for i in range(3, limit + 1, 2):
        if n % i == 0:
            return False
    return True


# Fetch posts from the upstream API, sanitize the data by removing posts
# with overly long bodies (>180 chars), and tag each remaining post with a
# "sentiment" field — "alert" if the post ID is prime, "stable" otherwise.
async def fetch_and_process() -> List[dict]:
    # Make an HTTP GET request to the upstream service with a 10-second timeout
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(UPSTREAM_URL)
        resp.raise_for_status()
        posts = resp.json()

    processed: List[dict] = []
    for p in posts:
        body = p.get("body", "")
        # Filter out posts whose body exceeds 180 characters (data sanitization step)
        if isinstance(body, str) and len(body) > 180:
            continue
        try:
            pid = int(p.get("id", 0))
        except Exception:
            pid = 0
        # Assign sentiment based on whether the post ID is a prime number
        sentiment = "alert" if is_prime(pid) else "stable"
        newp = dict(p)
        newp["sentiment"] = sentiment
        processed.append(newp)

    return processed


PER_PAGE = 8


# API endpoint that returns paginated, sanitized posts.
# Implements a simple in-memory cache with a configurable TTL to avoid
# hitting the upstream API on every request. Falls back to stale cache
# data if the upstream call fails, and returns a 502 only when no cached
# data is available at all.
@app.get("/api/posts")
async def get_posts(response: Response, page: int = 1):
    global cache_data, cache_ts

    now = time.time()
    # Serve from cache if data exists and hasn't expired
    if cache_data is not None and now - cache_ts < CACHE_TTL:
        response.headers["X-Cache-Status"] = "HIT"
        source = cache_data
    else:
        try:
            # Fetch fresh data from upstream
            source = await fetch_and_process()
        except httpx.HTTPError as e:
            # On upstream failure, fall back to stale cache if available
            if cache_data is not None:
                response.headers["X-Cache-Status"] = "HIT"
                source = cache_data
            else:
                # No cache at all — report the upstream error to the client
                raise HTTPException(status_code=502, detail=str(e))
        else:
            # Update the cache with the fresh data
            cache_data = source
            cache_ts = time.time()
            response.headers["X-Cache-Status"] = "MISS"

    # Calculate pagination
    total = len(source)
    total_pages = max(1, math.ceil(total / PER_PAGE))

    # Clamp page to valid range so out-of-bounds values don't cause errors
    page = max(1, min(page, total_pages))

    # Slice the data for the requested page
    start = (page - 1) * PER_PAGE
    end = start + PER_PAGE
    items = source[start:end]

    # Return the page of posts along with pagination metadata
    return {
        "data": items,
        "pagination": {
            "page": page,
            "per_page": PER_PAGE,
            "total": total,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
        },
    }
