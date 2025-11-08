import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import time
from dotenv import load_dotenv

from db.conn import get_database, close_connection
from auth.config import is_auth_enabled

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
    description="A FastAPI backend for course video portal with MongoDB and Social Auth" + 
                (" (Authentication: ENABLED)" if is_auth_enabled() else " (Authentication: DISABLED)"),
    version="1.0.0",
)

# CORS middleware - update for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize database connection on startup with retry logic"""
    logger.info("Starting Course Video API Server")
    
    # Log authentication status
    if is_auth_enabled():
        logger.info("🔐 Authentication is ENABLED")
    else:
        logger.warning("🔓 Authentication is DISABLED - all routes are publicly accessible")
    
    max_retries = 5
    retry_delay = 3  # seconds
    
    for attempt in range(max_retries):
        try:
            # Test database connection (synchronous)
            db = get_database()
            db.command('ping')
            logger.info("Successfully connected to MongoDB")
            
            # Ensure users collection exists and has indexes
            users_collection = db["users"]
            users_collection.create_index([("provider", 1), ("provider_id", 1)], unique=True)
            users_collection.create_index([("email", 1)])
            logger.info("Database indexes ensured")
            break
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(f"Failed to connect to MongoDB (attempt {attempt + 1}/{max_retries}): {e}")
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                logger.error(f"Failed to connect to MongoDB after {max_retries} attempts: {e}")
                logger.info("Application starting without database connection")

@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    logger.info("Shutting down Course Video API Server")
    close_connection()

# Include routers
from routers import courses, course_contents, course_section_assets
from routers.auth import router as auth_router

app.include_router(courses.router, prefix="/api/v1", tags=["courses"])
app.include_router(course_contents.router, prefix="/api/v1", tags=["course-contents"])
app.include_router(course_section_assets.router, prefix="/api/v1", tags=["course-section-assets"])
app.include_router(auth_router, prefix="/api/v1", tags=["authentication"])

@app.get("/")
async def root():
    auth_status = "enabled" if is_auth_enabled() else "disabled"
    return {
        "message": "Course Video Portal API", 
        "status": "running",
        "authentication": auth_status
    }

@app.get("/health")
async def health_check():
    try:
        db = get_database()
        db.command('ping')
        return {
            "status": "healthy", 
            "database": "connected",
            "authentication": "enabled" if is_auth_enabled() else "disabled"
        }
    except Exception as e:
        return {
            "status": "unhealthy", 
            "database": "disconnected", 
            "error": str(e),
            "authentication": "enabled" if is_auth_enabled() else "disabled"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=os.getenv('LOG_LEVEL', 'info').lower()
    )