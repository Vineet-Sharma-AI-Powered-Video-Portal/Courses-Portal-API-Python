# 单元测试设计方案

## 测试目录结构

```
tests/
├── __init__.py
├── conftest.py
├── unit/
│   ├── __init__.py
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── test_audit.py
│   │   ├── test_config.py
│   │   ├── test_dependencies.py
│   │   ├── test_models.py
│   │   ├── test_roles.py
│   │   └── test_service.py
│   ├── db/
│   │   ├── __init__.py
│   │   └── test_conn.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── test_continue_watching.py
│   │   ├── test_course.py
│   │   ├── test_course_content.py
│   │   ├── test_course_section_assets.py
│   │   └── test_section_bookmark.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── test_admin.py
│   │   ├── test_auth.py
│   │   ├── test_continue_watching.py
│   │   ├── test_course_contents.py
│   │   ├── test_course_section_assets.py
│   │   ├── test_courses.py
│   │   ├── test_health.py
│   │   └── test_section_bookmarks.py
│   └── services/
│       ├── __init__.py
│       ├── test_continue_watching_service.py
│       ├── test_course_content_service.py
│       ├── test_course_section_assets_service.py
│       ├── test_course_service.py
│       ├── test_health_service.py
│       └── test_section_bookmark_service.py
└── integration/
    ├── __init__.py
    └── test_auth_flow.py
```

## 1. 测试环境配置 (conftest.py)

```python
# tests/conftest.py
import os
import sys
import asyncio
from typing import Dict, Any, Generator
from unittest.mock import AsyncMock, Mock, patch, MagicMock

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime, timedelta

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import app
from db.conn import get_database

# Test configuration
os.environ["AUTH_ENABLED"] = "false"
os.environ["JWT_SECRET_KEY"] = "test-secret-key"
os.environ["MONGO_DB"] = "test_courseScanner"
os.environ["MONGO_URI"] = "mongodb://localhost:27017/test"

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
def test_client():
    """Create a test client for FastAPI application."""
    with TestClient(app) as client:
        yield client

@pytest.fixture
def mock_mongo_client():
    """Mock MongoDB client for testing."""
    with patch('db.conn.MongoClient') as mock_client:
        mock_db = Mock()
        mock_client.return_value.__getitem__.return_value = mock_db
        yield mock_db

@pytest.fixture
def mock_user_collection():
    """Mock user collection for authentication tests."""
    mock_collection = Mock()
    mock_collection.find_one = Mock()
    mock_collection.insert_one = Mock()
    mock_collection.update_one = Mock()
    mock_collection.find = Mock()
    mock_collection.count_documents = Mock()
    return mock_collection

@pytest.fixture
def sample_user():
    """Sample user data for testing."""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439011"),
        "email": "test@example.com",
        "name": "Test User",
        "username": "testuser",
        "provider": "local",
        "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "secret"
        "is_active": True,
        "is_admin": False,
        "roles": ["learner"],
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "last_login": datetime.utcnow()
    }

@pytest.fixture
def sample_admin_user():
    """Sample admin user data for testing."""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439012"),
        "email": "admin@example.com",
        "name": "Admin User",
        "username": "adminuser",
        "provider": "local",
        "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
        "is_active": True,
        "is_admin": True,
        "roles": ["admin"],
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "last_login": datetime.utcnow()
    }

@pytest.fixture
def sample_course():
    """Sample course data for testing."""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439021"),
        "key": "python-basics",
        "title": "Python Basics",
        "folderName": "python_basics",
        "sizeBytes": 1024000,
        "courseDescription": "Learn Python fundamentals",
        "courseDescriptionQandA": "Q&A for Python course",
        "courseImg": "python.jpg",
        "courseThumb": "python_thumb.jpg",
        "sectionCount": 10,
        "totalVideos": 25,
        "isYouTube": False,
        "youTubePlayListURL": "",
        "courseAssets": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

@pytest.fixture
def sample_course_content():
    """Sample course content data for testing."""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439031"),
        "courseTitle": "Python Basics",
        "title": "Introduction to Python",
        "section": "Getting Started",
        "videoFilename": "intro.mp4",
        "fileSizeBytes": 10485760,
        "lessonDescription": "Learn the basics of Python",
        "lessonCount": 5,
        "lessonImg": "intro.jpg",
        "topicThumb": "python_thumb.jpg",
        "lessonTranscript": "Python is a high-level programming language...",
        "sectionDocs": 3,
        "sectionPDF": 2,
        "sectionAssets": 5,
        "isYouTube": False,
        "youTubePlayListURL": "",
        "youTubeURL": "",
        "courseId": ObjectId("507f1f77bcf86cd799439021"),
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

@pytest.fixture
def sample_continue_watching():
    """Sample continue watching data for testing."""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439041"),
        "userId": ObjectId("507f1f77bcf86cd799439011"),
        "courseId": ObjectId("507f1f77bcf86cd799439021"),
        "sectionId": ObjectId("507f1f77bcf86cd799439051"),
        "contentId": ObjectId("507f1f77bcf86cd799439031"),
        "courseTitle": "Python Basics",
        "sectionTitle": "Getting Started",
        "videoTitle": "Introduction to Python",
        "videoFile": "intro.mp4",
        "description": "Learn Python basics",
        "thumbnail": "intro.jpg",
        "currentTime": 120,
        "duration": 600,
        "progressPercentage": 20,
        "lastWatchedAt": datetime.utcnow(),
        "completed": False,
        "isActive": True,
        "deviceInfo": {
            "platform": "Windows",
            "browser": "Chrome",
            "deviceType": "Desktop",
            "userAgent": "Mozilla/5.0",
            "ipAddress": "192.168.1.1"
        },
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "createdBy": ObjectId("507f1f77bcf86cd799439011"),
        "updatedBy": ObjectId("507f1f77bcf86cd799439011")
    }

@pytest.fixture
def sample_bookmark():
    """Sample bookmark data for testing."""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439061"),
        "userId": ObjectId("507f1f77bcf86cd799439011"),
        "courseId": ObjectId("507f1f77bcf86cd799439021"),
        "sectionId": ObjectId("507f1f77bcf86cd799439051"),
        "contentId": ObjectId("507f1f77bcf86cd799439031"),
        "title": "Important Concept",
        "notes": "Remember this for later",
        "tags": ["python", "basics"],
        "position": 150,
        "isActive": True,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "createdBy": ObjectId("507f1f77bcf86cd799439011"),
        "updatedBy": ObjectId("507f1f77bcf86cd799439011")
    }

@pytest.fixture
def valid_jwt_token(sample_user):
    """Generate a valid JWT token for testing."""
    from auth.service import AuthService
    
    auth_service = AuthService(Mock())
    return auth_service.create_access_token(sample_user)

@pytest.fixture
def auth_headers(valid_jwt_token):
    """Return authorization headers with JWT token."""
    return {"Authorization": f"Bearer {valid_jwt_token}"}

@pytest.fixture
def admin_headers(sample_admin_user):
    """Return authorization headers for admin user."""
    from auth.service import AuthService
    
    auth_service = AuthService(Mock())
    token = auth_service.create_access_token(sample_admin_user)
    return {"Authorization": f"Bearer {token}"}
```

## 2. 认证模块测试

### 2.1 auth/models.py 测试

```python
# tests/unit/auth/test_models.py
import pytest
from datetime import datetime
from bson import ObjectId
from auth.models import UserModel, TokenData

class TestUserModel:
    """Test cases for UserModel class."""
    
    def test_create_user_from_social_profile(self):
        """Test creating user from social auth profile."""
        profile_data = {
            "provider": "google",
            "id": "123456789",
            "email": "test@example.com",
            "name": "Test User",
            "first_name": "Test",
            "last_name": "User",
            "picture": "https://example.com/photo.jpg",
            "locale": "en-US",
            "roles": ["learner"]
        }
        
        user = UserModel.create_user(profile_data)
        
        assert user["provider"] == "google"
        assert user["provider_id"] == "123456789"
        assert user["email"] == "test@example.com"
        assert user["name"] == "Test User"
        assert user["first_name"] == "Test"
        assert user["last_name"] == "User"
        assert user["picture"] == "https://example.com/photo.jpg"
        assert user["locale"] == "en-US"
        assert user["is_active"] is True
        assert "roles" in user
        assert "last_login" in user
        assert "created_at" in user
        assert "updated_at" in user
        
    def test_create_local_user(self):
        """Test creating local user."""
        email = "local@example.com"
        username = "localuser"
        password_hash = "hashed_password"
        name = "Local User"
        
        user = UserModel.create_local_user(email, username, password_hash, name)
        
        assert user["provider"] == "local"
        assert user["email"] == email
        assert user["username"] == username
        assert user["name"] == name
        assert user["password_hash"] == password_hash
        assert user["is_active"] is True
        assert user["email_verified"] is False
        assert "roles" in user
        assert "created_at" in user
        assert "updated_at" in user
        
    def test_serialize_user(self, sample_user):
        """Test user serialization."""
        serialized = UserModel.serialize_user(sample_user)
        
        # Check ObjectId conversion
        assert serialized["_id"] == str(sample_user["_id"])
        
        # Check datetime conversion
        assert isinstance(serialized["last_login"], str)
        assert isinstance(serialized["created_at"], str)
        assert isinstance(serialized["updated_at"], str)
        
        # Check sensitive fields removed
        assert "provider_id" not in serialized
        assert "password_hash" not in serialized
        
        # Check required fields present
        assert "email" in serialized
        assert "name" in serialized
        assert "roles" in serialized
        assert "is_admin" in serialized
        
    def test_serialize_user_none(self):
        """Test serializing None user."""
        assert UserModel.serialize_user(None) is None

class TestTokenData:
    """Test cases for TokenData class."""
    
    def test_token_data_creation(self):
        """Test TokenData initialization."""
        token_data = TokenData(
            user_id="507f1f77bcf86cd799439011",
            email="test@example.com",
            is_admin=True,
            roles=["admin", "instructor"]
        )
        
        assert token_data.user_id == "507f1f77bcf86cd799439011"
        assert token_data.email == "test@example.com"
        assert token_data.is_admin is True
        assert token_data.roles == ["admin", "instructor"]
        
    def test_token_data_default_roles(self):
        """Test TokenData with default roles."""
        token_data = TokenData(
            user_id="507f1f77bcf86cd799439011",
            email="test@example.com"
        )
        
        assert token_data.roles == []
        assert token_data.is_admin is False
```

