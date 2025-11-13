import logging
import time
from db.conn import get_database
from utils.system_info import system_collector
import os

logger = logging.getLogger(__name__)

class HealthService:
    @staticmethod
    async def get_basic_health():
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

    @staticmethod
    async def get_comprehensive_health():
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

    @staticmethod
    async def get_system_info():
        """Detailed system information only"""
        system_info = system_collector.get_all_system_info()
        return system_info

    @staticmethod
    async def get_database_health():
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