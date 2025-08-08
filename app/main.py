from fastapi import FastAPI
from fastapi.responses import UJSONResponse

from app.models import create_db_tables
from app.endpoints.activities import router as activities_router
from app.endpoints.buildings import router as buildings_router
from app.endpoints.organizations import router as organizations_router


def get_app() -> FastAPI:
    create_db_tables()
    app_ = FastAPI(
        title="Organization Catalog API",
        description="API for managing and searching organizations, buildings, and activities",
        version="1.0.0",
        docs_url=f"/docs",
        redoc_url=f"/redocs",
        openapi_url=f"/openapi.json",
        default_response_class=UJSONResponse,
    )

    app_.include_router(activities_router, prefix="/activities", tags=["activities"])
    app_.include_router(buildings_router, prefix="/buildings", tags=["buildings"])
    app_.include_router(
        organizations_router, prefix="/organizations", tags=["organizations"]
    )

    return app_


app = get_app()
