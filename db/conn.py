import os
from pymongo import MongoClient
from pymongo.database import Database
import logging

logger = logging.getLogger(__name__)

# Global database connection
_client = None
_database = None

def get_database() -> Database:
    """
    Get MongoDB database connection (synchronous)
    """
    global _client, _database
    
    if _database is not None:
        return _database
    
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    db_name = os.getenv('MONGO_DB', 'courseScanner')
    
    try:
        _client = MongoClient(mongo_uri)
        _database = _client[db_name]
        
        # Test connection
        _database.command('ping')
        logger.info(f"Successfully connected to database: {db_name}")
        return _database
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise

def close_connection():
    """Close MongoDB connection"""
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed")