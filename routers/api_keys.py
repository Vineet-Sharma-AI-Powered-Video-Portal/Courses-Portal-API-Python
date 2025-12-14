from fastapi import APIRouter, HTTPException, Depends, Query, Request, status
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime

from pydantic import BaseModel, Field, validator
from db.conn import get_database
from services.api_key_service import APIKeyService
from services.api_audit_service import APIAuditService
from auth.dependencies import get_current_active_user, get_current_admin_user
from auth.roles import user_has_role
from utils.validation import validate_object_id

logger = logging.getLogger(__name__)

router = APIRouter()

def get_api_key_service():
    db = get_database()
    collection = db["api_keys"]
    return APIKeyService(collection)

def get_api_audit_service():
    db = get_database()
    collection = db["api_audit_logs"]
    return APIAuditService(collection)

# Pydantic models
class CreateAPIKeyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Name for the API key")
    description: Optional[str] = Field(None, max_length=500, description="Description of the API key usage")
    permissions: List[str] = Field(default=[], description="List of permissions for the API key")
    rate_limit: int = Field(default=1000, ge=1, le=10000, description="Requests per minute limit")
    validity_days: Optional[int] = Field(None, ge=1, le=365, description="Number of days until key expires")

class UpdateAPIKeyRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    permissions: Optional[List[str]] = Field(None)
    rate_limit: Optional[int] = Field(None, ge=1, le=10000)
    is_active: Optional[bool] = Field(None)
    expires_at: Optional[datetime] = Field(None)

class APIKeyResponse(BaseModel):
    _id: str
    name: str
    user_id: str
    key_prefix: str
    description: Optional[str]
    permissions: List[str]
    rate_limit: int
    is_active: bool
    created_at: str
    updated_at: str
    last_used_at: Optional[str]
    expires_at: Optional[str]
    usage_count: int
    is_expired: bool
    is_valid: bool

class APIKeyCreateResponse(APIKeyResponse):
    api_key: str
    api_key_full: str

# User endpoints
@router.post("/api-keys", response_model=Dict[str, Any])
async def create_api_key(
    api_key_data: CreateAPIKeyRequest,
    request: Request,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new API key for the current user"""
    try:
        # Prepare data for creation
        data = {
            "user_id": current_user["_id"],
            "name": api_key_data.name,
            "description": api_key_data.description,
            "permissions": api_key_data.permissions,
            "rate_limit": api_key_data.rate_limit,
            "validity_days": api_key_data.validity_days
        }
        
        # Create API key
        api_key = service.create_api_key(data, current_user["_id"])
        
        # Log audit event
        audit_service = get_api_audit_service()
        audit_service.log_api_event({
            "api_key_id": api_key["_id"],
            "user_id": current_user["_id"],
            "action": "api_key_created",
            "ip_address": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", ""),
            "metadata": {
                "key_name": api_key_data.name
            }
        })
        
        logger.info(f"User {current_user['email']} created API key: {api_key['_id']}")
        
        # Important: Show API key only once
        return {
            "message": "API key created successfully. Save this key now as it won't be shown again.",
            "api_key": api_key,
            "warning": "Store this API key securely. You won't be able to retrieve it again."
        }
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key"
        )

@router.get("/api-keys", response_model=List[Dict[str, Any]])
async def get_my_api_keys(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all API keys for the current user"""
    try:
        api_keys = service.get_user_api_keys(current_user["_id"])
        return api_keys[skip:skip + limit]
    except Exception as e:
        logger.error(f"Error retrieving user API keys: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve API keys"
        )

@router.get("/api-keys/{api_key_id}", response_model=Dict[str, Any])
async def get_api_key(
    api_key_id: str,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get specific API key details"""
    try:
        # Get all user's API keys and find the specific one
        api_keys = service.get_user_api_keys(current_user["_id"])
        api_key = next((key for key in api_keys if key["_id"] == api_key_id), None)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        return api_key
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve API key"
        )

@router.put("/api-keys/{api_key_id}", response_model=Dict[str, Any])
async def update_api_key(
    api_key_id: str,
    update_data: UpdateAPIKeyRequest,
    request: Request,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Update an API key"""
    try:
        if not validate_object_id(api_key_id):
            raise HTTPException(status_code=400, detail="Invalid API key ID format")
        
        # First check if user owns this API key
        api_keys = service.get_user_api_keys(current_user["_id"])
        api_key = next((key for key in api_keys if key["_id"] == api_key_id), None)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        # Prepare update data
        update_dict = update_data.dict(exclude_unset=True)
        
        # Update API key
        updated_key = service.update_api_key(api_key_id, update_dict, current_user["_id"])
        
        if not updated_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Failed to update API key"
            )
        
        # Log audit event
        audit_service = get_api_audit_service()
        audit_service.log_api_event({
            "api_key_id": api_key_id,
            "user_id": current_user["_id"],
            "action": "api_key_updated",
            "ip_address": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", ""),
            "metadata": {
                "updated_fields": list(update_dict.keys())
            }
        })
        
        logger.info(f"User {current_user['email']} updated API key: {api_key_id}")
        
        return updated_key
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update API key"
        )