### 2.2 auth/roles.py 测试

```python
# tests/unit/auth/test_roles.py
import pytest
from auth.roles import (
    normalize_roles,
    ensure_user_roles,
    normalize_role_name,
    user_has_role,
    user_has_any_role,
    user_has_all_roles,
    has_required_roles
)

class TestRoles:
    """Test cases for role management functions."""
    
    def test_normalize_roles(self):
        """Test role normalization."""
        # Test with None input
        assert normalize_roles(None) == ["learner"]
        
        # Test with empty list
        assert normalize_roles([]) == ["learner"]
        
        # Test with single role string
        assert normalize_roles("admin") == ["admin"]
        
        # Test with list of roles
        roles = ["admin", "instructor", "learner"]
        normalized = normalize_roles(roles)
        assert "admin" in normalized
        assert "instructor" in normalized
        assert "learner" in normalized
        
        # Test ordering
        assert normalized == ["learner", "moderator", "instructor", "admin"][-len(roles):]
        
        # Test duplicate removal
        assert normalize_roles(["admin", "admin", "learner"]) == ["learner", "admin"]
        
        # Test whitespace trimming
        assert normalize_roles(["  admin  ", " learner "]) == ["learner", "admin"]
        
        # Test case insensitivity
        assert normalize_roles(["Admin", "LEARNER"]) == ["learner", "admin"]
        
    def test_normalize_roles_without_default(self):
        """Test role normalization without ensuring default."""
        assert normalize_roles(None, ensure_default=False) == []
        assert normalize_roles([], ensure_default=False) == []
        assert normalize_roles("admin", ensure_default=False) == ["admin"]
        
    def test_ensure_user_roles(self):
        """Test ensuring user has normalized roles."""
        user = {"email": "test@example.com", "name": "Test User"}
        user_with_roles = ensure_user_roles(user)
        
        assert "roles" in user_with_roles
        assert user_with_roles["roles"] == ["learner"]
        assert user_with_roles["is_admin"] is False
        
        # Test with existing roles
        user_with_existing = {"email": "test@example.com", "roles": ["admin", "instructor"]}
        user_normalized = ensure_user_roles(user_with_existing)
        
        assert user_normalized["roles"] == ["instructor", "admin"]
        assert user_normalized["is_admin"] is True
        
    def test_normalize_role_name(self):
        """Test single role name normalization."""
        assert normalize_role_name("  Admin  ") == "admin"
        assert normalize_role_name("LEARNER") == "learner"
        assert normalize_role_name(None) is None
        assert normalize_role_name("") is None
        assert normalize_role_name("  ") is None
        
    def test_user_has_role(self):
        """Test checking if user has specific role."""
        user = {"roles": ["learner", "instructor"]}
        
        assert user_has_role(user, "learner") is True
        assert user_has_role(user, "instructor") is True
        assert user_has_role(user, "admin") is False
        assert user_has_role(user, None) is False
        
        # Test with missing roles field
        assert user_has_role({}, "learner") is False
        
    def test_user_has_any_role(self):
        """Test checking if user has any of required roles."""
        user = {"roles": ["learner", "instructor"]}
        
        assert user_has_any_role(user, ["learner"]) is True
        assert user_has_any_role(user, ["instructor", "admin"]) is True
        assert user_has_any_role(user, ["admin", "moderator"]) is False
        assert user_has_any_role(user, []) is True  # Empty list should return True
        assert user_has_any_role(user, None) is True
        
        # Test admin override
        admin_user = {"roles": ["admin"]}
        assert user_has_any_role(admin_user, ["instructor"]) is True
        
    def test_user_has_all_roles(self):
        """Test checking if user has all required roles."""
        user = {"roles": ["learner", "instructor"]}
        
        assert user_has_all_roles(user, ["learner"]) is True
        assert user_has_all_roles(user, ["learner", "instructor"]) is True
        assert user_has_all_roles(user, ["learner", "admin"]) is False
        assert user_has_all_roles(user, []) is True
        assert user_has_all_roles(user, None) is True
        
        # Test admin override
        admin_user = {"roles": ["admin"]}
        assert user_has_all_roles(admin_user, ["instructor", "moderator"]) is True
        
    def test_has_required_roles(self):
        """Test comprehensive role requirement checking."""
        user = {"roles": ["instructor"]}
        admin_user = {"roles": ["admin"]}
        
        # Test require_all=False (any role)
        assert has_required_roles(user, ["instructor", "moderator"], require_all=False) is True
        assert has_required_roles(user, ["moderator", "admin"], require_all=False) is False
        
        # Test require_all=True (all roles)
        user_all = {"roles": ["instructor", "moderator"]}
        assert has_required_roles(user_all, ["instructor", "moderator"], require_all=True) is True
        assert has_required_roles(user_all, ["instructor", "admin"], require_all=True) is False
        
        # Test admin override
        assert has_required_roles(admin_user, ["instructor"], require_all=False) is True
        assert has_required_roles(admin_user, ["instructor", "moderator"], require_all=True) is True
        
        # Test disabling admin override
        assert has_required_roles(admin_user, ["instructor"], allow_admin_override=False) is False
        
        # Test empty requirements
        assert has_required_roles(user, []) is True
        assert has_required_roles(user, None) is True
```

### 2.3 auth/service.py 测试

```python
# tests/unit/auth/test_service.py
import pytest
import jwt
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from auth.service import AuthService
from auth.models import TokenData

class TestAuthService:
    """Test cases for AuthService class."""
    
    @pytest.fixture
    def auth_service(self, mock_user_collection):
        """Create AuthService instance for testing."""
        service = AuthService(mock_user_collection)
        service.secret_key = "test-secret-key"
        service.algorithm = "HS256"
        service.access_token_expire_minutes = 30
        service.refresh_token_expire_days = 7
        return service
    
    def test_verify_password(self, auth_service):
        """Test password verification."""
        plain_password = "mysecretpassword"
        hashed_password = auth_service.get_password_hash(plain_password)
        
        assert auth_service.verify_password(plain_password, hashed_password) is True
        assert auth_service.verify_password("wrongpassword", hashed_password) is False
        
    def test_get_password_hash(self, auth_service):
        """Test password hashing."""
        password = "testpassword123"
        hash1 = auth_service.get_password_hash(password)
        hash2 = auth_service.get_password_hash(password)
        
        # Should generate different hashes (different salts)
        assert hash1 != hash2
        assert len(hash1) > 0
        assert hash1.startswith("$2b$")  # bcrypt format
        
    def test_authenticate_local_user_success(self, auth_service, sample_user):
        """Test successful local user authentication."""
        mock_request = Mock()
        
        # Mock user collection
        auth_service.user_collection.find_one.return_value = sample_user
        auth_service.user_collection.update_one.return_value.modified_count = 1
        
        # Mock audit logging
        with patch.object(auth_service, 'log_auth_event') as mock_log:
            result = auth_service.authenticate_local_user(
                "testuser", "secret", mock_request
            )
            
            assert result is not None
            assert result["email"] == sample_user["email"]
            assert "password_hash" not in result
            
            # Verify last_login was updated
            auth_service.user_collection.update_one.assert_called_once()
            
            # Verify audit logging
            mock_log.assert_called_once()
            
    def test_authenticate_local_user_wrong_password(self, auth_service, sample_user):
        """Test local authentication with wrong password."""
        auth_service.user_collection.find_one.return_value = sample_user
        
        with patch.object(auth_service, 'log_auth_event') as mock_log:
            result = auth_service.authenticate_local_user(
                "testuser", "wrongpassword", Mock()
            )
            
            assert result is None
            mock_log.assert_called_once_with(
                event_type="login_failed",
                user_data=sample_user,
                success=False,
                details={"reason": "invalid_password", "provider": "local"},
                request=Mock()
            )
            
    def test_authenticate_local_user_not_found(self, auth_service):
        """Test local authentication with non-existent user."""
        auth_service.user_collection.find_one.return_value = None
        
        result = auth_service.authenticate_local_user("nonexistent", "password", Mock())
        assert result is None
        
    def test_create_access_token(self, auth_service, sample_user):
        """Test JWT access token creation."""
        token = auth_service.create_access_token(sample_user)
        
        assert isinstance(token, str)
        assert len(token) > 0
        
        # Verify token can be decoded
        decoded = jwt.decode(token, auth_service.secret_key, algorithms=[auth_service.algorithm])
        assert decoded["sub"] == str(sample_user["_id"])
        assert decoded["email"] == sample_user["email"]
        assert decoded["token_type"] == "access"
        assert "iat" in decoded
        assert "exp" in decoded
        
    def test_create_refresh_token(self, auth_service, sample_user):
        """Test JWT refresh token creation."""
        token = auth_service.create_refresh_token(sample_user)
        
        assert isinstance(token, str)
        assert len(token) > 0
        
        decoded = jwt.decode(token, auth_service.secret_key, algorithms=[auth_service.algorithm])
        assert decoded["sub"] == str(sample_user["_id"])
        assert decoded["token_type"] == "refresh"
        
    def test_verify_token_valid(self, auth_service, sample_user):
        """Test valid token verification."""
        token = auth_service.create_access_token(sample_user)
        token_data = auth_service.verify_token(token)
        
        assert token_data is not None
        assert isinstance(token_data, TokenData)
        assert token_data.user_id == str(sample_user["_id"])
        assert token_data.email == sample_user["email"]
        
    def test_verify_token_expired(self, auth_service, sample_user):
        """Test expired token verification."""
        # Create token with immediate expiry
        auth_service.access_token_expire_minutes = -1
        token = auth_service.create_access_token(sample_user)
        
        token_data = auth_service.verify_token(token)
        assert token_data is None
        
    def test_verify_token_invalid(self, auth_service):
        """Test invalid token verification."""
        token_data = auth_service.verify_token("invalid.token.here")
        assert token_data is None
        
    def test_refresh_tokens_success(self, auth_service, sample_user):
        """Test successful token refresh."""
        refresh_token = auth_service.create_refresh_token(sample_user)
        
        # Mock user retrieval
        auth_service.get_user_by_id = Mock(return_value=sample_user)
        
        result = auth_service.refresh_tokens(refresh_token)
        
        assert result is not None
        assert "access_token" in result
        assert "refresh_token" in result
        assert "token_type" in result
        assert result["token_type"] == "bearer"
        
    def test_refresh_tokens_invalid(self, auth_service):
        """Test token refresh with invalid refresh token."""
        result = auth_service.refresh_tokens("invalid.refresh.token")
        assert result is None
        
    def test_get_user_by_id_valid(self, auth_service, sample_user):
        """Test getting user by valid ID."""
        auth_service.user_collection.find_one.return_value = sample_user
        
        result = auth_service.get_user_by_id(str(sample_user["_id"]))
        
        assert result is not None
        assert result["_id"] == str(sample_user["_id"])
        
    def test_get_user_by_id_invalid(self, auth_service):
        """Test getting user by invalid ID."""
        result = auth_service.get_user_by_id("invalid-id")
        assert result is None
        
    def test_create_local_user_success(self, auth_service):
        """Test successful local user creation."""
        mock_request = Mock()
        
        # Mock no existing user
        auth_service.user_collection.find_one.return_value = None
        auth_service.user_collection.insert_one.return_value.inserted_id = ObjectId()
        auth_service.user_collection.find_one.return_value = {
            "_id": ObjectId(),
            "email": "new@example.com",
            "username": "newuser",
            "name": "New User",
            "provider": "local",
            "is_active": True,
            "roles": ["learner"]
        }
        
        with patch.object(auth_service, 'log_auth_event'):
            result = auth_service.create_local_user(
                "new@example.com",
                "newuser",
                "password123",
                "New User",
                mock_request
            )
            
            assert result is not None
            assert result["email"] == "new@example.com"
            assert result["username"] == "newuser"
            
    def test_create_local_user_duplicate(self, auth_service, sample_user):
        """Test local user creation with duplicate email."""
        auth_service.user_collection.find_one.return_value = sample_user
        
        with patch.object(auth_service, 'log_auth_event'):
            result = auth_service.create_local_user(
                sample_user["email"],
                "newuser",
                "password123",
                "New User",
                Mock()
            )
            
            assert result is None
            
    def test_change_password_success(self, auth_service, sample_user):
        """Test successful password change."""
        auth_service.user_collection.find_one.return_value = sample_user
        auth_service.user_collection.update_one.return_value.modified_count = 1
        
        result = auth_service.change_password(
            str(sample_user["_id"]),
            "secret",  # Current password
            "newpassword123",
            Mock()
        )
        
        assert result is True
        
    def test_change_password_wrong_current(self, auth_service, sample_user):
        """Test password change with wrong current password."""
        auth_service.user_collection.find_one.return_value = sample_user
        
        result = auth_service.change_password(
            str(sample_user["_id"]),
            "wrongpassword",
            "newpassword123",
            Mock()
        )
        
        assert result is False
        
    def test_change_password_user_not_found(self, auth_service):
        """Test password change for non-existent user."""
        auth_service.user_collection.find_one.return_value = None
        
        result = auth_service.change_password(
            "507f1f77bcf86cd799439011",
            "current",
            "new",
            Mock()
        )
        
        assert result is False
```

