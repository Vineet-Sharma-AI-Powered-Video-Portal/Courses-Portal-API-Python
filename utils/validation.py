import logging
from bson import ObjectId
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

def validate_object_id(obj_id: str) -> bool:
    """Validate if string is a valid ObjectId"""
    try:
        return ObjectId.is_valid(obj_id)
    except Exception:
        return False

def convert_object_ids(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert string ObjectIds to actual ObjectIds in nested data"""
    result = {}
    for key, value in data.items():
        if key.endswith('Id') and isinstance(value, str) and validate_object_id(value):
            result[key] = ObjectId(value)
        elif isinstance(value, dict):
            result[key] = convert_object_ids(value)
        elif isinstance(value, list):
            result[key] = [convert_object_ids(item) if isinstance(item, dict) else item for item in value]
        else:
            result[key] = value
    return result

def validate_course_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean course data"""
    required_fields = ['key', 'title', 'folderName', 'sizeBytes', 'sectionCount', 'totalVideos']
    
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    
    # Ensure proper types
    if not isinstance(data['sizeBytes'], int) or data['sizeBytes'] < 0:
        raise ValueError("sizeBytes must be a positive integer")
    
    if not isinstance(data['sectionCount'], int) or data['sectionCount'] < 0:
        raise ValueError("sectionCount must be a positive integer")
    
    if not isinstance(data['totalVideos'], int) or data['totalVideos'] < 0:
        raise ValueError("totalVideos must be a positive integer")
    
    # Set defaults for optional fields
    data.setdefault('courseDescription', '')
    data.setdefault('courseDescriptionQandA', '')
    data.setdefault('courseImg', '')
    data.setdefault('courseThumb', '')
    data.setdefault('isYouTube', False)
    data.setdefault('youTubePlayListURL', '')
    data.setdefault('courseAssets', [])
    
    # Validate courseAssets structure
    for asset in data['courseAssets']:
        if not isinstance(asset, dict) or 'filename' not in asset or 'filetype' not in asset:
            raise ValueError("Invalid course asset structure")
    
    return data

def validate_course_content_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean course content data"""
    required_fields = ['courseTitle', 'title', 'section', 'videoFilename', 'fileSizeBytes', 'lessonCount', 'courseId']
    
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    
    # Validate courseId
    if not validate_object_id(data['courseId']):
        raise ValueError("Invalid courseId")
    
    # Ensure proper types
    if not isinstance(data['fileSizeBytes'], int) or data['fileSizeBytes'] < 0:
        raise ValueError("fileSizeBytes must be a positive integer")
    
    if not isinstance(data['lessonCount'], int) or data['lessonCount'] < 0:
        raise ValueError("lessonCount must be a positive integer")
    
    # Set defaults for optional fields
    data.setdefault('lessonDescription', '')
    data.setdefault('lessonImg', '')
    data.setdefault('topicThumb', '')
    data.setdefault('lessonTranscript', '')
    data.setdefault('sectionDocs', 0)
    data.setdefault('sectionPDF', 0)
    data.setdefault('sectionAssets', 0)
    data.setdefault('isYouTube', False)
    data.setdefault('youTubePlayListURL', '')
    data.setdefault('youTubeURL', '')
    
    return data

def validate_section_assets_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean course section assets data"""
    required_fields = ['sectionFolder', 'courseId']
    
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    
    # Validate courseId
    if not validate_object_id(data['courseId']):
        raise ValueError("Invalid courseId")
    
    # Set defaults for optional fields
    data.setdefault('sectionDocs', [])
    data.setdefault('sectionPDF', [])
    data.setdefault('sectionAssets', [])
    
    # Validate sectionAssets structure
    for asset in data['sectionAssets']:
        if not isinstance(asset, dict) or 'filename' not in asset or 'filetype' not in asset:
            raise ValueError("Invalid section asset structure")
    
    return data

def validate_api_key_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate API key creation/update data"""
    validated_data = {}
    
    # Required fields for creation
    if "name" in data:
        name = data["name"].strip()
        if not name or len(name) > 100:
            raise ValueError("Name must be 1-100 characters")
        validated_data["name"] = name
    
    if "description" in data:
        description = data["description"].strip() if data["description"] else ""
        if len(description) > 500:
            raise ValueError("Description must be less than 500 characters")
        validated_data["description"] = description
    
    if "permissions" in data:
        if not isinstance(data["permissions"], list):
            raise ValueError("Permissions must be a list")
        validated_data["permissions"] = data["permissions"]
    
    if "rate_limit" in data:
        rate_limit = int(data["rate_limit"])
        if rate_limit < 1 or rate_limit > 10000:
            raise ValueError("Rate limit must be between 1 and 10000")
        validated_data["rate_limit"] = rate_limit
    
    if "validity_days" in data and data["validity_days"] is not None:
        validity_days = int(data["validity_days"])
        if validity_days < 1 or validity_days > 365:
            raise ValueError("Validity days must be between 1 and 365")
        validated_data["validity_days"] = validity_days
    
    if "is_active" in data:
        validated_data["is_active"] = bool(data["is_active"])
    
    return validated_data

def validate_api_key_format(api_key: str) -> bool:
    """Validate API key format"""
    if not api_key:
        return False
    
    # Check if it's a raw key (64 hex chars)
    if len(api_key) == 64 and all(c in "0123456789abcdef" for c in api_key.lower()):
        return True
    
    # Check if it has kplabs_ prefix
    if api_key.startswith("kplabs_") and len(api_key) > 7:
        # Remove prefix and check remaining
        key_part = api_key[7:]
        return len(key_part) == 64 and all(c in "0123456789abcdef" for c in key_part.lower())
    
    return False