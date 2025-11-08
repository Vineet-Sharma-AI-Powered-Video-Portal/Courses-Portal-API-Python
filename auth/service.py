import os
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging
from bson import ObjectId

from auth.models import UserModel, TokenData

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, user_collection):
        self.user_collection = user_collection
        self.secret_key = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30

    def create_or_update_user(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update user from social auth profile"""
        try:
            provider = profile_data.get("provider")
            provider_id = profile_data.get("id")
            
            if not provider or not provider_id:
                raise ValueError("Provider and provider_id are required")
            
            # Check if user already exists
            existing_user = self.user_collection.find_one({
                "provider": provider,
                "provider_id": provider_id
            })
            
            update_data = {
                "name": profile_data.get("name", ""),
                "first_name": profile_data.get("first_name", ""),
                "last_name": profile_data.get("last_name", ""),
                "picture": profile_data.get("picture", ""),
                "locale": profile_data.get("locale", ""),
                "last_login": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            if existing_user:
                # Update existing user
                self.user_collection.update_one(
                    {"_id": existing_user["_id"]},
                    {"$set": update_data}
                )
                
                updated_user = self.user_collection.find_one({"_id": existing_user["_id"]})
                logger.info(f"Updated user: {updated_user.get('email', 'Unknown')}")
                return UserModel.serialize_user(updated_user)
            else:
                # Create new user
                user_doc = UserModel.create_user(profile_data)
                result = self.user_collection.insert_one(user_doc)
                created_user = self.user_collection.find_one({"_id": result.inserted_id})
                logger.info(f"Created new user: {created_user.get('email', 'Unknown')}")
                return UserModel.serialize_user(created_user)
                
        except Exception as e:
            logger.error(f"Error in create_or_update_user: {e}")
            raise

    def create_access_token(self, user_data: Dict[str, Any]) -> str:
        """Create JWT access token"""
        try:
            expires_delta = timedelta(minutes=self.access_token_expire_minutes)
            expire = datetime.utcnow() + expires_delta
            
            # Use string user ID for JWT subject
            user_id = str(user_data["_id"]) if "_id" in user_data else user_data.get("id")
            
            if not user_id:
                raise ValueError("User ID is required for token creation")
            
            to_encode = {
                "sub": user_id,
                "email": user_data.get("email", ""),
                "is_admin": user_data.get("is_admin", False),
                "exp": expire
            }
            
            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
            return encoded_jwt
            
        except Exception as e:
            logger.error(f"Error creating access token: {e}")
            raise

    def verify_token(self, token: str) -> Optional[TokenData]:
        """Verify JWT token and return token data"""
        try:
            if not token:
                return None
                
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            user_id: str = payload.get("sub")
            email: str = payload.get("email")
            is_admin: bool = payload.get("is_admin", False)
            
            if user_id is None:
                return None
                
            return TokenData(user_id=user_id, email=email, is_admin=is_admin)
            
        except jwt.ExpiredSignatureError:
            logger.error("Token has expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.error(f"Invalid token: {e}")
            return None
        except Exception as e:
            logger.error(f"Token verification error: {e}")
            return None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        try:
            if not user_id or not ObjectId.is_valid(user_id):
                return None
                
            user = self.user_collection.find_one({"_id": ObjectId(user_id)})
            return UserModel.serialize_user(user)
        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
            return None