# Data Sanitization Proxy

A Python backend (FastAPI) that proxies and sanitizes posts from an upstream legacy API, plus a minimal React frontend (Vite) that consumes it.

## Quick Start

| Script | What it does |
|---|---|
| `start-backend.bat` | Installs pip deps and starts the backend on http://localhost:8000 |
| `start-frontend.bat` | Installs npm deps and starts the frontend on http://localhost:5173 |

## Backend

**Requirements:** Python 3.10+

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

### API

`GET http://localhost:8000/api/posts?page=<n>` — Returns 8 sanitized posts per page. Sets header `X-Cache-Status: HIT|MISS`.

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `UPSTREAM_URL` | `https://jsonplaceholder.typicode.com/posts` | Upstream posts URL |
| `CACHE_TTL` | `30` | Cache TTL in seconds |

## Frontend

**Requirements:** Node.js 18+

```bash
cd frontend
npm install
npm run dev
```

The frontend expects the backend at `http://localhost:8000`. If the backend runs on a different origin, update the fetch URL in `src/App.jsx`.
