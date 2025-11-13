import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import time
from dotenv import load_dotenv

from db.conn import get_database, close_connection
from utils.system_info import system_collector

# Load environment variables
load_dotenv()

# Configure logging - Filter out watchfiles logs
class WatchFilesFilter(logging.Filter):
    def filter(self, record):
        # Filter out watchfiles logs
        if 'watchfiles' in record.name.lower():
            return False
        # Filter out the specific "1 change detected" message
        if 'change detected' in record.getMessage().lower():
            return False
        return True

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs.txt', mode='a'),
        logging.StreamHandler()
    ]
)

# Apply filter to root logger
logging.getLogger().addFilter(WatchFilesFilter())

# Also apply to uvicorn and watchfiles loggers specifically
for logger_name in ['watchfiles', 'uvicorn.error', 'uvicorn.access']:
    logging.getLogger(logger_name).setLevel(logging.WARNING)
    logging.getLogger(logger_name).addFilter(WatchFilesFilter())

logger = logging.getLogger(__name__)

# Rest of your server.py code remains the same...
app = FastAPI(
    title="Course Video Portal API",
    description="A FastAPI backend for course video portal with MongoDB and Social Auth" + 
                (" (Authentication: ENABLED)" if os.getenv("AUTH_ENABLED", "true").lower() == "true" else " (Authentication: DISABLED)"),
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
    #if is_auth_enabled():
    if os.getenv("AUTH_ENABLED", "true").lower() == "true":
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

# Add to server.py imports
from routers.section_bookmarks import router as section_bookmarks_router

# Add to server.py after other router includes
app.include_router(section_bookmarks_router, prefix="/api/v1", tags=["section-bookmarks"])

@app.get("/")
async def root():
    auth_status = "enabled" if os.getenv("AUTH_ENABLED", "true").lower() == "true" else "disabled"
    return {
        "message": "Course Video Portal API", 
        "status": "running",
        "authentication": auth_status,
        "timestamp": time.time()
    }

@app.get("/health")
async def health_check():
    """Comprehensive health check with system information"""
    try:
        # Check database connection
        db = get_database()
        db_status = "connected"
        db.command('ping')
    except Exception as e:
        db_status = f"disconnected: {str(e)}"

    # Get comprehensive system information
    system_info = system_collector.get_all_system_info()
    
    # Determine overall health status
    overall_health = "healthy"
    issues = []
    
    if "disconnected" in db_status:
        overall_health = "unhealthy"
        issues.append("database_connection")
    
    # Check critical system resources
    memory_usage = system_info.get("memory", {}).get("virtual", {}).get("usage_percent", 0)
    disk_usage = system_info.get("disk", {}).get("root", {}).get("usage_percent", 0)
    
    if memory_usage > 90:
        overall_health = "degraded"
        issues.append("high_memory_usage")
    
    if disk_usage > 90:
        overall_health = "degraded" 
        issues.append("high_disk_usage")
    
    return {
        "status": overall_health,
        "timestamp": system_info["timestamp"],
        "issues": issues,
        "database": db_status,
        "authentication": "enabled" if os.getenv("AUTH_ENABLED", "true").lower() == "true" else "disabled",
        "system": system_info
    }

@app.get("/health/basic")
async def health_check_basic():
    """Basic health check without detailed system info"""
    try:
        db = get_database()
        db.command('ping')
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": time.time()
        }
    except Exception as e:
        return {
            "status": "unhealthy", 
            "database": "disconnected", 
            "error": str(e),
            "timestamp": time.time()
        }

@app.get("/health/system")
async def health_check_system():
    """Detailed system information only"""
    system_info = system_collector.get_all_system_info()
    return system_info

@app.get("/health/database")
async def health_check_database():
    """Database health check only"""
    try:
        db = get_database()
        # Get database stats
        db_stats = db.command("dbStats")
        
        # Get collection counts
        collections = {}
        for collection_name in db.list_collection_names():
            collections[collection_name] = db[collection_name].count_documents({})
        
        return {
            "status": "healthy",
            "database": "connected",
            "stats": {
                "collections": collections,
                "total_documents": db_stats.get("objects", 0),
                "data_size_bytes": db_stats.get("dataSize", 0),
                "storage_size_bytes": db_stats.get("storageSize", 0),
                "index_size_bytes": db_stats.get("indexSize", 0)
            },
            "timestamp": time.time()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e),
            "timestamp": time.time()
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