### 2.4 auth/dependencies.py 测试

```python
# tests/unit/auth/test_dependencies.py
import pytest
import os
from unittest.mock import Mock, AsyncMock, patch
from fastapi import HTTPException, status
from auth.dependencies import (
    get_current_user,
    get_current_active_user,
    get_current_admin_user,
    require_roles,
    has_required_roles
)

class TestAuthDependencies:
    """Test cases for authentication dependencies."""
    
    @pytest.fixture(autouse=True)
    def setup_env(self):
        """Setup environment for each test."""
        os.environ["AUTH_ENABLED"] = "true"
        yield
        os.environ["AUTH_ENABLED"] = "true"
    
    @pytest.mark.asyncio
    async def test_get_current_user_with_token(self, sample_user):
        """Test getting current user with valid token."""
        mock_credentials = Mock()
        mock_credentials.credentials = "valid.token"
        
        mock_auth_service = Mock()
        mock_auth_service.verify_token = Mock(return_value=Mock(
            user_id=str(sample_user["_id"]),
            email=sample_user["email"]
        ))
        mock_auth_service.get_user_by_id = Mock(return_value=sample_user)
        
        result = await get_current_user(mock_credentials, mock_auth_service)
        
        assert result is not None
        assert result["_id"] == str(sample_user["_id"])
        assert "roles" in result
        
    @pytest.mark.asyncio
    async def test_get_current_user_no_credentials(self):
        """Test getting current user without credentials."""
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(None, Mock())
            
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        
    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self):
        """Test getting current user with invalid token."""
        mock_credentials = Mock()
        mock_credentials.credentials = "invalid.token"
        
        mock_auth_service = Mock()
        mock_auth_service.verify_token = Mock(return_value=None)
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(mock_credentials, mock_auth_service)
            
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        
    @pytest.mark.asyncio
    async def test_get_current_user_not_found(self):
        """Test getting current user when user not found."""
        mock_credentials = Mock()
        mock_credentials.credentials = "valid.token"
        
        mock_auth_service = Mock()
        mock_auth_service.verify_token = Mock(return_value=Mock(
            user_id="507f1f77bcf86cd799439011",
            email="test@example.com"
        ))
        mock_auth_service.get_user_by_id = Mock(return_value=None)
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(mock_credentials, mock_auth_service)
            
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        
    @pytest.mark.asyncio
    async def test_get_current_active_user_active(self, sample_user):
        """Test getting active user."""
        mock_dependency = AsyncMock(return_value=sample_user)
        
        result = await get_current_active_user(mock_dependency())
        
        assert result == sample_user
        
    @pytest.mark.asyncio
    async def test_get_current_active_user_inactive(self):
        """Test getting inactive user."""
        inactive_user = {"is_active": False}
        mock_dependency = AsyncMock(return_value=inactive_user)
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_active_user(mock_dependency())
            
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        
    @pytest.mark.asyncio
    async def test_get_current_admin_user_admin(self, sample_admin_user):
        """Test getting admin user."""
        mock_dependency = AsyncMock(return_value=sample_admin_user)
        
        result = await get_current_admin_user(mock_dependency())
        
        assert result == sample_admin_user
        
    @pytest.mark.asyncio
    async def test_get_current_admin_user_non_admin(self, sample_user):
        """Test getting non-admin user as admin."""
        mock_dependency = AsyncMock(return_value=sample_user)
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_admin_user(mock_dependency())
            
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        
    def test_require_roles_decorator(self):
        """Test role requirement dependency."""
        dependency = require_roles(["instructor", "moderator"], require_all=False)
        
        assert callable(dependency)
        
    @pytest.mark.asyncio
    async def test_require_roles_success(self, sample_user):
        """Test successful role requirement check."""
        sample_user["roles"] = ["instructor", "learner"]
        
        mock_dependency = AsyncMock(return_value=sample_user)
        role_dependency = require_roles(["instructor"], require_all=False)
        
        result = await role_dependency(mock_dependency())
        
        assert result == sample_user
        
    @pytest.mark.asyncio
    async def test_require_roles_failure(self, sample_user):
        """Test failed role requirement check."""
        sample_user["roles"] = ["learner"]
        
        mock_dependency = AsyncMock(return_value=sample_user)
        role_dependency = require_roles(["instructor"], require_all=False)
        
        with pytest.raises(HTTPException) as exc_info:
            await role_dependency(mock_dependency())
            
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        
    @pytest.mark.asyncio
    async def test_require_roles_admin_override(self, sample_admin_user):
        """Test admin override in role requirements."""
        mock_dependency = AsyncMock(return_value=sample_admin_user)
        role_dependency = require_roles(["instructor"], require_all=True)
        
        result = await role_dependency(mock_dependency())
        
        assert result == sample_admin_user
        
    def test_require_roles_empty_list(self):
        """Test role requirement with empty role list."""
        with pytest.raises(ValueError):
            require_roles([])
```

### 2.5 auth/audit.py 测试

