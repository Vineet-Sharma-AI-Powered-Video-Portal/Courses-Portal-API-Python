import hashlib
import json
from typing import Any, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def generate_etag(data: Dict[str, Any]) -> str:
    """
    Generate ETag from document data
    Uses a combination of document content and updatedAt timestamp
    """
    try:
        # Create a stable representation of the data
        etag_data = {
            "content": {k: v for k, v in data.items() if k not in ['_id', 'createdAt', 'updatedAt']},
            "updatedAt": data.get('updatedAt', '').isoformat() if isinstance(data.get('updatedAt'), datetime) else str(data.get('updatedAt', ''))
        }
        
        # Convert to JSON string and generate hash
        etag_string = json.dumps(etag_data, sort_keys=True, default=str)
        etag = hashlib.md5(etag_string.encode('utf-8')).hexdigest()
        
        return f'"{etag}"'
    except Exception as e:
        logger.error(f"Error generating ETag: {e}")
        return '"fallback-etag"'

def verify_etag(current_data: Dict[str, Any], if_match: str) -> bool:
    """
    Verify if the provided ETag matches the current data
    """
    if not if_match:
        return False
    
    current_etag = generate_etag(current_data)
    
    # Remove quotes if present
    if_match_clean = if_match.strip('"')
    current_etag_clean = current_etag.strip('"')
    
    return if_match_clean == current_etag_clean

def extract_etag(if_match_header: str) -> str:
    """
    Extract ETag value from If-Match header
    """
    if not if_match_header:
        return ""
    
    # Remove 'W/' prefix for weak validation and quotes
    etag = if_match_header.strip()
    if etag.startswith('W/"'):
        etag = etag[3:-1]
    elif etag.startswith('"'):
        etag = etag[1:-1]
    
    return etag

def verify_if_none_match(current_data: Dict[str, Any], if_none_match: str) -> bool:
    """
    Verify If-None-Match header for conditional GET requests
    Returns True if the resource should be considered not modified
    """
    if not if_none_match:
        return False
    
    current_etag = generate_etag(current_data)
    current_etag_clean = current_etag.strip('"')
    
    # Handle '*' wildcard - always consider as not modified
    if if_none_match.strip() == '*':
        return True
    
    # Handle multiple ETags (comma-separated)
    etags = [etag.strip().strip('"') for etag in if_none_match.split(',')]
    
    # Check if current ETag matches any of the provided ETags
    return current_etag_clean in etags