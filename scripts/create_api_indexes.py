"""
Script to create indexes for API key management collections
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.conn import get_database

def create_api_key_indexes():
    """Create indexes for API key collections"""
    db = get_database()
    
    # API Keys collection indexes
    api_keys = db["api_keys"]
    
    # Index for user_id queries
    api_keys.create_index([("user_id", 1)])
    
    # Index for key_prefix (for lookups)
    api_keys.create_index([("key_prefix", 1)])
    
    # Index for key_hash (for authentication)
    api_keys.create_index([("key_hash", 1)], unique=True)
    
    # Index for active keys with expiry
    api_keys.create_index([
        ("is_active", 1),
        ("expires_at", 1),
        ("last_used_at", 1)
    ])
    
    # Index for user_id + is_active
    api_keys.create_index([
        ("user_id", 1),
        ("is_active", 1)
    ])
    
    # API Audit collection indexes
    api_audit = db["api_audit_logs"]
    
    # Index for api_key_id queries
    api_audit.create_index([("api_key_id", 1)])
    
    # Index for user_id queries
    api_audit.create_index([("user_id", 1)])
    
    # Index for timestamp queries (for time-based lookups)
    api_audit.create_index([("timestamp", -1)])
    
    # Compound index for api_key_id + timestamp
    api_audit.create_index([
        ("api_key_id", 1),
        ("timestamp", -1)
    ])
    
    # Compound index for user_id + timestamp
    api_audit.create_index([
        ("user_id", 1),
        ("timestamp", -1)
    ])
    
    # Index for endpoint queries
    api_audit.create_index([("endpoint", 1)])
    
    # Index for action queries
    api_audit.create_index([("action", 1)])
    
    print("API key indexes created successfully")

if __name__ == "__main__":
    create_api_key_indexes()