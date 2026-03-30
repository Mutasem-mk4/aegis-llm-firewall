from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.api.routes import router as chat_router
from app.api.admin import router as admin_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="Enterprise LLM Firewall for DLP and Security"
)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.PROJECT_VERSION}

app.include_router(chat_router, prefix="/api")
app.include_router(admin_router, prefix="/api")

# Mount CISO Visual Dashboard
import os
frontend_path = os.path.join(os.path.dirname(__file__), "frontend")
if not os.path.exists(frontend_path):
    os.makedirs(frontend_path)
    
app.mount("/dashboard", StaticFiles(directory=frontend_path, html=True), name="frontend")
