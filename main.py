from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os

from routers.image_editor import router as editor_router

# Create required directories
os.makedirs("uploads", exist_ok=True)
os.makedirs("static", exist_ok=True)

app = FastAPI(
    title="Pixelab API",
    description="AI-powered image editor – add text and apply filters to images",
    version="1.0.0",
)

# CORS – allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(editor_router)

# Serve static frontend files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    """Serve the main app."""
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "app": "Pixelab"}
