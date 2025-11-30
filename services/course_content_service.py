from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
import re

from models.course_content import CourseContentModel
from utils.validation import validate_course_content_data, validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class CourseContentService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_contents(self, skip: int = 0, limit: int = 100, fields: List[str] = None) -> List[Dict[str, Any]]:
        try:
            # Build projection for field selection
            projection = self._build_projection(fields)
            
            cursor = self.collection.find({}, projection).skip(skip).limit(limit)
            contents = list(cursor)
            logger.info(f"Retrieved {len(contents)} course contents")
            return CourseContentModel.serialize_content_list(contents)
        except Exception as e:
            logger.error(f"Error retrieving course contents: {e}")
            raise

    def get_content_by_id(self, content_id: str, fields: List[str] = None) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(content_id):
                return None
            
            projection = self._build_projection(fields)
            content = self.collection.find_one({"_id": ObjectId(content_id)}, projection)
            return CourseContentModel.serialize_content(content)
        except Exception as e:
            logger.error(f"Error retrieving course content {content_id}: {e}")
            raise

    def get_content_with_etag(self, content_id: str, fields: List[str] = None) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course content with its ETag
        Returns (content_data, etag) tuple
        """
        try:
            if not validate_object_id(content_id):
                return None, None
            
            # For ETag generation, we need the full document
            content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not content:
                return None, None
            
            # Apply field projection for the returned data
            serialized_content = CourseContentModel.serialize_content(content)
            if fields:
                serialized_content = self._filter_fields(serialized_content, fields)
            
            etag = generate_etag(content)
            
            return serialized_content, etag
        except Exception as e:
            logger.error(f"Error retrieving course content with ETag {content_id}: {e}")
            raise

    def get_contents_by_course(self, course_id: str, fields: List[str] = None) -> List[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return []
            
            projection = self._build_projection(fields)
            cursor = self.collection.find({"courseId": ObjectId(course_id)}, projection)
            contents = list(cursor)
            logger.info(f"Retrieved {len(contents)} contents for course {course_id}")
            return CourseContentModel.serialize_content_list(contents)
        except Exception as e:
            logger.error(f"Error retrieving contents for course {course_id}: {e}")
            raise

    def search_in_transcript(self, keywords: List[str], course_id: Optional[str] = None, 
                           skip: int = 0, limit: int = 100, fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search for multiple keywords in lessonTranscript field
        Supports partial matches and case-insensitive search
        """
        try:
            if not keywords:
                return []
            
            # Build search query for multiple keywords
            search_conditions = []
            
            for keyword in keywords:
                if keyword.strip():  # Skip empty keywords
                    # Create regex pattern for case-insensitive partial match
                    regex_pattern = f".*{re.escape(keyword.strip())}.*"
                    search_conditions.append({
                        "lessonTranscript": {
                            "$regex": regex_pattern,
                            "$options": "i"  # Case insensitive
                        }
                    })
            
            if not search_conditions:
                return []
            
            # Combine conditions with AND logic (all keywords must match)
            query = {"$and": search_conditions}
            
            # Filter by course if course_id is provided
            if course_id and validate_object_id(course_id):
                query["courseId"] = ObjectId(course_id)
            
            # Build projection for field selection
            projection = self._build_projection(fields)
            
            # Execute search
            cursor = self.collection.find(query, projection).skip(skip).limit(limit)
            contents = list(cursor)
            
            logger.info(f"Found {len(contents)} contents matching keywords: {keywords}")
            return CourseContentModel.serialize_content_list(contents)
            
        except Exception as e:
            logger.error(f"Error searching in transcript: {e}")
            raise

    def search_in_multiple_fields(self, query: str, fields: List[str] = None, 
                                search_fields: List[str] = None, course_id: Optional[str] = None,
                                skip: int = 0, limit: int = 100, return_fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search for query string in multiple fields
        """
        try:
            if not query or not query.strip():
                return []
            
            search_query = query.strip()
            
            # Default fields to search in
            if search_fields is None:
                search_fields = ["title", "section", "lessonDescription", "lessonTranscript"]
            
            # Build search conditions for each field
            search_conditions = []
            
            for field in search_fields:
                search_conditions.append({
                    field: {
                        "$regex": f".*{re.escape(search_query)}.*",
                        "$options": "i"
                    }
                })
            
            # Combine conditions with OR logic
            query = {"$or": search_conditions}
            
            # Filter by course if course_id is provided
            if course_id and validate_object_id(course_id):
                query["courseId"] = ObjectId(course_id)
            
            # Build projection for field selection
            projection = self._build_projection(return_fields)
            
            # Execute search
            cursor = self.collection.find(query, projection).skip(skip).limit(limit)
            contents = list(cursor)
            
            logger.info(f"Found {len(contents)} contents matching '{search_query}' in fields: {search_fields}")
            return CourseContentModel.serialize_content_list(contents)
            
        except Exception as e:
            logger.error(f"Error searching in multiple fields: {e}")
            raise

    def advanced_search(self, search_criteria: Dict[str, Any], 
                       skip: int = 0, limit: int = 100, fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        Advanced search with multiple criteria
        """
        try:
            query = {}
            
            # Text search in transcript
            if search_criteria.get("transcript_keywords"):
                keywords = search_criteria["transcript_keywords"]
                if isinstance(keywords, str):
                    keywords = [keywords]
                
                transcript_conditions = []
                for keyword in keywords:
                    if keyword.strip():
                        transcript_conditions.append({
                            "lessonTranscript": {
                                "$regex": f".*{re.escape(keyword.strip())}.*",
                                "$options": "i"
                            }
                        })
                
                if transcript_conditions:
                    if len(transcript_conditions) == 1:
                        query.update(transcript_conditions[0])
                    else:
                        query["$and"] = transcript_conditions
            
            # Course filter
            if search_criteria.get("course_id") and validate_object_id(search_criteria["course_id"]):
                query["courseId"] = ObjectId(search_criteria["course_id"])
            
            # Section filter
            if search_criteria.get("section"):
                query["section"] = {
                    "$regex": f".*{re.escape(search_criteria['section'])}.*",
                    "$options": "i"
                }
            
            # Title filter
            if search_criteria.get("title"):
                query["title"] = {
                    "$regex": f".*{re.escape(search_criteria['title'])}.*",
                    "$options": "i"
                }
            
            # File size range
            if search_criteria.get("min_file_size") or search_criteria.get("max_file_size"):
                file_size_query = {}
                if search_criteria.get("min_file_size"):
                    file_size_query["$gte"] = search_criteria["min_file_size"]
                if search_criteria.get("max_file_size"):
                    file_size_query["$lte"] = search_criteria["max_file_size"]
                query["fileSizeBytes"] = file_size_query
            
            # Build projection for field selection
            projection = self._build_projection(fields)
            
            # Execute search
            cursor = self.collection.find(query, projection).skip(skip).limit(limit)
            contents = list(cursor)
            
            logger.info(f"Advanced search found {len(contents)} contents with criteria: {search_criteria}")
            return CourseContentModel.serialize_content_list(contents)
            
        except Exception as e:
            logger.error(f"Error in advanced search: {e}")
            raise

    def create_content(self, content_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new course content"""
        try:
            # Validate and clean data
            validated_data = self._validate_content_data(content_data)
            
            # Create content document
            content_doc = CourseContentModel.create_content(validated_data)
            
            # Insert into database
            result = self.collection.insert_one(content_doc)
            
            # Retrieve created content
            created_content = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course content with ID: {result.inserted_id}")
            
            return CourseContentModel.serialize_content(created_content)
        except Exception as e:
            logger.error(f"Error creating course content: {e}")
            raise

    def update_content(self, content_id: str, content_data: Dict[str, Any], if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """
        Update course content with ETag verification
        Returns (updated_content, is_etag_match) tuple
        """
        try:
            if not validate_object_id(content_id):
                return None, False
            
            # Get current content data for ETag verification
            current_content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not current_content:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_content, if_match):
                logger.warning(f"ETag mismatch for course content {content_id}")
                return None, False
            
            # Create update document
            update_doc = CourseContentModel.update_content(content_data)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(content_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated content
            updated_content = self.collection.find_one({"_id": ObjectId(content_id)})
            logger.info(f"Updated course content with ID: {content_id}")
            
            return CourseContentModel.serialize_content(updated_content), True
        except Exception as e:
            logger.error(f"Error updating course content {content_id}: {e}")
            raise

    def atomic_update_content(self, content_id: str, content_data: Dict[str, Any], if_match: str) -> Optional[Dict[str, Any]]:
        """
        Atomic update with mandatory ETag verification
        Raises exception on ETag mismatch
        """
        updated_content, etag_match = self.update_content(content_id, content_data, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_content

    def delete_content(self, content_id: str, if_match: str = None) -> tuple[bool, bool]:
        """
        Delete course content with ETag verification
        Returns (deleted, is_etag_match) tuple
        """
        try:
            if not validate_object_id(content_id):
                return False, False
            
            # Get current content data for ETag verification
            current_content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not current_content:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_content, if_match):
                logger.warning(f"ETag mismatch for course content deletion {content_id}")
                return False, False
            
            result = self.collection.delete_one({"_id": ObjectId(content_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course content with ID: {content_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting course content {content_id}: {e}")
            raise

    def _validate_content_data(self, content_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean course content data"""
        # Use the existing validation function
        return validate_course_content_data(content_data)

    def _build_projection(self, fields: List[str] = None) -> Dict[str, Any]:
        """
        Build MongoDB projection for field selection
        """
        if not fields:
            return {}  # Return all fields
        
        projection = {}
        for field in fields:
            if field.startswith('-'):
                # Exclude field
                projection[field[1:]] = 0
            else:
                # Include field
                projection[field] = 1
        
        # Always include _id unless explicitly excluded
        if '_id' not in projection and '-_id' not in [f[1:] if f.startswith('-') else f for f in fields]:
            projection['_id'] = 1
        
        return projection

    def _filter_fields(self, data: Dict[str, Any], fields: List[str]) -> Dict[str, Any]:
        """
        Filter document to include only specified fields
        """
        if not fields:
            return data
        
        result = {}
        for field in fields:
            if field in data:
                result[field] = data[field]
            elif '.' in field:
                # Handle nested fields
                parts = field.split('.')
                current = data
                for part in parts:
                    if part in current:
                        current = current[part]
                    else:
                        break
                else:
                    # All parts found, add to result
                    self._set_nested_field(result, field, current)
        
        return result

    def _set_nested_field(self, obj: Dict[str, Any], path: str, value: Any):
        """
        Set nested field in object
        """
        parts = path.split('.')
        current = obj
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value

    # Field presets for common use cases
    FIELD_PRESETS = {
        "minimal": ["_id", "title", "section", "courseId"],
        "basic": ["_id", "title", "section", "courseTitle", "videoFilename", "fileSizeBytes"],
        "transcript": ["_id", "title", "section", "lessonTranscript", "courseTitle"],
        "full": None,  # All fields
        "list": ["_id", "title", "section", "courseTitle", "lessonCount", "videoFilename"],
        "search_results": ["_id", "title", "section", "courseTitle", "lessonTranscript", "videoFilename"]
    }

    def get_field_preset(self, preset_name: str) -> List[str]:
        """
        Get predefined field set
        """
        return self.FIELD_PRESETS.get(preset_name, None)