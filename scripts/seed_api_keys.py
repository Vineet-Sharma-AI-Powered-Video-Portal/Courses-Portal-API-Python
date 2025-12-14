"""
Script to seed sample API key data for testing
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.conn import get_database
from bson import ObjectId
from datetime import datetime, timedelta

def seed_sample_api_keys():
    """Seed sample API key data"""
    db = get_database()
    
    # Get a sample user
    user = db["users"].find_one()
    if not user:
        print("No users found in database. Please create a user first.")
        return
    
    user_id = str(user["_id"])
    
    # Sample API keys
    sample_api_keys = [
        {
            "name": "Web Application Key",
            "user_id": user_id,
            "description": "API key for web application frontend",
            "permissions": ["read:courses", "read:contents"],
            "rate_limit": 1000,
            "is_active": True,
            "created_at": datetime.utcnow() - timedelta(days=30),
            "expires_at": datetime.utcnow() + timedelta(days=330),
            "usage_count": 1500
        },
        {
            "name": "Mobile App Key",
            "user_id": user_id,
            "description": "API key for mobile application",
            "permissions": ["read:courses", "read:contents", "write:progress"],
            "rate_limit": 500,
            "is_active": True,
            "created_at": datetime.utcnow() - timedelta(days=15),
            "expires_at": datetime.utcnow() + timedelta(days=180),
            "usage_count": 800
        },
        {
            "name": "Testing Key",
            "user_id": user_id,
            "description": "API key for testing purposes",
            "permissions": ["*"],
            "rate_limit": 100,
            "is_active": False,  # Revoked
            "created_at": datetime.utcnow() - timedelta(days=60),
            "expires_at": datetime.utcnow() - timedelta(days=30),  # Expired
            "usage_count": 300
        }
    ]
    
    # Insert sample API keys
    api_keys_collection = db["api_keys"]
    inserted_count = 0
    
    for api_key_data in sample_api_keys:
        # Note: These won't have real key_hash values, so they won't be usable
        # For real API keys, use the create_api_key endpoint
        api_key_data["user_id"] = ObjectId(api_key_data["user_id"])
        api_key_data["created_by"] = ObjectId(user_id)
        api_key_data["updated_by"] = ObjectId(user_id)
        api_key_data["updated_at"] = datetime.utcnow()
        api_key_data["key_prefix"] = "sample" + str(inserted_count)
        api_key_data["key_hash"] = "sample_hash_" + str(inserted_count)
        
        result = api_keys_collection.insert_one(api_key_data)
        inserted_count += 1
    
    print(f"Inserted {inserted_count} sample API key records")
    
    # Insert sample API audit logs
    api_audit_collection = db["api_audit_logs"]
    audit_events = []
    
    for i in range(50):
        event = {
            "api_key_id": ObjectId(),
            "user_id": ObjectId(user_id),
            "action": "api_request",
            "endpoint": f"/api/v1/courses/{i % 10}",
            "method": "GET",
            "ip_address": f"192.168.1.{i % 255}",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "response_status": 200,
            "response_time_ms": 100 + (i % 200),
            "timestamp": datetime.utcnow() - timedelta(hours=i % 72),
            "metadata": {}
        }
        audit_events.append(event)
    
    if audit_events:
        result = api_audit_collection.insert_many(audit_events)
        print(f"Inserted {len(result.inserted_ids)} sample API audit events")

if __name__ == "__main__":
    seed_sample_api_keys()