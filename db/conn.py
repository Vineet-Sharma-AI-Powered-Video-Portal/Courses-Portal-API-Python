import os
from pymongo import MongoClient
from pymongo.database import Database
import logging

logger = logging.getLogger(__name__)

def get_database() -> Database:
    """
    Get MongoDB database connection
    """
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    db_name = os.getenv('MONGO_DB', 'course_video_portal')
    
    try:
        client = MongoClient(mongo_uri)
        database = client[db_name]
        logger.info(f"Connected to database: {db_name}")
        return database
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise