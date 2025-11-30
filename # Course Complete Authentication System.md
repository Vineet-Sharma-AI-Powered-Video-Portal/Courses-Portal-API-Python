# Course Portal API - Complete Authentication System

## 📋 Table of Contents
- [Overview](#overview)
- [Architecture & UML Diagrams](#architecture--uml-diagrams)
- [Authentication Flows](#-authentication-flows)
- [API Endpoints](#-api-endpoints)
- [Integration Examples](#-integration-examples)
- [Development Details](#-development-details)
- [Security Features](#-security-features)
- [Installation & Setup](#-installation--setup)

## 🚀 Overview

The Course Portal API provides comprehensive authentication system supporting:
- **Local Authentication** (username/email + password)
- **Social Authentication** (Google OAuth)
- **Hybrid Authentication** (Social users with passwords)
- **Token Management** (JWT access & refresh tokens)
- **Password Management** (reset, change, recovery)
- **Role-Based Access Control** (RBAC)
- **Audit Logging & Security Monitoring**

## 🏗 Architecture & UML Diagrams

### System Architecture
```mermaid
graph TB
    CLIENT[Client Application] --> ROUTER[Auth Router]
    ROUTER --> LOCAL[Local Auth]
    ROUTER --> SOCIAL[Social Auth]
    ROUTER --> HYBRID[Hybrid Auth]
    
    LOCAL --> AUTH_SERVICE[Auth Service]
    SOCIAL --> OAUTH_SERVICE[OAuth Service]
    HYBRID --> AUTH_SERVICE
    
    AUTH_SERVICE --> USER_MODEL[User Model]
    AUTH_SERVICE --> AUDIT_SERVICE[Audit Service]
    OAUTH_SERVICE --> USER_MODEL
    
    USER_MODEL --> DB[(MongoDB)]
    AUDIT_SERVICE --> DB
    
    AUTH_SERVICE --> JWT[JWT Tokens]
    JWT --> CLIENT
```

### Entity Relationship Diagram
```mermaid
erDiagram
    USER {
        ObjectId _id PK
        string email UK
        string username UK
        string password_hash
        string provider
        string provider_id
        array roles
        boolean is_active
        boolean is_admin
        datetime created_at
        datetime updated_at
        datetime last_login
    }
    
    AUDIT_LOG {
        ObjectId _id PK
        string event_type
        ObjectId user_id FK
        string email
        string ip_address
        string user_agent
        json details
        boolean success
        datetime timestamp
    }
    
    TOKEN_DATA {
        string user_id
        string email
        boolean is_admin
        array roles
        string token_type
    }
    
    USER ||--o{ AUDIT_LOG : has
    USER ||--o{ TOKEN_DATA : generates
```

### Authentication Sequence Diagram
```mermaid
sequenceDiagram
    participant C as Client
    participant R as Auth Router
    participant S as Auth Service
    participant DB as Database
    participant A as Audit Service

    C->>R: POST /auth/local/login
    R->>S: authenticate_local_user()
    S->>DB: Find user by email/username
    DB-->>S: User data
    S->>S: Verify password hash
    S->>S: Update last_login
    S->>DB: Update user record
    S->>A: log_event(LOGIN_SUCCESS)
    S->>S: Generate JWT tokens
    S-->>R: User + Tokens
    R-->>C: Return access_token, refresh_token
```

### Token Refresh Flow
```mermaid
sequenceDiagram
    participant C as Client
    participant R as Auth Router
    participant S as Auth Service
    participant J as JWT Verifier
    participant A as Audit Service

    C->>R: POST /auth/refresh
    R->>S: refresh_tokens(refresh_token)
    S->>J: verify_token(refresh_token, "refresh")
    J-->>S: Token data
    S->>S: Validate user active
    S->>S: Generate new tokens
    S->>A: log_event(TOKEN_REFRESH)
    S-->>R: New tokens
    R-->>C: Return new access_token, refresh_token
```

### Audit Logging System
```mermaid
classDiagram
    class AuditService {
        -db: Database
        -audit_collection: Collection
        +log_event()
        +get_user_events()
        +get_recent_events()
        +get_failed_login_attempts()
    }
    
    class AuditEventTypes {
        <<enumeration>>
        LOGIN_SUCCESS
        LOGIN_FAILED
        LOGOUT
        REGISTER
        PASSWORD_CHANGE
        PASSWORD_RESET_REQUEST
        PASSWORD_RESET_COMPLETE
        PROFILE_UPDATE
        ROLE_CHANGE
        ACCOUNT_LOCKED
        ACCOUNT_UNLOCKED
        TOKEN_REFRESH
        TOKEN_REVOKED
        SOCIAL_TO_LOCAL_CONVERSION
        PASSWORD_ADDED_TO_SOCIAL
    }
    
    class AuditEvent {
        -event_type: str
        -user_id: ObjectId
        -email: str
        -ip_address: str
        -user_agent: str
        -details: Dict
        -success: bool
        -timestamp: datetime
    }
    
    AuditService --> AuditEventTypes
    AuditService --> AuditEvent
```

### Role-Based Access Control
```mermaid
classDiagram
    class UserModel {
        +create_user()
        +create_local_user()
        +serialize_user()
    }
    
    class AuthService {
        -user_collection: Collection
        -pwd_context: CryptContext
        +authenticate_local_user()
        +create_local_user()
        +verify_token()
        +create_access_token()
        +create_refresh_token()
    }
    
    class RoleService {
        +normalize_roles()
        +ensure_user_roles()
        +user_has_role()
        +user_has_any_role()
        +user_has_all_roles()
        +has_required_roles()
    }
    
    class TokenData {
        -user_id: str
        -email: str
        -is_admin: bool
        -roles: List[str]
    }
    
    UserModel --> RoleService
    AuthService --> UserModel
    AuthService --> TokenData
    AuthService --> RoleService
```

## 🔐 Authentication Flows

### 1. Local Registration & Login
```
Register → Login → Access Token → Protected Routes
```

### 2. Social Login
```
OAuth Init → Callback → User Creation → Tokens
```

### 3. Token Refresh
```
Access Token Expired → Refresh Token → New Tokens
```

## 📋 API Endpoints

### Local Authentication

#### 1. Register New User
```http
POST /api/v1/auth/local/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "securepassword123",
  "name": "John Doe"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "_id": "507f1f77bcf86cd799439011",
    "email": "user@example.com",
    "username": "johndoe",
    "name": "John Doe",
    "roles": ["learner"],
    "provider": "local",
    "is_active": true
  },
  "message": "Registration successful"
}
```

#### 2. Local Login
```http
POST /api/v1/auth/local/login
Content-Type: application/json

{
  "username": "johndoe",  // or email
  "password": "securepassword123"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "_id": "507f1f77bcf86cd799439011",
    "email": "user@example.com",
    "username": "johndoe",
    "name": "John Doe",
    "roles": ["learner"],
    "provider": "local"
  },
  "provider": "local"
}
```

#### 3. Change Password
```http
POST /api/v1/auth/local/change-password
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "current_password": "oldpassword123",
  "new_password": "newsecurepassword456"
}
```

**Response:**
```json
{
  "message": "Password changed successfully"
}
```

#### 4. Forgot Password
```http
POST /api/v1/auth/local/forgot-password
Content-Type: application/json

{
  "email": "user@example.com"
}
```

**Response:**
```json
{
  "message": "If the email exists and has a password, a reset link has been sent"
}
```

#### 5. Reset Password
```http
POST /api/v1/auth/local/reset-password
Content-Type: application/json

{
  "token": "reset_token_from_email",
  "new_password": "newsecurepassword456"
}
```

**Response:**
```json
{
  "message": "Password reset successfully"
}
```

---

### Social Authentication

#### 1. Initiate Google OAuth
```http
GET /api/v1/auth/google/login
```

**Response:** Redirects to Google OAuth consent screen

#### 2. OAuth Callback (Handled by frontend)
```
GET /api/v1/auth/google/callback?code=AUTHORIZATION_CODE&state=STATE_TOKEN
```

**Response:** Redirects with tokens in URL parameters

---

### Hybrid Authentication (Social + Password)

#### 1. Set Password for Social User
```http
POST /api/v1/auth/hybrid/set-password
Content-Type: application/json

{
  "email": "socialuser@example.com",
  "password": "newpassword123"
}
```

**Response:**
```json
{
  "message": "Password set successfully. You can now login with email and password.",
  "user": {
    "_id": "507f1f77bcf86cd799439012",
    "email": "socialuser@example.com",
    "provider": "google",
    "roles": ["learner"]
  }
}
```

#### 2. Convert Social to Local User
```http
POST /api/v1/auth/hybrid/convert-to-local
Content-Type: application/json

{
  "email": "socialuser@example.com",
  "password": "newpassword123"
}
```

**Response:**
```json
{
  "message": "Account converted to local authentication successfully.",
  "user": {
    "_id": "507f1f77bcf86cd799439012",
    "email": "socialuser@example.com",
    "provider": "local",
    "roles": ["learner"]
  }
}
```

#### 3. Check Password Setup Capability
```http
GET /api/v1/auth/hybrid/can-set-password/socialuser@example.com
```

**Response:**
```json
{
  "can_set_password": true,
  "user": {
    "email": "socialuser@example.com",
    "provider": "google",
    "name": "Social User"
  }
}
```

---

### Token Management

#### 1. Refresh Access Token (Form)
```http
POST /api/v1/auth/refresh
Content-Type: application/x-www-form-urlencoded

refresh_token=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
```

#### 2. Refresh Access Token (JSON)
```http
POST /api/v1/auth/refresh-json
Content-Type: application/json

{
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

**Response:**
```json
{
  "access_token": "new_access_token_here",
  "refresh_token": "new_refresh_token_here",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "_id": "507f1f77bcf86cd799439011",
    "email": "user@example.com",
    "roles": ["learner"]
  }
}
```

#### 3. Revoke Tokens
```http
POST /api/v1/auth/revoke
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "message": "All tokens revoked successfully"
}
```

#### 4. Get Token Information
```http
GET /api/v1/auth/token-info
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "user_id": "507f1f77bcf86cd799439011",
  "email": "user@example.com",
  "is_admin": false,
  "token_type": "access",
  "expires_at": "2024-01-15T10:30:00",
  "issued_at": "2024-01-15T10:00:00",
  "seconds_remaining": 1500
}
```

---

### User Management

#### 1. Get Current User
```http
GET /api/v1/auth/me
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "_id": "507f1f77bcf86cd799439011",
  "email": "user@example.com",
  "username": "johndoe",
  "name": "John Doe",
  "roles": ["learner"],
  "provider": "local",
  "is_active": true,
  "last_login": "2024-01-15T09:45:00",
  "created_at": "2024-01-01T00:00:00"
}
```

#### 2. Logout
```http
POST /api/v1/auth/logout
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "message": "Successfully logged out. Please discard your tokens."
}
```

#### 3. Get User Profile
```http
GET /api/v1/auth/local/profile
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "email": "user@example.com",
  "username": "johndoe",
  "name": "John Doe",
  "provider": "local",
  "roles": ["learner"],
  "is_active": true,
  "email_verified": false,
  "created_at": "2024-01-01T00:00:00",
  "last_login": "2024-01-15T09:45:00"
}
```

#### 4. Update User Profile
```http
PUT /api/v1/auth/local/profile
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "John Updated",
  "username": "johnupdated"
}
```

**Response:**
```json
{
  "message": "Profile updated successfully",
  "user": {
    "_id": "507f1f77bcf86cd799439011",
    "email": "user@example.com",
    "username": "johnupdated",
    "name": "John Updated",
    "roles": ["learner"]
  }
}
```

---

### Utility Endpoints

#### 1. Check Authentication Status
```http
GET /api/v1/auth/status
```

**Response:**
```json
{
  "authentication_enabled": true,
  "message": "Authentication is enabled"
}
```

#### 2. Get Available Providers
```http
GET /api/v1/auth/providers
```

**Response:**
```json
{
  "authentication_enabled": true,
  "providers": {
    "local": {
      "enabled": true,
      "features": ["login", "register", "password_reset"]
    },
    "hybrid": {
      "enabled": true,
      "features": ["login", "set_password", "convert_to_local"]
    },
    "google": {
      "enabled": true,
      "features": ["login"]
    }
  }
}
```

#### 3. Check Username Availability
```http
POST /api/v1/auth/local/check-username
Content-Type: application/json

{
  "username": "johndoe"
}
```

**Response:**
```json
{
  "available": false
}
```

#### 4. Check Email Availability
```http
POST /api/v1/auth/local/check-email
Content-Type: application/json

{
  "email": "user@example.com"
}
```

**Response:**
```json
{
  "available": false
}
```

## 🔧 Integration Examples

### Frontend Integration (React Example)

#### 1. Authentication Hook
```javascript
// hooks/useAuth.js
import { useState, useEffect } from 'react';

export const useAuth = () => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkAuthStatus();
  }, []);

  const checkAuthStatus = async () => {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        setLoading(false);
        return;
      }

      const response = await fetch('/api/v1/auth/me', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (response.ok) {
        const userData = await response.json();
        setUser(userData);
      } else {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
      }
    } catch (error) {
      console.error('Auth check failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password) => {
    try {
      const response = await fetch('/api/v1/auth/local/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ username, password }),
      });

      if (response.ok) {
        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        setUser(data.user);
        return { success: true, data };
      } else {
        const error = await response.json();
        return { success: false, error: error.detail };
      }
    } catch (error) {
      return { success: false, error: 'Network error' };
    }
  };

  const logout = async () => {
    try {
      const token = localStorage.getItem('access_token');
      if (token) {
        await fetch('/api/v1/auth/revoke', {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
      }
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
    }
  };

  return { user, loading, login, logout, checkAuthStatus };
};
```

#### 2. Protected Route Component
```javascript
// components/ProtectedRoute.js
import { useAuth } from '../hooks/useAuth';
import { Navigate } from 'react-router-dom';

const ProtectedRoute = ({ children, requiredRoles = [] }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return <div>Loading...</div>;
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (requiredRoles.length > 0) {
    const hasRequiredRole = requiredRoles.some(role => 
      user.roles.includes(role)
    );
    
    if (!hasRequiredRole && !user.is_admin) {
      return <Navigate to="/unauthorized" replace />;
    }
  }

  return children;
};

export default ProtectedRoute;
```

#### 3. API Client with Auto Token Refresh
```javascript
// utils/apiClient.js
class ApiClient {
  constructor() {
    this.baseURL = '/api/v1';
  }

  async request(endpoint, options = {}) {
    let token = localStorage.getItem('access_token');
    
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    try {
      const response = await fetch(`${this.baseURL}${endpoint}`, config);
      
      // Token expired, try to refresh
      if (response.status === 401 && token) {
        const newToken = await this.refreshToken();
        if (newToken) {
          config.headers.Authorization = `Bearer ${newToken}`;
          return await fetch(`${this.baseURL}${endpoint}`, config);
        }
      }

      return response;
    } catch (error) {
      throw new Error(`API request failed: ${error.message}`);
    }
  }

  async refreshToken() {
    try {
      const refreshToken = localStorage.getItem('refresh_token');
      if (!refreshToken) {
        throw new Error('No refresh token available');
      }

      const response = await fetch(`${this.baseURL}/auth/refresh-json`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      if (response.ok) {
        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        return data.access_token;
      } else {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
        return null;
      }
    } catch (error) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/login';
      return null;
    }
  }

  // Convenience methods
  async get(endpoint) {
    return this.request(endpoint);
  }

  async post(endpoint, data) {
    return this.request(endpoint, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async put(endpoint, data) {
    return this.request(endpoint, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async delete(endpoint) {
    return this.request(endpoint, {
      method: 'DELETE',
    });
  }
}

export const apiClient = new ApiClient();
```

### Backend Integration (Python Example)

#### 1. Using Authentication Dependencies
```python
from fastapi import Depends, HTTPException, status
from auth.dependencies import get_current_user, get_current_admin_user, require_roles

# Basic protected route
@app.get("/protected-data")
async def get_protected_data(current_user: dict = Depends(get_current_user)):
    return {
        "message": "This is protected data",
        "user": current_user
    }

# Admin-only route
@app.get("/admin/data")
async def get_admin_data(current_user: dict = Depends(get_current_admin_user)):
    return {
        "message": "Admin data",
        "user": current_user
    }

# Role-based access
@app.get("/instructor/courses")
async def get_instructor_courses(
    current_user: dict = Depends(require_roles(["instructor", "admin"]))
):
    return {
        "message": "Instructor courses",
        "user": current_user
    }
```

#### 2. Custom Role Requirements
```python
from auth.dependencies import require_roles

# Require specific roles
instructor_access = require_roles(["instructor"])
moderator_access = require_roles(["moderator"])
admin_access = require_roles(["admin"])

# Multiple roles with AND logic
strict_moderator = require_roles(["moderator"], require_all=True)

# Allow admin override
content_management = require_roles(["instructor", "moderator"], allow_admin_override=True)
```

## 🛠 Development Details

### Core Components Structure

```mermaid
graph TD
    A[auth/] --> B[models.py - User models]
    A --> C[service.py - Business logic]
    A --> D[dependencies.py - FastAPI deps]
    A --> E[roles.py - RBAC logic]
    A --> F[audit.py - Audit logging]
    A --> G[config.py - Configuration]
    
    H[routers/] --> I[auth.py - API routes]
    
    J[services/] --> K[Auth services]
    
    B --> L[UserModel class]
    C --> M[AuthService class]
    D --> N[get_current_user]
    E --> O[Role utilities]
    F --> P[AuditService]
```

### Database Schema

#### Users Collection
```javascript
{
  "_id": ObjectId("507f1f77bcf86cd799439011"),
  "email": "user@example.com",
  "username": "johndoe",
  "password_hash": "$2b$12$...",
  "provider": "local",
  "provider_id": "",
  "name": "John Doe",
  "roles": ["learner"],
  "is_active": true,
  "is_admin": false,
  "email_verified": false,
  "last_login": ISODate("2024-01-15T10:00:00Z"),
  "created_at": ISODate("2024-01-01T00:00:00Z"),
  "updated_at": ISODate("2024-01-15T10:00:00Z")
}
```

#### Audit Logs Collection
```javascript
{
  "_id": ObjectId("507f1f77bcf86cd799439012"),
  "event_type": "login_success",
  "user_id": ObjectId("507f1f77bcf86cd799439011"),
  "email": "user@example.com",
  "ip_address": "192.168.1.100",
  "user_agent": "Mozilla/5.0...",
  "details": {
    "provider": "local",
    "method": "local"
  },
  "success": true,
  "resource": "auth",
  "timestamp": ISODate("2024-01-15T10:00:00Z")
}
```

### Key Implementation Details

#### 1. Password Hashing
```python
# auth/service.py
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)
```

#### 2. JWT Token Generation
```python
def create_access_token(self, user_data: Dict[str, Any]) -> str:
    expires_delta = timedelta(minutes=self.access_token_expire_minutes)
    expire = datetime.utcnow() + expires_delta
    
    to_encode = {
        "sub": str(user_data["_id"]),
        "email": user_data.get("email", ""),
        "name": user_data.get("name", ""),
        "is_admin": user_data.get("is_admin", False),
        "roles": user_data.get("roles", []),
        "token_type": "access",
        "iat": datetime.utcnow(),
        "exp": expire
    }
    
    return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
```

#### 3. Role Management
```python
# auth/roles.py
def has_required_roles(
    user_doc: Dict[str, Any],
    required_roles: Sequence[str],
    *,
    require_all: bool = False,
    allow_admin_override: bool = True,
) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))
    
    if not required:
        return True
    
    if allow_admin_override and "admin" in roles:
        return True
    
    if require_all:
        return required.issubset(roles)
    
    return bool(roles.intersection(required))
```

#### 4. Audit Logging
```python
# auth/audit.py
class AuditService:
    def log_event(
        self,
        event_type: str,
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True,
        resource: Optional[str] = None
    ) -> str:
        audit_event = {
            "event_type": event_type,
            "timestamp": datetime.utcnow(),
            "user_id": ObjectId(user_id) if user_id else None,
            "email": email,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "details": details or {},
            "success": success,
            "resource": resource
        }
        
        return self.audit_collection.insert_one(audit_event)
```

## 🔒 Security Features

### 1. Password Security
- BCrypt hashing with salt
- Minimum 8-character requirement
- Secure password reset flow

### 2. Token Security
- JWT with HS256 algorithm
- Short-lived access tokens (30 minutes)
- Long-lived refresh tokens (7 days)
- Token revocation support
- Automatic token refresh

### 3. Rate Limiting & Monitoring
- Failed login attempt tracking
- IP-based suspicious activity detection
- Comprehensive audit logging
- Security event monitoring

### 4. Input Validation
```python
# Pydantic models for request validation
class LocalRegisterRequest(BaseModel):
    email: str
    username: str
    password: str
    name: Optional[str] = None

    @validator('email')
    def email_valid(cls, v):
        if not validate_email(v):
            raise ValueError('Invalid email format')
        return v

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v
```

## 📊 Audit Events

### Event Types
- `login_success` - Successful authentication
- `login_failed` - Failed login attempt
- `logout` - User logout
- `register` - New user registration
- `password_change` - Password modification
- `password_reset_request` - Password reset initiated
- `password_reset_complete` - Password reset completed
- `token_refresh` - Access token refreshed
- `token_revoked` - Tokens revoked
- `profile_update` - User profile updated
- `role_change` - User roles modified

### Audit Query Examples
```python
# Get failed logins for a user
failed_logins = audit_service.get_user_events(
    user_id="507f1f77bcf86cd799439011",
    event_types=[AuditEventTypes.LOGIN_FAILED]
)

# Get recent security events
recent_events = audit_service.get_recent_events(hours=24, limit=1000)
```

## 🐛 Error Handling

### Common Error Responses

#### 401 Unauthorized
```json
{
  "detail": "Invalid authentication credentials"
}
```

#### 403 Forbidden
```json
{
  "detail": "Not enough permissions"
}
```

#### 400 Bad Request
```json
{
  "detail": "Invalid email format"
}
```

#### 409 Conflict
```json
{
  "detail": "User with this email already exists"
}
```

## 🚀 Installation & Setup

### 1. Environment Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration
```env
# .env file
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner

JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
JWT_EXPIRE_MINUTES=30
JWT_REFRESH_EXPIRE_DAYS=7

GOOGLE_OAUTH_CLIENT_ID=your-google-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-google-client-secret
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback

AUTH_ENABLED=true
RBAC_ENABLED=true
DEFAULT_USER_ROLE=learner
```

### 3. Run the Application
```bash
# Development
uvicorn server:app --reload --host 0.0.0.0 --port 8000

# Production
uvicorn server:app --host 0.0.0.0 --port 8000
```

### 4. Access API Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🐛 Troubleshooting

### Common Issues

1. **MongoDB Connection**
   ```bash
   # Start MongoDB
   mongod
   ```

2. **JWT Errors**
   - Ensure `JWT_SECRET_KEY` is set
   - Check token expiration settings

3. **OAuth Configuration**
   - Verify Google OAuth credentials
   - Ensure redirect URIs match exactly

4. **Import Errors**
   - Check virtual environment activation
   - Verify all dependencies installed

### Debug Mode
Enable detailed logging by setting:
```env
LOG_LEVEL=DEBUG
```

---

This comprehensive authentication system provides enterprise-grade security with flexible integration options for both frontend and backend applications. The modular architecture allows for easy extension and customization while maintaining robust security practices.