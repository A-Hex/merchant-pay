from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.contexts.alerts.api.router import router as alerts_router
from app.contexts.analytics.api.router import collections_router, insights_router
from app.contexts.analytics.api.router import router as analytics_router
from app.contexts.customers.api.router import router as customers_router
from app.contexts.identity.api.router import router as identity_router
from app.contexts.identity.infrastructure.login_throttle import LoginThrottle
from app.contexts.ledger.api.imports_router import router as imports_router
from app.contexts.ledger.api.router import router as ledger_router
from app.contexts.loyalty.api.router import router as loyalty_router
from app.contexts.public.api.router import DemoRequestLimiter
from app.contexts.public.api.router import router as public_router
from app.contexts.reports.api.router import router as reports_router
from app.contexts.simulation.api.router import router as simulation_router
from app.shared.api.errors import register_error_handlers
from app.shared.api.security import SecurityMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    docs = settings.api_docs_enabled
    app = FastAPI(title="CEO-Pay API", version="0.1.0", docs_url="/api/docs" if docs else None,
                  redoc_url=None, openapi_url="/api/openapi.json" if docs else None)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
    register_error_handlers(app)
    app.add_middleware(SecurityMiddleware, allowed_origins=settings.cors_origins)
    app.state.login_throttle = LoginThrottle()
    app.state.demo_request_limiter = DemoRequestLimiter()

    api = APIRouter(prefix="/api/v1")
    api.include_router(identity_router)
    api.include_router(ledger_router)
    api.include_router(analytics_router)
    api.include_router(collections_router)
    api.include_router(insights_router)
    api.include_router(alerts_router)
    api.include_router(simulation_router)
    api.include_router(customers_router)
    api.include_router(loyalty_router)
    api.include_router(reports_router)
    api.include_router(imports_router)
    api.include_router(public_router)
    app.include_router(api)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