```python
# tests/unit/auth/test_audit.py
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from bson import ObjectId
from auth.audit import AuditService, AuditEventTypes

class TestAuditService:
    """Test cases for AuditService class."""
    
    @pytest.fixture
    def audit_service(self, mock_mongo_client):
        """Create AuditService instance for testing."""
        service = AuditService()
        service.db = mock_mongo_client
        service.audit_collection = Mock()
        return service
    
    def test_log_event_success(self, audit_service):
        """Test successful audit event logging."""
        mock_insert = Mock()
        mock_insert.inserted_id = ObjectId()
        audit_service.audit_collection.insert_one.return_value = mock_insert
        
        event_id = audit_service.log_event(
            event_type=AuditEventTypes.LOGIN_SUCCESS,
            user_id=str(ObjectId()),
            email="test@example.com",
            ip_address="192.168.1.1",
            user_agent="Test Agent",
            details={"action": "login"},
            success=True,
            resource="/api/auth/login"
        )
        
        assert event_id == str(mock_insert.inserted_id)
        audit_service.audit_collection.insert_one.assert_called_once()
        
        # Check inserted document structure
        inserted_doc = audit_service.audit_collection.insert_one.call_args[0][0]
        assert inserted_doc["event_type"] == AuditEventTypes.LOGIN_SUCCESS
        assert inserted_doc["email"] == "test@example.com"
        assert inserted_doc["ip_address"] == "192.168.1.1"
        assert inserted_doc["success"] is True
        
    def test_log_event_invalid_user_id(self, audit_service):
        """Test audit logging with invalid user ID."""
        mock_insert = Mock()
        mock_insert.inserted_id = ObjectId()
        audit_service.audit_collection.insert_one.return_value = mock_insert
        
        event_id = audit_service.log_event(
            event_type=AuditEventTypes.LOGIN_SUCCESS,
            user_id="invalid-id",
            email="test@example.com"
        )
        
        assert event_id == str(mock_insert.inserted_id)
        
        inserted_doc = audit_service.audit_collection.insert_one.call_args[0][0]
        assert inserted_doc["user_id"] is None
        
    def test_log_event_exception(self, audit_service):
        """Test audit logging with exception."""
        audit_service.audit_collection.insert_one.side_effect = Exception("DB Error")
        
        event_id = audit_service.log_event(
            event_type=AuditEventTypes.LOGIN_SUCCESS,
            email="test@example.com"
        )
        
        assert event_id is None
        
    def test_get_user_events(self, audit_service):
        """Test retrieving user audit events."""
        mock_events = [
            {
                "_id": ObjectId(),
                "user_id": ObjectId("507f1f77bcf86cd799439011"),
                "event_type": AuditEventTypes.LOGIN_SUCCESS,
                "timestamp": datetime.utcnow(),
                "email": "test@example.com"
            }
        ]
        
        mock_cursor = Mock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.skip.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__iter__ = Mock(return_value=iter(mock_events))
        
        audit_service.audit_collection.find.return_value = mock_cursor
        
        events = audit_service.get_user_events(
            user_id="507f1f77bcf86cd799439011",
            event_types=[AuditEventTypes.LOGIN_SUCCESS],
            limit=10,
            skip=0
        )
        
        assert len(events) == 1
        event = events[0]
        assert event["_id"] == str(mock_events[0]["_id"])
        assert event["user_id"] == str(mock_events[0]["user_id"])
        assert event["event_type"] == AuditEventTypes.LOGIN_SUCCESS
        
    def test_get_recent_events(self, audit_service):
        """Test retrieving recent audit events."""
        mock_events = [
            {
                "_id": ObjectId(),
                "event_type": AuditEventTypes.LOGIN_SUCCESS,
                "timestamp": datetime.utcnow(),
                "email": "test@example.com"
            }
        ]
        
        mock_cursor = Mock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__iter__ = Mock(return_value=iter(mock_events))
        
        audit_service.audit_collection.find.return_value = mock_cursor
        
        events = audit_service.get_recent_events(
            hours=24,
            event_types=[AuditEventTypes.LOGIN_SUCCESS],
            limit=100
        )
        
        assert len(events) == 1
        
    def test_get_failed_login_attempts(self, audit_service):
        """Test counting failed login attempts."""
        audit_service.audit_collection.count_documents.return_value = 3
        
        count = audit_service.get_failed_login_attempts(
            email="test@example.com",
            hours=1
        )
        
        assert count == 3
        
        # Verify query structure
        query = audit_service.audit_collection.count_documents.call_args[0][0]
        assert query["email"] == "test@example.com"
        assert query["event_type"] == AuditEventTypes.LOGIN_FAILED
        assert "timestamp" in query
        
    def test_get_failed_login_attempts_exception(self, audit_service):
        """Test failed login count with exception."""
        audit_service.audit_collection.count_documents.side_effect = Exception("DB Error")
        
        count = audit_service.get_failed_login_attempts(
            email="test@example.com",
            hours=1
        )
        
        assert count == 0
```

## 3. 数据模型测试

### 3.1 models/course.py 测试

```python
# tests/unit/models/test_course.py
import pytest
from datetime import datetime
from bson import ObjectId
from models.course import CourseModel

class TestCourseModel:
    """Test cases for CourseModel class."""
    
    def test_create_course(self):
        """Test creating course document."""
        course_data = {
            "key": "python-basics",
            "title": "Python Basics",
            "folderName": "python_basics",
            "sizeBytes": 1024000,
            "courseDescription": "Learn Python fundamentals",
            "courseDescriptionQandA": "Q&A for Python course",
            "courseImg": "python.jpg",
            "courseThumb": "python_thumb.jpg",
            "sectionCount": 10,
            "totalVideos": 25,
            "isYouTube": False,
            "youTubePlayListURL": "",
            "courseAssets": [
                {"filename": "syllabus.pdf", "filetype": "pdf"},
                {"filename": "intro.mp4", "filetype": "video"}
            ]
        }
        
        course_doc = CourseModel.create_course(course_data)
        
        assert course_doc["key"] == "python-basics"
        assert course_doc["title"] == "Python Basics"
        assert course_doc["folderName"] == "python_basics"
        assert course_doc["sizeBytes"] == 1024000
        assert course_doc["sectionCount"] == 10
        assert course_doc["totalVideos"] == 25
        assert course_doc["isYouTube"] is False
        assert len(course_doc["courseAssets"]) == 2
        assert "createdAt" in course_doc
        assert "updatedAt" in course_doc
        assert isinstance(course_doc["createdAt"], datetime)
        assert isinstance(course_doc["updatedAt"], datetime)
        
    def test_update_course(self):
        """Test creating update document for course."""
        update_data = {
            "title": "Updated Python Basics",
            "courseDescription": "Updated description",
            "sectionCount": 12
        }
        
        update_doc = CourseModel.update_course(update_data)
        
        assert update_doc["title"] == "Updated Python Basics"
        assert update_doc["courseDescription"] == "Updated description"
        assert update_doc["sectionCount"] == 12
        assert "updatedAt" in update_doc
        assert isinstance(update_doc["updatedAt"], datetime)
        
    def test_update_course_partial(self):
        """Test partial course update."""
        update_data = {
            "title": "Updated Title"
        }
        
        update_doc = CourseModel.update_course(update_data)
        
        assert update_doc["title"] == "Updated Title"
        assert "updatedAt" in update_doc
        # Should only include provided fields
        assert "courseDescription" not in update_doc
        assert "sectionCount" not in update_doc
        
    def test_serialize_course(self, sample_course):
        """Test course serialization."""
        serialized = CourseModel.serialize_course(sample_course)
        
        # Check ObjectId conversion
        assert serialized["_id"] == str(sample_course["_id"])
        
        # Check datetime conversion
        assert isinstance(serialized["createdAt"], str)
        assert isinstance(serialized["updatedAt"], str)
        
        # Check all fields present
        assert serialized["key"] == sample_course["key"]
        assert serialized["title"] == sample_course["title"]
        assert serialized["folderName"] == sample_course["folderName"]
        
    def test_serialize_course_none(self):
        """Test serializing None course."""
        assert CourseModel.serialize_course(None) is None
        
    def test_serialize_course_list(self, sample_course):
        """Test serializing course list."""
        courses = [sample_course, sample_course]
        serialized_list = CourseModel.serialize_course_list(courses)
        
        assert len(serialized_list) == 2
        for course in serialized_list:
            assert course["_id"] == str(sample_course["_id"])
            assert isinstance(course["createdAt"], str)
            
    def test_serialize_course_list_empty(self):
        """Test serializing empty course list."""
        assert CourseModel.serialize_course_list([]) == []
        
    def test_serialize_course_list_with_none(self):
        """Test serializing course list with None values."""
        courses = [sample_course, None, sample_course]
        serialized_list = CourseModel.serialize_course_list(courses)
        
        assert len(serialized_list) == 2  # Should filter out None
```

### 3.2 models/course_content.py 测试

```python
# tests/unit/models/test_course_content.py
import pytest
from datetime import datetime
from bson import ObjectId
from models.course_content import CourseContentModel

class TestCourseContentModel:
    """Test cases for CourseContentModel class."""
    
    def test_create_content(self):
        """Test creating course content document."""
        content_data = {
            "courseTitle": "Python Basics",
            "title": "Introduction to Python",
            "section": "Getting Started",
            "videoFilename": "intro.mp4",
            "fileSizeBytes": 10485760,
            "lessonDescription": "Learn the basics of Python",
            "lessonCount": 5,
            "lessonImg": "intro.jpg",
            "topicThumb": "python_thumb.jpg",
            "lessonTranscript": "Python is a high-level programming language...",
            "sectionDocs": 3,
            "sectionPDF": 2,
            "sectionAssets": 5,
            "isYouTube": False,
            "youTubePlayListURL": "",
            "youTubeURL": "",
            "courseId": str(ObjectId())
        }
        
        content_doc = CourseContentModel.create_content(content_data)
        
        assert content_doc["courseTitle"] == "Python Basics"
        assert content_doc["title"] == "Introduction to Python"
        assert content_doc["section"] == "Getting Started"
        assert content_doc["videoFilename"] == "intro.mp4"
        assert content_doc["fileSizeBytes"] == 10485760
        assert content_doc["lessonCount"] == 5
        assert content_doc["courseId"] == ObjectId(content_data["courseId"])
        assert "createdAt" in content_doc
        assert "updatedAt" in content_doc
        
    def test_update_content(self):
        """Test creating update document for course content."""
        update_data = {
            "title": "Updated Title",
            "lessonDescription": "Updated description",
            "lessonCount": 10,
            "courseId": str(ObjectId())
        }
        
        update_doc = CourseContentModel.update_content(update_data)
        
        assert update_doc["title"] == "Updated Title"
        assert update_doc["lessonDescription"] == "Updated description"
        assert update_doc["lessonCount"] == 10
        assert update_doc["courseId"] == ObjectId(update_data["courseId"])
        assert "updatedAt" in update_doc
        
    def test_serialize_content(self, sample_course_content):
        """Test course content serialization."""
        serialized = CourseContentModel.serialize_content(sample_course_content)
        
        # Check ObjectId conversion
        assert serialized["_id"] == str(sample_course_content["_id"])
        assert serialized["courseId"] == str(sample_course_content["courseId"])
        
        # Check datetime conversion
        assert isinstance(serialized["createdAt"], str)
        assert isinstance(serialized["updatedAt"], str)
        
        # Check all fields present
        assert serialized["title"] == sample_course_content["title"]
        assert serialized["section"] == sample_course_content["section"]
        assert serialized["videoFilename"] == sample_course_content["videoFilename"]
        
    def test_serialize_content_list(self, sample_course_content):
        """Test serializing course content list."""
        contents = [sample_course_content, sample_course_content]
        serialized_list = CourseContentModel.serialize_content_list(contents)
        
        assert len(serialized_list) == 2
        for content in serialized_list:
            assert content["_id"] == str(sample_course_content["_id"])
            assert isinstance(content["createdAt"], str)
```

