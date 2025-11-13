from fastapi import APIRouter
from services.health_service import HealthService

router = APIRouter()

@router.get("/health")
async def health_check():
    """Comprehensive health check with system information"""
    return await HealthService.get_comprehensive_health()

@router.get("/health/basic")
async def health_check_basic():
    """Basic health check without detailed system info"""
    return await HealthService.get_basic_health()

@router.get("/health/system")
async def health_check_system():
    """Detailed system information only"""
    return await HealthService.get_system_info()

@router.get("/health/database")
async def health_check_database():
    """Database health check only"""
    return await HealthService.get_database_health()