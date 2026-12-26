import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .ai import semantic
from .ai.llm import get_llm
from .api import (
    admin,
    appointments,
    assistant,
    auth,
    billing,
    compare,
    devices,
    directory,
    doctor,
    family,
    laboratory,
    library,
    nursing,
    orders,
    patient,
    pharmacy,
    queue,
    reception,
    records,
    registers,
    scribe,
    telehealth,
    twin,
    wards,
)
from .config import get_settings
from .services import reminders


@asynccontextmanager
async def startup(_: FastAPI):
    # loading the search model takes several seconds; do it before the first question, without blocking
    threading.Thread(target=semantic.model, daemon=True).start()
    stop = threading.Event()
    threading.Thread(target=reminders.run, args=(stop,), daemon=True).start()
    yield
    stop.set()


app = FastAPI(title="AI Hospital Assistant API", version="0.1.0", lifespan=startup,
              docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.middleware("http")
async def protect(request: Request, call_next):
    # Browsers cannot add a custom header cross-site without a CORS preflight, which we never grant.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-requested-with") != "hospital-app":
        return JSONResponse({"detail": "Missing request header"}, status_code=403)
    # without a declared length the size limit below could be walked around
    if "chunked" in request.headers.get("transfer-encoding", "").lower():
        return JSONResponse({"detail": "Send a Content-Length"}, status_code=411)
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or int(length) > (get_settings().max_upload_mb + 1) * 1024 * 1024:
        return JSONResponse({"detail": "Request is too large"}, status_code=413)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


for module in (auth, directory, appointments, records, assistant, patient, doctor, admin, reception, nursing, queue,
               orders, laboratory, pharmacy, wards, billing, family, twin,
               compare, registers, scribe, library, devices, telehealth):
    app.include_router(module.router, prefix="/api")
app.include_router(admin.operations, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "llm": "groq" if get_llm() else "extractive"}