## 4. 服务层测试

### 4.1 services/course_service.py 测试

```python
# tests/unit/services/test_course_service.py
import pytest
from unittest.mock import Mock, patch
from bson import ObjectId
from services.course_service import CourseService

class TestCourseService:
    """Test cases for CourseService class."""
    
    @pytest.fixture
    def course_service(self):
        """Create CourseService instance for testing."""
        mock_collection = Mock()
        return CourseService(mock_collection)
    
    def test_get_all_courses(self, course_service, sample_course):
        """Test retrieving all courses."""
        mock_cursor = Mock()
        mock_cursor.skip.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__iter__ = Mock(return_value=iter([sample_course]))
        
        course_service.collection.find.return_value = mock_cursor
        
        courses = course_service.get_all_courses(skip=0, limit=10)
        
        assert len(courses) == 1
        assert courses[0]["_id"] == str(sample_course["_id"])
        course_service.collection.find.assert_called_once_with({})
        
    def test_get_course_by_id_valid(self, course_service, sample_course):
        """Test retrieving course by valid ID."""
        course_service.collection.find_one.return_value = sample_course
        
        result = course_service.get_course_by_id(str(sample_course["_id"]))
        
        assert result is not None
        assert result["_id"] == str(sample_course["_id"])
        course_service.collection.find_one.assert_called_once_with(
            {"_id": ObjectId(sample_course["_id"])}
        )
        
    def test_get_course_by_id_invalid(self, course_service):
        """Test retrieving course by invalid ID."""
        result = course_service.get_course_by_id("invalid-id")
        
        assert result is None
        course_service.collection.find_one.assert_not_called()
        
    def test_get_course_with_etag(self, course_service, sample_course):
        """Test retrieving course with ETag."""
        course_service.collection.find_one.return_value = sample_course
        
        with patch('services.course_service.generate_etag') as mock_etag:
            mock_etag.return_value = '"test-etag"'
            
            course, etag = course_service.get_course_with_etag(str(sample_course["_id"]))
            
            assert course is not None
            assert course["_id"] == str(sample_course["_id"])
            assert etag == '"test-etag"'
            
    def test_create_course_success(self, course_service):
        """Test successful course creation."""
        course_data = {
            "key": "test-course",
            "title": "Test Course",
            "folderName": "test_course",
            "sizeBytes": 1000,
            "sectionCount": 5,
            "totalVideos": 10
        }
        
        mock_insert = Mock()
        mock_insert.inserted_id = ObjectId()
        course_service.collection.insert_one.return_value = mock_insert
        
        with patch('services.course_service.validate_course_data') as mock_validate:
            mock_validate.return_value = course_data
            
            with patch('services.course_service.CourseModel.create_course') as mock_create:
                mock_create.return_value = {**course_data, "_id": mock_insert.inserted_id}
                course_service.collection.find_one.return_value = mock_create.return_value
                
                result = course_service.create_course(course_data)
                
                assert result is not None
                assert result["_id"] == str(mock_insert.inserted_id)
                mock_validate.assert_called_once_with(course_data)
                mock_create.assert_called_once_with(course_data)
                
    def test_update_course_success(self, course_service, sample_course):
        """Test successful course update."""
        course_id = str(sample_course["_id"])
        update_data = {"title": "Updated Title"}
        
        course_service.collection.find_one.side_effect = [sample_course, sample_course]
        course_service.collection.update_one.return_value.modified_count = 1
        
        with patch('services.course_service.CourseModel.update_course') as mock_update:
            mock_update.return_value = {"title": "Updated Title", "updatedAt": sample_course["updatedAt"]}
            
            with patch('services.course_service.verify_etag') as mock_verify:
                mock_verify.return_value = True
                
                updated_course, etag_match = course_service.update_course(
                    course_id, update_data, "test-etag"
                )
                
                assert updated_course is not None
                assert etag_match is True
                course_service.collection.update_one.assert_called_once()
                
    def test_delete_course_success(self, course_service, sample_course):
        """Test successful course deletion."""
        course_id = str(sample_course["_id"])
        
        course_service.collection.find_one.return_value = sample_course
        course_service.collection.delete_one.return_value.deleted_count = 1
        
        with patch('services.course_service.verify_etag') as mock_verify:
            mock_verify.return_value = True
            
            deleted, etag_match = course_service.delete_course(course_id, "test-etag")
            
            assert deleted is True
            assert etag_match is True
            course_service.collection.delete_one.assert_called_once_with(
                {"_id": ObjectId(course_id)}
            )
            
    def test_search_courses(self, course_service, sample_course):
        """Test course search."""
        query = "python"
        mock_cursor = Mock()
        mock_cursor.__iter__ = Mock(return_value=iter([sample_course]))
        course_service.collection.find.return_value = mock_cursor
        
        results = course_service.search_courses(query)
        
        assert len(results) == 1
        course_service.collection.find.assert_called_once_with({
            "$or": [
                {"title": {"$regex": query, "$options": "i"}},
                {"key": {"$regex": query, "$options": "i"}},
                {"folderName": {"$regex": query, "$options": "i"}}
            ]
        })
```

### 4.2 services/continue_watching_service.py 测试

```python
# tests/unit/services/test_continue_watching_service.py
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from bson import ObjectId
from services.continue_watching_service import ContinueWatchingService

class TestContinueWatchingService:
    """Test cases for ContinueWatchingService class."""
    
    @pytest.fixture
    def continue_watching_service(self):
        """Create ContinueWatchingService instance for testing."""
        mock_collection = Mock()
        return ContinueWatchingService(mock_collection)
    
    def test_get_user_continue_watching(self, continue_watching_service, sample_continue_watching):
        """Test retrieving user's continue watching items."""
        user_id = str(sample_continue_watching["userId"])
        
        mock_cursor = Mock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__iter__ = Mock(return_value=iter([sample_continue_watching]))
        
        continue_watching_service.collection.find.return_value = mock_cursor
        
        results = continue_watching_service.get_user_continue_watching(
            user_id=user_id,
            limit=20,
            include_completed=False
        )
        
        assert len(results) == 1
        assert results[0]["_id"] == str(sample_continue_watching["_id"])
        
        # Verify query includes date filter
        call_args = continue_watching_service.collection.find.call_args[0][0]
        assert "lastWatchedAt" in call_args
        assert call_args["completed"] is False
        assert call_args["isActive"] is True
        
    def test_get_watch_progress_by_content(self, continue_watching_service, sample_continue_watching):
        """Test retrieving watch progress by content."""
        user_id = str(sample_continue_watching["userId"])
        content_id = str(sample_continue_watching["contentId"])
        
        continue_watching_service.collection.find_one.return_value = sample_continue_watching
        
        result = continue_watching_service.get_watch_progress_by_content(user_id, content_id)
        
        assert result is not None
        assert result["_id"] == str(sample_continue_watching["_id"])
        
    def test_upsert_watch_progress_create(self, continue_watching_service):
        """Test creating new watch progress."""
        progress_data = {
            "userId": str(ObjectId()),
            "courseId": str(ObjectId()),
            "sectionId": str(ObjectId()),
            "contentId": str(ObjectId()),
            "currentTime": 120,
            "duration": 600
        }
        
        # Mock no existing progress
        continue_watching_service.collection.find_one.return_value = None
        
        mock_insert = Mock()
        mock_insert.inserted_id = ObjectId()
        continue_watching_service.collection.insert_one.return_value = mock_insert
        
        with patch('services.continue_watching_service.ContinueWatchingModel.create_watch_progress') as mock_create:
            mock_create.return_value = {**progress_data, "_id": mock_insert.inserted_id}
            continue_watching_service.collection.find_one.return_value = mock_create.return_value
            
            result = continue_watching_service.upsert_watch_progress(
                progress_data, str(ObjectId())
            )
            
            assert result is not None
            mock_create.assert_called_once()
            continue_watching_service.collection.insert_one.assert_called_once()
            
    def test_upsert_watch_progress_update(self, continue_watching_service, sample_continue_watching):
        """Test updating existing watch progress."""
        progress_data = {
            "userId": str(sample_continue_watching["userId"]),
            "courseId": str(sample_continue_watching["courseId"]),
            "sectionId": str(sample_continue_watching["sectionId"]),
            "contentId": str(sample_continue_watching["contentId"]),
            "currentTime": 300,
            "duration": 600
        }
        
        continue_watching_service.collection.find_one.return_value = sample_continue_watching
        continue_watching_service.collection.update_one.return_value.modified_count = 1
        
        with patch('services.continue_watching_service.ContinueWatchingModel.update_watch_progress') as mock_update:
            mock_update.return_value = {"currentTime": 300}
            continue_watching_service.collection.find_one.return_value = sample_continue_watching
            
            result = continue_watching_service.upsert_watch_progress(
                progress_data, str(sample_continue_watching["userId"])
            )
            
            assert result is not None
            mock_update.assert_called_once()
            continue_watching_service.collection.update_one.assert_called_once()
            
    def test_mark_as_completed(self, continue_watching_service, sample_continue_watching):
        """Test marking content as completed."""
        user_id = str(sample_continue_watching["userId"])
        content_id = str(sample_continue_watching["contentId"])
        
        continue_watching_service.collection.update_one.return_value.modified_count = 1
        continue_watching_service.collection.find_one.return_value = sample_continue_watching
        
        result = continue_watching_service.mark_as_completed(content_id, user_id)
        
        assert result is not None
        assert result["_id"] == str(sample_continue_watching["_id"])
        
        # Verify update includes completion fields
        update_call = continue_watching_service.collection.update_one.call_args
        update_doc = update_call[0][1]["$set"]
        assert update_doc["completed"] is True
        assert update_doc["progressPercentage"] == 100
        
    def test_get_watch_statistics(self, continue_watching_service):
        """Test getting watch statistics."""
        user_id = str(ObjectId())
        
        # Mock aggregation results
        mock_aggregate_result = [{"totalWatchTime": 3600}]
        continue_watching_service.collection.aggregate.return_value = mock_aggregate_result
        
        continue_watching_service.collection.count_documents.side_effect = [10, 5, 3]
        
        stats = continue_watching_service.get_watch_statistics(user_id)
        
        assert "totalWatchTime" in stats
        assert "totalContent" in stats
        assert "completedContent" in stats
        assert "completionRate" in stats
        assert "recentActivity7Days" in stats
        assert "topCourses" in stats
        
        assert stats["totalContent"] == 10
        assert stats["completedContent"] == 5
        assert stats["completionRate"] == 50.0
        
    def test_cleanup_old_progress(self, continue_watching_service):
        """Test cleaning up old progress records."""
        user_id = str(ObjectId())
        
        continue_watching_service.collection.update_many.return_value.modified_count = 3
        
        cleaned = continue_watching_service.cleanup_old_progress(user_id, days_old=90)
        
        assert cleaned == 3
        
        # Verify update sets isActive to False
        update_call = continue_watching_service.collection.update_many.call_args
        update_doc = update_call[0][1]["$set"]
        assert update_doc["isActive"] is False
```

