from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.section_bookmark_service import SectionBookmarkService
from auth.dependencies import get_current_active_user

router = APIRouter()

def get_section_bookmark_service():
    db = get_database()
    collection = db["sectionBookmarks"]
    return SectionBookmarkService(collection)

@router.get("/bookmarks", response_model=List[Dict[str, Any]])
async def get_user_bookmarks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    user_id: Optional[str] = Query(None, description="Filter by User ID"),
    include_inactive: bool = Query(True, description="Include inactive bookmarks"),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    
    """Get all bookmarks for the current user"""
    #print(user_id) 
    #user_id = current_user["_id"]
    is_active_filter = None if include_inactive else True

    return service.get_user_bookmarks(
        user_id=user_id,
        skip=skip,
        limit=limit,
        course_id=course_id,
        is_active = is_active_filter
    )

@router.get("/bookmarks/{bookmark_id}", response_model=Dict[str, Any])
async def get_bookmark(
    bookmark_id: str,
    response: Response,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get specific bookmark by ID"""
    user_id = current_user["_id"]
    bookmark, etag = service.get_bookmark_with_etag(bookmark_id, user_id)
    
    if not bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return bookmark

@router.head("/bookmarks/{bookmark_id}")
async def head_bookmark(
    bookmark_id: str,
    response: Response,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """HEAD request to get bookmark metadata including ETag"""
    user_id = current_user["_id"]
    bookmark, etag = service.get_bookmark_with_etag(bookmark_id, user_id)
    
    if not bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

@router.post("/bookmarks", response_model=Dict[str, Any])
async def create_bookmark(
    bookmark_data: Dict[str, Any],
    response: Response,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new bookmark"""
    print("Create " + current_user["_id"])
    try:
        user_id = current_user["_id"]
        
        # Ensure the bookmark is created for the current user
        # No Check required
        #if bookmark_data.get("userId") != user_id:
        #    raise HTTPException(status_code=403, detail="Cannot create bookmark for another user")
        
        bookmark = service.create_bookmark(bookmark_data, user_id)
        
        # Generate and add ETag for the newly created resource
        bookmark_with_etag, etag = service.get_bookmark_with_etag(bookmark["_id"], user_id)
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/bookmarks/{bookmark['_id']}"
            response.status_code = 201  # Created
        
        return bookmark
    except ValueError as e:
        if "already exists" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/bookmarks/{bookmark_id}", response_model=Dict[str, Any])
async def update_bookmark(
    bookmark_id: str,
    bookmark_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Update a bookmark"""
    print 
    try:
        #user_id = current_user["_id"]
        user_id = bookmark_data["userId"]
        print(user_id) 
        if if_match:
            # Atomic update with ETag verification
            updated_bookmark = service.atomic_update_bookmark(bookmark_id, bookmark_data, user_id, if_match)
            if not updated_bookmark:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
            print("if_match")
        else:
            # Regular update without ETag verification
            updated_bookmark, _ = service.update_bookmark(bookmark_id, bookmark_data, user_id)
            print("if_match NO")
        
        if not updated_bookmark:
            raise HTTPException(status_code=404, detail="Bookmark not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_bookmark_with_etag(bookmark_id, user_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_bookmark
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/bookmarks/{bookmark_id}")
async def delete_bookmark(
    bookmark_id: str,
    permanent: bool = Query(True, description="Permanently delete instead of soft delete"),
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a bookmark (soft delete by default)"""
    user_id = current_user["_id"]
    
    if permanent:
        deleted, etag_match = service.hard_delete_bookmark(bookmark_id, user_id, if_match)
    else:
        deleted, etag_match = service.delete_bookmark(bookmark_id, user_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    action = "permanently deleted" if permanent else "deleted"
    return {"message": f"Bookmark {action} successfully"}

@router.get("/bookmarks/search", response_model=List[Dict[str, Any]])
async def search_bookmarks(
    query: str = Query(..., description="Search in title and notes"),
    tags: str = Query(None, description="Comma-separated tags to filter by"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Search bookmarks by title, notes, or tags"""
    try:
        user_id = current_user["_id"]
        
        tag_list = [tag.strip() for tag in tags.split(",")] if tags else None
        
        results = service.search_bookmarks(
            user_id=user_id,
            query=query,
            tags=tag_list,
            course_id=course_id,
            skip=skip,
            limit=limit
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error searching bookmarks: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/sections/{section_id}/bookmarks", response_model=List[Dict[str, Any]])
async def get_section_bookmarks(
    section_id: str,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all bookmarks for a specific section"""
    user_id = current_user["_id"]
    bookmarks = service.get_bookmarks_by_section(user_id, section_id)
    return bookmarks

@router.get("/bookmarks/stats", response_model=Dict[str, Any])
async def get_bookmark_stats(
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get bookmark statistics for the current user"""
    user_id = current_user["_id"]
    stats = service.get_bookmark_stats(user_id)
    return stats

@router.patch("/bookmarks/{bookmark_id}/restore")
async def restore_bookmark(
    bookmark_id: str,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Restore a soft-deleted bookmark"""
    user_id = current_user["_id"]
    
    updated_bookmark, _ = service.update_bookmark(
        bookmark_id, 
        {"isActive": True}, 
        user_id
    )
    
    if not updated_bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    return {"message": "Bookmark restored successfully", "bookmark": updated_bookmark}