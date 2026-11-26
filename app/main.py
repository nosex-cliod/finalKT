from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.limiter import limiter
from app.modules.auth.router import router as auth_router
from app.modules.comments.router import router as comments_router
from app.modules.notifications.router import router as notifications_router
from app.modules.tickets.router import router as tickets_router
from app.modules.users.router import router as users_router

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Система заявок в техподдержку: FastAPI, PostgreSQL, JWT + RBAC, Celery, Docker.",
)

app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "Слишком много запросов. Попробуйте позже."},
        headers={"Retry-After": "60"},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,  # явный список origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(tickets_router)
app.include_router(comments_router)
app.include_router(notifications_router)


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}