## 5. API路由测试

### 5.1 routers/auth.py 测试

```python
# tests/unit/routers/test_auth.py
import pytest
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient
from server import app

class TestAuthRouter:
    """Test cases for authentication router."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        with TestClient(app) as client:
            yield client
    
    @pytest.fixture(autouse=True)
    def setup_env(self):
        """Setup environment for each test."""
        with patch.dict('os.environ', {'AUTH_ENABLED': 'true'}):
            yield
    
    def test_login_local_success(self, client, sample_user):
        """Test successful local login."""
        login_data = {
            "username": "testuser",
            "password": "secret"
        }
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.authenticate_hybrid_user.return_value = sample_user
            mock_auth_service.create_access_token.return_value = "access.token"
            mock_auth_service.create_refresh_token.return_value = "refresh.token"
            mock_auth_service.access_token_expire_minutes = 30
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/local/login", json=login_data)
            
            assert response.status_code == 200
            data = response.json()
            
            assert "access_token" in data
            assert "refresh_token" in data
            assert "token_type" in data
            assert data["token_type"] == "bearer"
            assert "user" in data
            assert data["user"]["email"] == sample_user["email"]
            
    def test_login_local_invalid_credentials(self, client):
        """Test local login with invalid credentials."""
        login_data = {
            "username": "testuser",
            "password": "wrongpassword"
        }
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.authenticate_hybrid_user.return_value = None
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/local/login", json=login_data)
            
            assert response.status_code == 401
            assert "detail" in response.json()
            
    def test_register_local_success(self, client):
        """Test successful local registration."""
        register_data = {
            "email": "new@example.com",
            "username": "newuser",
            "password": "password123",
            "name": "New User"
        }
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.create_local_user.return_value = {
                "_id": "507f1f77bcf86cd799439011",
                "email": "new@example.com",
                "username": "newuser",
                "name": "New User",
                "provider": "local",
                "roles": ["learner"],
                "is_active": True
            }
            mock_auth_service.create_access_token.return_value = "access.token"
            mock_auth_service.create_refresh_token.return_value = "refresh.token"
            mock_auth_service.access_token_expire_minutes = 30
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/local/register", json=register_data)
            
            assert response.status_code == 200
            data = response.json()
            
            assert "access_token" in data
            assert "refresh_token" in data
            assert "user" in data
            assert data["user"]["email"] == "new@example.com"
            
    def test_register_local_duplicate(self, client):
        """Test local registration with duplicate email."""
        register_data = {
            "email": "existing@example.com",
            "username": "existinguser",
            "password": "password123",
            "name": "Existing User"
        }
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.create_local_user.return_value = None
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/local/register", json=register_data)
            
            assert response.status_code == 400
            
    def test_get_current_user_info(self, client, sample_user, auth_headers):
        """Test getting current user information."""
        with patch('routers.auth.get_optional_user') as mock_dependency:
            mock_dependency.return_value = sample_user
            
            response = client.get("/api/v1/auth/me", headers=auth_headers)
            
            assert response.status_code == 200
            data = response.json()
            assert data["email"] == sample_user["email"]
            
    def test_get_auth_status_enabled(self, client):
        """Test checking authentication status when enabled."""
        response = client.get("/api/v1/auth/status")
        
        assert response.status_code == 200
        data = response.json()
        assert data["authentication_enabled"] is True
        
    def test_get_auth_status_disabled(self, client):
        """Test checking authentication status when disabled."""
        with patch.dict('os.environ', {'AUTH_ENABLED': 'false'}):
            response = client.get("/api/v1/auth/status")
            
            assert response.status_code == 200
            data = response.json()
            assert data["authentication_enabled"] is False
            
    def test_refresh_tokens_success(self, client):
        """Test successful token refresh."""
        refresh_data = {"refresh_token": "valid.refresh.token"}
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.refresh_tokens.return_value = {
                "access_token": "new.access.token",
                "refresh_token": "new.refresh.token",
                "token_type": "bearer",
                "expires_in": 1800,
                "user": {"email": "test@example.com"}
            }
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/refresh-json", json=refresh_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            
    def test_refresh_tokens_invalid(self, client):
        """Test token refresh with invalid token."""
        refresh_data = {"refresh_token": "invalid.token"}
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.refresh_tokens.return_value = None
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/refresh-json", json=refresh_data)
            
            assert response.status_code == 401
            
    def test_check_username_available(self, client):
        """Test checking available username."""
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.user_collection.find_one.return_value = None
            
            mock_service.return_value = mock_auth_service
            
            response = client.post(
                "/api/v1/auth/local/check-username",
                params={"username": "newuser"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["available"] is True
            
    def test_check_username_taken(self, client):
        """Test checking taken username."""
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.user_collection.find_one.return_value = {"username": "existing"}
            
            mock_service.return_value = mock_auth_service
            
            response = client.post(
                "/api/v1/auth/local/check-username",
                params={"username": "existing"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["available"] is False
```

### 5.2 routers/courses.py 测试

```python
# tests/unit/routers/test_courses.py
import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from server import app

class TestCoursesRouter:
    """Test cases for courses router."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        with TestClient(app) as client:
            yield client
    
    def test_get_courses(self, client, sample_course):
        """Test getting all courses."""
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.get_all_courses.return_value = [sample_course]
            
            mock_service.return_value = mock_course_service
            
            response = client.get("/api/v1/courses")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["title"] == sample_course["title"]
            
    def test_get_course_by_id(self, client, sample_course):
        """Test getting course by ID."""
        course_id = str(sample_course["_id"])
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.get_course_with_etag.return_value = (sample_course, '"test-etag"')
            
            mock_service.return_value = mock_course_service
            
            response = client.get(f"/api/v1/courses/{course_id}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["_id"] == course_id
            assert "ETag" in response.headers
            
    def test_get_course_not_found(self, client):
        """Test getting non-existent course."""
        course_id = "507f1f77bcf86cd799439011"
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.get_course_with_etag.return_value = (None, None)
            
            mock_service.return_value = mock_course_service
            
            response = client.get(f"/api/v1/courses/{course_id}")
            
            assert response.status_code == 404
            
    def test_head_course(self, client, sample_course):
        """Test HEAD request for course."""
        course_id = str(sample_course["_id"])
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.get_course_with_etag.return_value = (sample_course, '"test-etag"')
            
            mock_service.return_value = mock_course_service
            
            response = client.head(f"/api/v1/courses/{course_id}")
            
            assert response.status_code == 200
            assert "ETag" in response.headers
            assert len(response.content) == 0  # HEAD should not have body
            
    def test_create_course(self, client, sample_course):
        """Test creating a new course."""
        course_data = {
            "key": "new-course",
            "title": "New Course",
            "folderName": "new_course",
            "sizeBytes": 1000,
            "sectionCount": 5,
            "totalVideos": 10
        }
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.create_course.return_value = {
                **sample_course,
                "_id": str(sample_course["_id"])
            }
            mock_course_service.get_course_with_etag.return_value = (sample_course, '"test-etag"')
            
            mock_service.return_value = mock_course_service
            
            response = client.post("/api/v1/courses", json=course_data)
            
            assert response.status_code == 201  # Created
            assert "Location" in response.headers
            assert "ETag" in response.headers
            
    def test_update_course(self, client, sample_course):
        """Test updating an existing course."""
        course_id = str(sample_course["_id"])
        update_data = {"title": "Updated Course"}
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.atomic_update_course.return_value = {
                **sample_course,
                "title": "Updated Course"
            }
            mock_course_service.get_course_with_etag.return_value = (sample_course, '"new-etag"')
            
            mock_service.return_value = mock_course_service
            
            headers = {"If-Match": '"old-etag"'}
            response = client.put(
                f"/api/v1/courses/{course_id}",
                json=update_data,
                headers=headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["title"] == "Updated Course"
            assert "ETag" in response.headers
            
    def test_update_course_etag_mismatch(self, client, sample_course):
        """Test updating course with ETag mismatch."""
        course_id = str(sample_course["_id"])
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.atomic_update_course.return_value = None
            
            mock_service.return_value = mock_course_service
            
            headers = {"If-Match": '"wrong-etag"'}
            response = client.put(
                f"/api/v1/courses/{course_id}",
                json={"title": "Updated"},
                headers=headers
            )
            
            assert response.status_code == 412  # Precondition Failed
            
    def test_delete_course(self, client, sample_course):
        """Test deleting a course."""
        course_id = str(sample_course["_id"])
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.delete_course.return_value = (True, True)
            
            mock_service.return_value = mock_course_service
            
            headers = {"If-Match": '"test-etag"'}
            response = client.delete(
                f"/api/v1/courses/{course_id}",
                headers=headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "message" in data
            
    def test_search_courses(self, client, sample_course):
        """Test searching courses."""
        query = "python"
        
        with patch('routers.courses.get_course_service') as mock_service:
            mock_course_service = Mock()
            mock_course_service.search_courses.return_value = [sample_course]
            
            mock_service.return_value = mock_course_service
            
            response = client.get(f"/api/v1/courses/search/{query}")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
```

### 5.3 routers/continue_watching.py 测试

