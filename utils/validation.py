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