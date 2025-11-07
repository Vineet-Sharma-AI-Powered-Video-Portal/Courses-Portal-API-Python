import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv

from db.conn import get_database, close_connection

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs.txt', mode='a'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Course Video Portal API",
    description="A FastAPI backend for course video portal with MongoDB",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize database connection on startup"""
    logger.info("Starting Course Video API Server")
    try:
        # Test database connection (synchronous)
        db = get_database()
        db.command('ping')  # This is synchronous
        logger.info("Successfully connected to MongoDB")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    logger.info("Shutting down Course Video API Server")
    close_connection()

# Include routers
from routers import courses, course_contents, course_section_assets

app.include_router(courses.router, prefix="/api/v1", tags=["courses"])
app.include_router(course_contents.router, prefix="/api/v1", tags=["course-contents"])
app.include_router(course_section_assets.router, prefix="/api/v1", tags=["course-section-assets"])

@app.get("/")
async def root():
    return {"message": "Course Video Portal API", "status": "running"}

@app.get("/health")
async def health_check():
    try:
        db = get_database()
        db.command('ping')
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=os.getenv('LOG_LEVEL', 'info').lower()
    )