@router.post("/api-keys/{api_key_id}/revoke")
async def revoke_api_key(
    api_key_id: str,
    request: Request,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Revoke/disable an API key"""
    try:
        if not validate_object_id(api_key_id):
            raise HTTPException(status_code=400, detail="Invalid API key ID format")
        
        # First check if user owns this API key
        api_keys = service.get_user_api_keys(current_user["_id"])
        api_key = next((key for key in api_keys if key["_id"] == api_key_id), None)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        # Revoke API key
        success = service.revoke_api_key(api_key_id, current_user["_id"])
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Failed to revoke API key"
            )
        
        # Log audit event
        audit_service = get_api_audit_service()
        audit_service.log_api_event({
            "api_key_id": api_key_id,
            "user_id": current_user["_id"],
            "action": "api_key_revoked",
            "ip_address": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", ""),
            "metadata": {}
        })
        
        logger.info(f"User {current_user['email']} revoked API key: {api_key_id}")
        
        return {"message": "API key revoked successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error revoking API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke API key"
        )

@router.delete("/api-keys/{api_key_id}")
async def delete_api_key(
    api_key_id: str,
    request: Request,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Permanently delete an API key"""
    try:
        if not validate_object_id(api_key_id):
            raise HTTPException(status_code=400, detail="Invalid API key ID format")
        
        # First check if user owns this API key
        api_keys = service.get_user_api_keys(current_user["_id"])
        api_key = next((key for key in api_keys if key["_id"] == api_key_id), None)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        # Delete API key
        success = service.delete_api_key(api_key_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Failed to delete API key"
            )
        
        # Log audit event
        audit_service = get_api_audit_service()
        audit_service.log_api_event({
            "api_key_id": api_key_id,
            "user_id": current_user["_id"],
            "action": "api_key_deleted",
            "ip_address": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", ""),
            "metadata": {}
        })
        
        logger.info(f"User {current_user['email']} deleted API key: {api_key_id}")
        
        return {"message": "API key deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete API key"
        )

@router.get("/api-keys/{api_key_id}/usage", response_model=Dict[str, Any])
async def get_api_key_usage(
    api_key_id: str,
    days: int = Query(30, ge=1, le=365),
    audit_service: APIAuditService = Depends(get_api_audit_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get usage statistics for an API key"""
    try:
        if not validate_object_id(api_key_id):
            raise HTTPException(status_code=400, detail="Invalid API key ID format")
        
        # Check if user owns this API key
        api_key_service = get_api_key_service()
        api_keys = api_key_service.get_user_api_keys(current_user["_id"])
        api_key = next((key for key in api_keys if key["_id"] == api_key_id), None)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        # Get usage stats
        stats = audit_service.get_api_usage_stats(api_key_id=api_key_id, days=days)
        
        return {
            "api_key_id": api_key_id,
            "api_key_name": api_key.get("name", ""),
            "statistics": stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting API key usage: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API key usage"
        )

@router.get("/api-keys/{api_key_id}/audit", response_model=List[Dict[str, Any]])
async def get_api_key_audit(
    api_key_id: str,
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0),
    audit_service: APIAuditService = Depends(get_api_audit_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get audit logs for an API key"""
    try:
        if not validate_object_id(api_key_id):
            raise HTTPException(status_code=400, detail="Invalid API key ID format")
        
        # Check if user owns this API key
        api_key_service = get_api_key_service()
        api_keys = api_key_service.get_user_api_keys(current_user["_id"])
        api_key = next((key for key in api_keys if key["_id"] == api_key_id), None)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        # Get audit logs
        audit_logs = audit_service.get_api_key_events(api_key_id, limit, skip)
        
        return audit_logs
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting API key audit: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API key audit"
        )

@router.get("/api-keys/stats/me", response_model=Dict[str, Any])
async def get_my_api_key_stats(
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get API key statistics for current user"""
    try:
        stats = service.get_api_key_stats(current_user["_id"])
        return stats
    except Exception as e:
        logger.error(f"Error getting API key stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API key statistics"
        )

# Admin endpoints
@router.get("/admin/api-keys", response_model=List[Dict[str, Any]])
async def get_all_api_keys(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Get all API keys (admin only)"""
    try:
        if user_id:
            if not validate_object_id(user_id):
                raise HTTPException(status_code=400, detail="Invalid user ID format")
            
            api_keys = service.get_user_api_keys(user_id)
            return api_keys[skip:skip + limit]
        else:
            api_keys = service.get_all_api_keys(skip, limit)
            return api_keys
    except Exception as e:
        logger.error(f"Error retrieving all API keys: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve API keys"
        )

@router.post("/admin/api-keys/{user_id}")
async def admin_create_api_key(
    user_id: str,
    api_key_data: CreateAPIKeyRequest,
    request: Request,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Create API key for a user (admin only)"""
    try:
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        # Prepare data for creation
        data = {
            "user_id": user_id,
            "name": api_key_data.name,
            "description": api_key_data.description,
            "permissions": api_key_data.permissions,
            "rate_limit": api_key_data.rate_limit,
            "validity_days": api_key_data.validity_days
        }
        
        # Create API key
        api_key = service.create_api_key(data, current_user["_id"])
        
        # Log audit event
        audit_service = get_api_audit_service()
        audit_service.log_api_event({
            "api_key_id": api_key["_id"],
            "user_id": user_id,
            "action": "admin_api_key_created",
            "ip_address": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", ""),
            "metadata": {
                "created_by_admin": current_user["_id"],
                "key_name": api_key_data.name
            }
        })
        
        logger.info(f"Admin {current_user['email']} created API key for user {user_id}: {api_key['_id']}")
        
        return {
            "message": "API key created successfully",
            "api_key": api_key,
            "warning": "Store this API key securely. You won't be able to retrieve it again."
        }
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating admin API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key"
        )

@router.post("/admin/api-keys/{api_key_id}/revoke")
async def admin_revoke_api_key(
    api_key_id: str,
    request: Request,
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Revoke any API key (admin only)"""
    try:
        if not validate_object_id(api_key_id):
            raise HTTPException(status_code=400, detail="Invalid API key ID format")
        
        # Revoke API key
        success = service.revoke_api_key(api_key_id, current_user["_id"])
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Failed to revoke API key"
            )
        
        # Log audit event
        audit_service = get_api_audit_service()
        audit_service.log_api_event({
            "api_key_id": api_key_id,
            "user_id": current_user["_id"],
            "action": "admin_api_key_revoked",
            "ip_address": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", ""),
            "metadata": {
                "revoked_by_admin": current_user["_id"]
            }
        })
        
        logger.info(f"Admin {current_user['email']} revoked API key: {api_key_id}")
        
        return {"message": "API key revoked successfully"}
        
    except Exception as e:
        logger.error(f"Error revoking API key as admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke API key"
        )

@router.get("/admin/api-keys/stats", response_model=Dict[str, Any])
async def get_all_api_key_stats(
    service: APIKeyService = Depends(get_api_key_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Get API key statistics for all users (admin only)"""
    try:
        stats = service.get_api_key_stats()
        return stats
    except Exception as e:
        logger.error(f"Error getting all API key stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API key statistics"
        )

@router.get("/admin/api-audit", response_model=List[Dict[str, Any]])
async def get_all_api_audit(
    hours: int = Query(24, ge=1, le=168, description="Hours to look back"),
    limit: int = Query(100, ge=1, le=1000),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    audit_service: APIAuditService = Depends(get_api_audit_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Get all API audit logs (admin only)"""
    try:
        if user_id and validate_object_id(user_id):
            audit_logs = audit_service.get_user_api_events(user_id, limit, 0)
        else:
            audit_logs = audit_service.get_recent_api_events(hours, limit)
        
        return audit_logs
    except Exception as e:
        logger.error(f"Error getting API audit: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API audit"
        )

@router.get("/admin/api-usage/stats", response_model=Dict[str, Any])
async def get_all_api_usage_stats(
    days: int = Query(30, ge=1, le=365),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    audit_service: APIAuditService = Depends(get_api_audit_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Get API usage statistics (admin only)"""
    try:
        stats = audit_service.get_api_usage_stats(user_id=user_id, days=days)
        return stats
    except Exception as e:
        logger.error(f"Error getting API usage stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API usage statistics"
        )

@router.post("/admin/api-audit/cleanup")
async def cleanup_old_api_audit(
    days_old: int = Query(90, ge=30, le=365, description="Clean up logs older than X days"),
    audit_service: APIAuditService = Depends(get_api_audit_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Clean up old API audit logs (admin only)"""
    try:
        cleaned_count = audit_service.cleanup_old_audit_logs(days_old)
        
        return {
            "message": f"Cleaned up {cleaned_count} old API audit logs",
            "cleaned_count": cleaned_count,
            "days_old": days_old
        }
    except Exception as e:
        logger.error(f"Error cleaning up API audit: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clean up API audit"
        )