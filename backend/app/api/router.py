from fastapi import APIRouter

from app.api.routes import admin, auth, nl_query, stats, student

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(student.router)
api_router.include_router(admin.router)
api_router.include_router(nl_query.router)
api_router.include_router(stats.router)
