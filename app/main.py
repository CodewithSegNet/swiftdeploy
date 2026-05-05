import os
import time
import random
import asyncio

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

app = FastAPI()

MODE        = os.getenv("MODE", "stable")
APP_VERSION = os.getenv("APP_VERSION", "v1")
START_TIME  = time.time()

# ── Chaos state ──────────────────────────────────────────────────────────────
_chaos: dict = {"mode": None}   # keys: mode, duration, rate


# ── Middleware: attach X-Mode header on every response (canary only) ─────────
@app.middleware("http")
async def attach_mode_header(request: Request, call_next):
    # Apply chaos effects before processing
    chaos_mode = _chaos.get("mode")

    if MODE == "canary" and chaos_mode == "slow":
        duration = _chaos.get("duration", 1)
        await asyncio.sleep(duration)

    if MODE == "canary" and chaos_mode == "error":
        rate = _chaos.get("rate", 0.5)
        if random.random() < rate:
            response = JSONResponse(
                status_code=500,
                content={"error": "chaos-induced error", "mode": "canary"},
            )
            response.headers["X-Mode"] = "canary"
            return response

    response = await call_next(request)

    if MODE == "canary":
        response.headers["X-Mode"] = "canary"

    return response


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "message": f"Welcome to SwiftDeploy — running in {MODE} mode",
        "mode":      MODE,
        "version":   APP_VERSION,
        "timestamp": time.time(),
    }


@app.get("/healthz")
def healthz():
    return {
        "status": "ok",
        "uptime": int(time.time() - START_TIME),
    }


@app.post("/chaos")
async def chaos(request: Request):
    """Simulate degraded behaviour (canary mode only)."""
    if MODE != "canary":
        return JSONResponse(
            status_code=403,
            content={"error": "chaos endpoint only available in canary mode"},
        )

    body = await request.json()
    mode = body.get("mode")

    if mode == "slow":
        duration = body.get("duration", 1)
        _chaos.update({"mode": "slow", "duration": duration})
        return {"status": "chaos active", "mode": "slow", "duration": duration}

    elif mode == "error":
        rate = body.get("rate", 0.5)
        _chaos.update({"mode": "error", "rate": rate})
        return {"status": "chaos active", "mode": "error", "rate": rate}

    elif mode == "recover":
        _chaos.update({"mode": None})
        return {"status": "chaos cleared"}

    else:
        return JSONResponse(
            status_code=400,
            content={"error": f"unknown chaos mode: {mode!r}"},
        )

