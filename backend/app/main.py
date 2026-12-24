from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.api import api_router
# Import all models to ensure they are registered with Base metadata
import app.models  # noqa: F401
from app.models.compliance import Framework

# Create tables if they do not exist and seed default frameworks on empty DBs
try:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as _db:
        if _db.query(Framework).count() == 0:
            from seed_frameworks import seed_frameworks
            seed_frameworks()
except Exception as _init_err:
    print(f"Startup DB initialization note: {_init_err}")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-Powered Compliance & Risk Review Harness - Evidence-to-Control Traceability API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else ["*"],
    allow_origin_regex=r"^https:\/\/.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Inject standard enterprise security headers into all responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


# Centralized Exception Handlers
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    """Standardized HTTP error response envelope while preserving detail for backward compatibility."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "status_code": exc.status_code,
            "message": exc.detail if isinstance(exc.detail, str) else "HTTP Exception",
            "detail": exc.detail,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Formats Pydantic validation failures into clear, user-readable diagnostics."""
    error_messages = []
    for err in exc.errors():
        field = " -> ".join([str(loc) for loc in err.get("loc", [])])
        error_messages.append(f"{field}: {err.get('msg', 'Validation error')}")

    return JSONResponse(
        status_code=422,
        content={
            "error": True,
            "status_code": 422,
            "message": "Input validation failed for the requested operation.",
            "detail": error_messages,
        },
    )


# Include main API router with prefix
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "VeriDexa API",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
    }


@app.get("/", tags=["System"])
def root():
    return {
        "name": settings.PROJECT_NAME,
        "tagline": "AI-Powered Compliance & Risk Review Harness",
        "docs": "/docs",
        "health": "/health",
        "api_v1": settings.API_V1_STR,
    }