```python
# tests/unit/routers/test_continue_watching.py
import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from server import app

class TestContinueWatchingRouter:
    """Test cases for continue watching router."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        with TestClient(app) as client:
            yield client
    
    def test_get_continue_watching(self, client, sample_continue_watching, auth_headers):
        """Test getting continue watching items."""
        with patch('routers.continue_watching.get_continue_watching_service') as mock_service:
            mock_cw_service = Mock()
            mock_cw_service.get_user_continue_watching.return_value = [sample_continue_watching]
            
            mock_service.return_value = mock_cw_service
            
            # Mock authentication
            with patch('routers.continue_watching.learner_access') as mock_auth:
                mock_auth.return_value = {"_id": str(sample_continue_watching["userId"])}
                
                response = client.get("/api/v1/continue-watching", headers=auth_headers)
                
                assert response.status_code == 200
                data = response.json()
                assert len(data) == 1
                assert data[0]["_id"] == str(sample_continue_watching["_id"])
                
    def test_get_content_progress(self, client, sample_continue_watching, auth_headers):
        """Test getting specific content progress."""
        content_id = str(sample_continue_watching["contentId"])
        
        with patch('routers.continue_watching.get_continue_watching_service') as mock_service:
            mock_cw_service = Mock()
            mock_cw_service.get_watch_progress_by_content.return_value = sample_continue_watching
            
            mock_service.return_value = mock_cw_service
            
            with patch('routers.continue_watching.learner_access') as mock_auth:
                mock_auth.return_value = {"_id": str(sample_continue_watching["userId"])}
                
                response = client.get(
                    f"/api/v1/continue-watching/content/{content_id}",
                    headers=auth_headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["_id"] == str(sample_continue_watching["_id"])
                
    def test_upsert_watch_progress_create(self, client, sample_continue_watching, auth_headers):
        """Test creating new watch progress."""
        progress_data = {
            "userId": str(sample_continue_watching["userId"]),
            "courseId": str(sample_continue_watching["courseId"]),
            "sectionId": str(sample_continue_watching["sectionId"]),
            "contentId": str(sample_continue_watching["contentId"]),
            "currentTime": 120,
            "duration": 600
        }
        
        with patch('routers.continue_watching.get_continue_watching_service') as mock_service:
            mock_cw_service = Mock()
            mock_cw_service.upsert_watch_progress.return_value = sample_continue_watching
            mock_cw_service.get_watch_progress_with_etag.return_value = (sample_continue_watching, '"test-etag"')
            
            mock_service.return_value = mock_cw_service
            
            with patch('routers.continue_watching.learner_access') as mock_auth:
                mock_auth.return_value = {"_id": str(sample_continue_watching["userId"])}
                
                response = client.post(
                    "/api/v1/continue-watching",
                    json=progress_data,
                    headers=auth_headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["_id"] == str(sample_continue_watching["_id"])
                assert "ETag" in response.headers
                
    def test_mark_content_completed(self, client, sample_continue_watching, auth_headers):
        """Test marking content as completed."""
        content_id = str(sample_continue_watching["contentId"])
        
        with patch('routers.continue_watching.get_continue_watching_service') as mock_service:
            mock_cw_service = Mock()
            mock_cw_service.mark_as_completed.return_value = sample_continue_watching
            
            mock_service.return_value = mock_cw_service
            
            with patch('routers.continue_watching.learner_access') as mock_auth:
                mock_auth.return_value = {"_id": str(sample_continue_watching["userId"])}
                
                response = client.post(
                    f"/api/v1/continue-watching/content/{content_id}/complete",
                    headers=auth_headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert "message" in data
                assert "progress" in data
                
    def test_get_watch_statistics(self, client, sample_continue_watching, auth_headers):
        """Test getting watch statistics."""
        with patch('routers.continue_watching.get_continue_watching_service') as mock_service:
            mock_cw_service = Mock()
            mock_cw_service.get_watch_statistics.return_value = {
                "totalWatchTime": 3600,
                "totalContent": 10,
                "completedContent": 5,
                "completionRate": 50.0
            }
            
            mock_service.return_value = mock_cw_service
            
            with patch('routers.continue_watching.learner_access') as mock_auth:
                mock_auth.return_value = {"_id": str(sample_continue_watching["userId"])}
                
                response = client.get(
                    "/api/v1/continue-watching/stats",
                    headers=auth_headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert "totalWatchTime" in data
                assert "completionRate" in data
```

## 6. 工具函数测试

### 6.1 utils/validation.py 测试

```python
# tests/unit/utils/test_validation.py
import pytest
from bson import ObjectId
from utils.validation import (
    validate_object_id,
    convert_object_ids,
    validate_course_data,
    validate_course_content_data,
    validate_section_assets_data
)

class TestValidation:
    """Test cases for validation utilities."""
    
    def test_validate_object_id_valid(self):
        """Test validating valid ObjectId."""
        valid_id = str(ObjectId())
        assert validate_object_id(valid_id) is True
        
    def test_validate_object_id_invalid(self):
        """Test validating invalid ObjectId."""
        assert validate_object_id("invalid-id") is False
        assert validate_object_id("") is False
        assert validate_object_id(None) is False
        assert validate_object_id(123) is False
        
    def test_convert_object_ids(self):
        """Test converting string ObjectIds to ObjectId objects."""
        data = {
            "userId": "507f1f77bcf86cd799439011",
            "courseId": "507f1f77bcf86cd799439012",
            "name": "Test Course",
            "metadata": {
                "createdBy": "507f1f77bcf86cd799439013",
                "updatedBy": "507f1f77bcf86cd799439014"
            },
            "tags": ["python", "basics"],
            "assets": [
                {"assetId": "507f1f77bcf86cd799439015", "name": "Asset 1"},
                {"assetId": "507f1f77bcf86cd799439016", "name": "Asset 2"}
            ]
        }
        
        converted = convert_object_ids(data)
        
        # Check ID fields converted
        assert isinstance(converted["userId"], ObjectId)
        assert isinstance(converted["courseId"], ObjectId)
        assert isinstance(converted["metadata"]["createdBy"], ObjectId)
        assert isinstance(converted["metadata"]["updatedBy"], ObjectId)
        
        # Check non-ID fields unchanged
        assert converted["name"] == "Test Course"
        assert converted["tags"] == ["python", "basics"]
        
        # Check nested arrays
        assert isinstance(converted["assets"][0]["assetId"], ObjectId)
        assert isinstance(converted["assets"][1]["assetId"], ObjectId)
        
    def test_validate_course_data_success(self):
        """Test validating valid course data."""
        course_data = {
            "key": "python-basics",
            "title": "Python Basics",
            "folderName": "python_basics",
            "sizeBytes": 1024000,
            "sectionCount": 10,
            "totalVideos": 25
        }
        
        validated = validate_course_data(course_data)
        
        assert validated["key"] == "python-basics"
        assert validated["title"] == "Python Basics"
        assert validated["folderName"] == "python_basics"
        assert validated["sizeBytes"] == 1024000
        assert validated["sectionCount"] == 10
        assert validated["totalVideos"] == 25
        
        # Check defaults set
        assert validated["courseDescription"] == ""
        assert validated["isYouTube"] is False
        assert validated["courseAssets"] == []
        
    def test_validate_course_data_missing_field(self):
        """Test validating course data with missing required field."""
        course_data = {
            "key": "python-basics",
            "title": "Python Basics",
            "folderName": "python_basics",
            "sizeBytes": 1024000,
            # Missing sectionCount
            "totalVideos": 25
        }
        
        with pytest.raises(ValueError, match="Missing required field: sectionCount"):
            validate_course_data(course_data)
            
    def test_validate_course_data_invalid_size(self):
        """Test validating course data with invalid size."""
        course_data = {
            "key": "python-basics",
            "title": "Python Basics",
            "folderName": "python_basics",
            "sizeBytes": -100,  # Invalid negative size
            "sectionCount": 10,
            "totalVideos": 25
        }
        
        with pytest.raises(ValueError, match="sizeBytes must be a positive integer"):
            validate_course_data(course_data)
            
    def test_validate_course_content_data_success(self):
        """Test validating valid course content data."""
        course_id = str(ObjectId())
        content_data = {
            "courseTitle": "Python Basics",
            "title": "Introduction to Python",
            "section": "Getting Started",
            "videoFilename": "intro.mp4",
            "fileSizeBytes": 10485760,
            "lessonCount": 5,
            "courseId": course_id
        }
        
        validated = validate_course_content_data(content_data)
        
        assert validated["courseTitle"] == "Python Basics"
        assert validated["title"] == "Introduction to Python"
        assert validated["section"] == "Getting Started"
        assert validated["videoFilename"] == "intro.mp4"
        assert validated["fileSizeBytes"] == 10485760
        assert validated["lessonCount"] == 5
        assert validated["courseId"] == course_id
        
        # Check defaults
        assert validated["lessonDescription"] == ""
        assert validated["isYouTube"] is False
        
    def test_validate_course_content_data_invalid_course_id(self):
        """Test validating course content with invalid course ID."""
        content_data = {
            "courseTitle": "Python Basics",
            "title": "Introduction to Python",
            "section": "Getting Started",
            "videoFilename": "intro.mp4",
            "fileSizeBytes": 10485760,
            "lessonCount": 5,
            "courseId": "invalid-id"
        }
        
        with pytest.raises(ValueError, match="Invalid courseId"):
            validate_course_content_data(content_data)
```

### 6.2 utils/etag.py 测试

```python
# tests/unit/utils/test_etag.py
import pytest
from datetime import datetime
from utils.etag import (
    generate_etag,
    verify_etag,
    extract_etag,
    verify_if_none_match
)

class TestETag:
    """Test cases for ETag utilities."""
    
    def test_generate_etag(self):
        """Test ETag generation."""
        data = {
            "title": "Test Course",
            "description": "Test Description",
            "updatedAt": datetime(2023, 1, 1, 12, 0, 0)
        }
        
        etag = generate_etag(data)
        
        assert isinstance(etag, str)
        assert etag.startswith('"') and etag.endswith('"')
        assert len(etag.strip('"')) == 32  # MD5 hash length
        
    def test_generate_etag_no_updated_at(self):
        """Test ETag generation without updatedAt."""
        data = {
            "title": "Test Course",
            "description": "Test Description"
        }
        
        etag = generate_etag(data)
        assert etag is not None
        
    def test_generate_etag_exception(self):
        """Test ETag generation with exception."""
        # Create data that can't be JSON serialized
        class Unserializable:
            pass
        
        data = {"unserializable": Unserializable()}
        
        etag = generate_etag(data)
        assert etag == '"fallback-etag"'
        
    def test_verify_etag_match(self):
        """Test ETag verification with match."""
        data = {
            "title": "Test Course",
            "updatedAt": datetime(2023, 1, 1, 12, 0, 0)
        }
        
        etag = generate_etag(data)
        assert verify_etag(data, etag) is True
        
    def test_verify_etag_no_match(self):
        """Test ETag verification with no match."""
        data1 = {
            "title": "Test Course",
            "updatedAt": datetime(2023, 1, 1, 12, 0, 0)
        }
        
        data2 = {
            "title": "Updated Course",
            "updatedAt": datetime(2023, 1, 1, 12, 0, 0)
        }
        
        etag1 = generate_etag(data1)
        assert verify_etag(data2, etag1) is False
        
    def test_verify_etag_no_if_match(self):
        """Test ETag verification without If-Match header."""
        data = {"title": "Test Course"}
        assert verify_etag(data, None) is False
        assert verify_etag(data, "") is False
        
    def test_extract_etag(self):
        """Test ETag extraction from header."""
        # Test with quotes
        assert extract_etag('"test-etag"') == "test-etag"
        
        # Test with weak validation
        assert extract_etag('W/"weak-etag"') == "weak-etag"
        
        # Test without quotes (edge case)
        assert extract_etag("test-etag") == "test-etag"
        
        # Test empty
        assert extract_etag("") == ""
        assert extract_etag(None) == ""
        
    def test_verify_if_none_match(self):
        """Test If-None-Match verification."""
        data = {
            "title": "Test Course",
            "updatedAt": datetime(2023, 1, 1, 12, 0, 0)
        }
        
        etag = generate_etag(data).strip('"')
        
        # Test matching ETag
        assert verify_if_none_match(data, f'"{etag}"') is True
        
        # Test multiple ETags
        assert verify_if_none_match(data, f'"other-etag", "{etag}"') is True
        
        # Test wildcard
        assert verify_if_none_match(data, "*") is True
        
        # Test no match
        assert verify_if_none_match(data, '"different-etag"') is False
        
        # Test empty header
        assert verify_if_none_match(data, None) is False
        assert verify_if_none_match(data, "") is False
```

## 7. 集成测试

### 7.1 认证流程集成测试

```python
# tests/integration/test_auth_flow.py
import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from server import app

class TestAuthIntegration:
    """Integration tests for authentication flow."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        with TestClient(app) as client:
            yield client
    
    def test_complete_auth_flow(self, client):
        """Test complete authentication flow: register -> login -> get profile."""
        # Step 1: Register new user
        register_data = {
            "email": "integration@example.com",
            "username": "integrationuser",
            "password": "Integration123!",
            "name": "Integration User"
        }
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            
            # Mock successful registration
            mock_auth_service.create_local_user.return_value = {
                "_id": "507f1f77bcf86cd799439099",
                "email": register_data["email"],
                "username": register_data["username"],
                "name": register_data["name"],
                "provider": "local",
                "roles": ["learner"],
                "is_active": True
            }
            
            mock_auth_service.create_access_token.return_value = "access.token.123"
            mock_auth_service.create_refresh_token.return_value = "refresh.token.123"
            mock_auth_service.access_token_expire_minutes = 30
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/local/register", json=register_data)
            assert response.status_code == 200
            
            register_response = response.json()
            assert "access_token" in register_response
            assert "refresh_token" in register_response
            assert "user" in register_response
            
            access_token = register_response["access_token"]
            
        # Step 2: Get user profile with token
        with patch('routers.auth.get_optional_user') as mock_dependency:
            mock_dependency.return_value = {
                "_id": "507f1f77bcf86cd799439099",
                "email": register_data["email"],
                "username": register_data["username"],
                "name": register_data["name"],
                "roles": ["learner"],
                "is_admin": False
            }
            
            headers = {"Authorization": f"Bearer {access_token}"}
            response = client.get("/api/v1/auth/me", headers=headers)
            
            assert response.status_code == 200
            profile = response.json()
            assert profile["email"] == register_data["email"]
            assert profile["username"] == register_data["username"]
            
    def test_password_change_flow(self, client):
        """Test password change flow."""
        user_id = "507f1f77bcf86cd799439088"
        
        # Mock authentication
        with patch('routers.auth.get_optional_user') as mock_user:
            mock_user.return_value = {
                "_id": user_id,
                "email": "changepass@example.com",
                "provider": "local",
                "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW"  # "secret"
            }
            
            # Mock auth service for password change
            with patch('routers.auth.get_auth_service') as mock_service:
                mock_auth_service = Mock()
                mock_auth_service.change_password.return_value = True
                mock_auth_service.get_user_by_id.return_value = {
                    "_id": user_id,
                    "email": "changepass@example.com",
                    "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW"
                }
                
                mock_service.return_value = mock_auth_service
                
                change_data = {
                    "current_password": "secret",
                    "new_password": "NewPassword123!"
                }
                
                headers = {"Authorization": "Bearer valid.token"}
                response = client.post(
                    "/api/v1/auth/local/change-password",
                    json=change_data,
                    headers=headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert "message" in data
                
    def test_token_refresh_flow(self, client):
        """Test token refresh flow."""
        refresh_data = {"refresh_token": "valid.refresh.token"}
        
        with patch('routers.auth.get_auth_service') as mock_service:
            mock_auth_service = Mock()
            mock_auth_service.refresh_tokens.return_value = {
                "access_token": "new.access.token",
                "refresh_token": "new.refresh.token",
                "token_type": "bearer",
                "expires_in": 1800,
                "user": {
                    "_id": "507f1f77bcf86cd799439077",
                    "email": "refresh@example.com"
                }
            }
            
            mock_service.return_value = mock_auth_service
            
            response = client.post("/api/v1/auth/refresh-json", json=refresh_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            assert data["token_type"] == "bearer"
```

## 8. 测试运行配置

### 8.1 pytest.ini 配置文件

```ini
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

# Add project root to Python path
pythonpath = .

# Configure asyncio mode for async tests
asyncio_mode = auto

# Test markers
markers =
    unit: Unit tests
    integration: Integration tests
    auth: Authentication tests
    slow: Slow running tests
    
# Default test timeout (seconds)
timeout = 30

# Show detailed diffs for assertions
diffstyle = unified

# Logging configuration
log_cli = true
log_cli_level = INFO
log_cli_format = %(asctime)s [%(levelname)s] %(name)s: %(message)s
log_cli_date_format = %Y-%m-%d %H:%M:%S
```

### 8.2 运行测试的脚本

```bash
#!/bin/bash
# run_tests.sh

# Exit on error
set -e

echo "Running unit tests..."
pytest tests/unit/ -v --cov=. --cov-report=html --cov-report=term

echo -e "\nRunning integration tests..."
pytest tests/integration/ -v -m integration

echo -e "\nRunning all tests with coverage report..."
pytest tests/ -v --cov=. --cov-report=html --cov-report=term

# Generate coverage badge (optional)
coverage-badge -o coverage.svg

echo -e "\nTest execution completed!"
```

### 8.3 GitHub Actions 工作流

```yaml
# .github/workflows/tests.yml
name: Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      mongodb:
        image: mongo:latest
        ports:
          - 27017:27017
        options: >-
          --health-cmd mongo --eval "db.adminCommand('ping')"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-asyncio pytest-cov
    
    - name: Run unit tests
      run: |
        pytest tests/unit/ -v --cov=. --cov-report=xml
    
    - name: Run integration tests
      run: |
        pytest tests/integration/ -v -m integration
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        flags: unittests
        name: codecov-umbrella
```

## 9. 测试最佳实践和指南

### 9.1 测试命名约定

```python
# 测试文件命名: test_<module_name>.py
# 测试类命名: Test<ClassName>
# 测试方法命名: test_<method_name>_<scenario>

# 示例:
# test_auth_service.py
# TestAuthService 类
# test_authenticate_local_user_success() 方法
# test_authenticate_local_user_wrong_password() 方法
```

### 9.2 测试组织原则

1. **单元测试**: 测试单个函数或方法
   - 放置在 `tests/unit/` 目录
   - 使用模拟对象隔离依赖
   - 快速执行

2. **集成测试**: 测试组件交互
   - 放置在 `tests/integration/` 目录
   - 测试API端点、数据库交互
   - 使用测试数据库

3. **测试夹具**: 在 `conftest.py` 中定义
   - 共享测试数据
   - 模拟对象配置
   - 环境设置

### 9.3 测试覆盖率目标

```python
# 目标覆盖率:
# - 业务逻辑: 90%+
# - 数据模型: 100%
# - API路由: 80%+
# - 工具函数: 100%

# 运行覆盖率报告:
# pytest --cov=. --cov-report=html
```

### 9.4 测试数据管理

```python
# 使用夹具提供测试数据
@pytest.fixture
def sample_user():
    return {
        "_id": ObjectId(),
        "email": "test@example.com",
        # ... other fields
    }

# 使用工厂模式生成测试数据
class TestDataFactory:
    @staticmethod
    def create_user(**kwargs):
        base_user = {
            "_id": ObjectId(),
            "email": "user@example.com",
            "name": "Test User",
            # ... default fields
        }
        return {**base_user, **kwargs}
```

这个单元测试方案提供了完整的测试覆盖，包括：

1. **认证模块测试**: UserModel, AuthService, 角色管理, 依赖注入
2. **数据模型测试**: 所有模型类的序列化和验证
3. **服务层测试**: 业务逻辑和服务方法
4. **API路由测试**: 所有端点的HTTP请求测试
5. **工具函数测试**: 验证、ETag生成等工具函数
6. **集成测试**: 完整的工作流程测试

每个测试都遵循AAA模式（Arrange-Act-Assert），使用适当的模拟对象，并包含清晰的错误处理。测试配置包括pytest设置、覆盖率报告和CI/CD集成。