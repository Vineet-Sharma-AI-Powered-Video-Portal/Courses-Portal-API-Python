# API Key Management System - Course Scanner API

## 📋 Overview

This implementation adds a comprehensive API key management system to the existing Course Scanner API, allowing both user authentication (JWT tokens from social/local login) and API key authentication for programmatic access.

## 🏗️ Architecture

### System Architecture
```mermaid
graph TB
    subgraph "Authentication Layer"
        A[Client Request] --> B{Auth Method?}
        B -->|API Key| C[API Key Validator]
        B -->|JWT Token| D[JWT Validator]
        C --> E[Database Lookup]
        D --> F[Token Decryption]
        E --> G[User Object + API Key Metadata]
        F --> H[User Object]
        G --> I[Authorization Middleware]
        H --> I
    end
    
    subgraph "API Layer"
        I --> J{Role Check}
        J -->|Authorized| K[Route Handler]
        J -->|Unauthorized| L[403 Forbidden]
        K --> M[API Response]
    end
    
    subgraph "Audit Layer"
        K --> N[Log API Usage]
        N --> O[API Audit Collection]
        M --> P[Log Response]
        P --> O
    end
    
    style A fill:#e1f5fe
    style C fill:#f3e5f5
    style D fill:#f1f8e9
    style G fill:#fff3e0
    style H fill:#fff3e0
    style K fill:#e8f5e8
    style O fill:#fce4ec
```

### Database Schema
```mermaid
erDiagram
    users ||--o{ api_keys : "owns"
    api_keys ||--o{ api_audit_logs : "generates"
    
    users {
        ObjectId _id PK
        string email
        string name
        string provider
        array roles
        boolean is_active
        boolean is_admin
        datetime created_at
        datetime updated_at
    }
    
    api_keys {
        ObjectId _id PK
        ObjectId user_id FK
        string name
        string key_prefix
        string key_hash
        string description
        array permissions
        integer rate_limit
        boolean is_active
        datetime created_at
        datetime updated_at
        datetime last_used_at
        datetime expires_at
        integer usage_count
    }
    
    api_audit_logs {
        ObjectId _id PK
        ObjectId api_key_id FK
        ObjectId user_id FK
        string action
        string endpoint
        string method
        string ip_address
        string user_agent
        object request_data
        integer response_status
        integer response_time_ms
        string error_message
        datetime timestamp
        object metadata
    }
```

## 🔐 Authentication Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API Gateway
    participant V as Validator
    participant DB as Database
    participant S as Service
    
    C->>A: Request with Authorization Header
    A->>V: Extract Credentials
    
    alt API Key Authentication
        V->>DB: Validate API Key (Hash)
        DB-->>V: API Key Document
        V->>DB: Get User by ID
        DB-->>V: User Document
        V->>DB: Increment Usage Counter
        V->>S: Attach API Key Metadata
    else JWT Authentication
        V->>V: Decode & Verify JWT
        V->>DB: Get User by ID
        DB-->>V: User Document
    end
    
    V->>S: Return User Object
    S->>A: Process Request
    A->>C: Return Response
    
    Note over V,DB: Log to Audit Collection
```

## 📊 API Key Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Created: POST /api-keys
    Created --> Active: is_active=true
    Active --> Revoked: POST /revoke
    Active --> Expired: expires_at < now()
    Revoked --> [*]: DELETE /api-keys
    Expired --> [*]: DELETE /api-keys
    
    state Active {
        [*] --> InUse
        InUse --> Idle: Request Complete
        Idle --> InUse: New Request
    }
    
    note right of Created
        API key shown only once
        Stored as hash in DB
        Prefix stored for lookup
    end note
    
    note right of Active
        Rate limiting applied
        Usage tracking enabled
        Audit logging active
    end note
```

## 🚀 Quick Start

### 1. Prerequisites
```bash
# Required Python packages
fastapi==0.104.1
pymongo==4.5.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
pydantic==2.5.0
```

### 2. Environment Setup
```bash
# .env file
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner
JWT_SECRET_KEY=your-secret-key-change-in-production
JWT_EXPIRE_MINUTES=30
JWT_REFRESH_EXPIRE_DAYS=7
AUTH_ENABLED=true
```

### 3. Database Index Setup
```python
python scripts/create_api_indexes.py
```

### 4. Running the Application
```bash
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

## 📝 API Endpoints

### Authentication Methods Comparison

| Method | Header Format | Use Case | Security |
|--------|--------------|----------|----------|
| **API Key** | `Authorization: Bearer kplabs_64hex` | Automated scripts, services | Medium-High |
| **JWT Token** | `Authorization: Bearer eyJ0eXAiOi...` | Web/Mobile apps | High |
| **Local Login** | `POST /auth/local/login` | User sessions | High |
| **Social Login** | OAuth redirect | Social integration | High |

### User API Key Management

| Endpoint | Method | Description | Auth Required |
|----------|--------|-------------|---------------|
| `/api/v1/api-keys` | POST | Create new API key | JWT |
| `/api/v1/api-keys` | GET | List user's API keys | JWT/API Key |
| `/api/v1/api-keys/{id}` | GET | Get API key details | JWT/API Key |
| `/api/v1/api-keys/{id}` | PUT | Update API key | JWT |
| `/api/v1/api-keys/{id}/revoke` | POST | Revoke API key | JWT |
| `/api/v1/api-keys/{id}` | DELETE | Delete API key | JWT |
| `/api/v1/api-keys/{id}/usage` | GET | Get usage statistics | JWT/API Key |
| `/api/v1/api-keys/{id}/audit` | GET | Get audit logs | JWT/API Key |
| `/api/v1/api-keys/stats/me` | GET | Get personal stats | JWT/API Key |

### Admin API Key Management

| Endpoint | Method | Description | Auth Required |
|----------|--------|-------------|---------------|
| `/api/v1/admin/api-keys` | GET | List all API keys | Admin JWT |
| `/api/v1/admin/api-keys/{user_id}` | POST | Create API key for user | Admin JWT |
| `/api/v1/admin/api-keys/{id}/revoke` | POST | Revoke any API key | Admin JWT |
| `/api/v1/admin/api-keys/stats` | GET | System-wide stats | Admin JWT |
| `/api/v1/admin/api-audit` | GET | View audit logs | Admin JWT |
| `/api/v1/admin/api-usage/stats` | GET | Usage analytics | Admin JWT |
| `/api/v1/admin/api-audit/cleanup` | POST | Clean old logs | Admin JWT |

## 🔧 Usage Examples

### 1. Creating an API Key
```bash
# Using JWT token (user auth)
curl -X POST http://localhost:8000/api/v1/api-keys \
  -H "Authorization: Bearer eyJ0eXAiOi..." \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production Script",
    "description": "For nightly data sync",
    "permissions": ["read:courses", "read:contents"],
    "rate_limit": 100,
    "validity_days": 90
  }'
```

**Response:**
```json
{
  "message": "API key created successfully. Save this key now as it won't be shown again.",
  "api_key": {
    "_id": "651a1b2c3d4e5f6789012345",
    "name": "Production Script",
    "api_key": "1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
    "api_key_full": "kplabs_1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
    "key_prefix": "12345678",
    "rate_limit": 100,
    "expires_at": "2024-03-15T10:30:00Z"
  },
  "warning": "Store this API key securely. You won't be able to retrieve it again."
}
```

### 2. Using an API Key
```bash
# Using full API key with prefix
curl -X GET http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer kplabs_1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"

# Using raw API key (without prefix)
curl -X GET http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer 1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
```

### 3. Using JWT Token (Existing Auth)
```bash
# Local login to get JWT token
curl -X POST http://localhost:8000/api/v1/auth/local/login \
  -H "Content-Type: application/json" \
  -d '{"username": "user@example.com", "password": "password123"}'

# Use JWT token for API calls
curl -X GET http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
```

## 🛡️ Security Features

### API Key Security
```mermaid
graph LR
    A[Generate Random 256-bit Key] --> B[Hash with SHA-256]
    B --> C[Store Hash in DB]
    C --> D[Return Key to User Once]
    D --> E[Validate: Hash(Input) == Stored Hash]
    E --> F[Access Granted]
    
    style A fill:#e1f5fe
    style C fill:#f1f8e9
    style E fill:#fff3e0
    style F fill:#e8f5e8
```

### Rate Limiting Architecture
```mermaid
graph TB
    subgraph "Rate Limiter"
        A[Request] --> B{API Key Valid?}
        B -->|Yes| C[Check Rate Limit]
        B -->|No| D[401 Unauthorized]
        C -->|Under Limit| E[Process Request]
        C -->|Over Limit| F[429 Too Many Requests]
        E --> G[Increment Counter]
        G --> H[Log Usage]
    end
    
    subgraph "Redis Cache"
        I[API Key:counter]
        J[API Key:window_start]
    end
    
    C --> I
    C --> J
    G --> I
    
    style A fill:#e1f5fe
    style E fill:#e8f5e8
    style F fill:#ffebee
    style I fill:#f3e5f5
```

## 📈 Monitoring & Auditing

### Audit Log Structure
```json
{
  "api_key_id": "651a1b2c3d4e5f6789012345",
  "user_id": "691c7c20cd9a938e4f8b1592",
  "action": "api_request",
  "endpoint": "/api/v1/courses",
  "method": "GET",
  "ip_address": "192.168.1.100",
  "user_agent": "Python/3.11 requests/2.31.0",
  "response_time_ms": 125,
  "timestamp": "2024-01-15T10:30:45.123Z",
  "metadata": {
    "query_params": {"limit": "10"},
    "path_params": {}
  }
}
```

### Usage Statistics Example
```bash
curl -X GET http://localhost:8000/api/v1/api-keys/stats/me \
  -H "Authorization: Bearer <jwt_or_api_key>"
```

**Response:**
```json
{
  "total_keys": 3,
  "active_keys": 2,
  "expired_keys": 1,
  "recently_used_keys": 1,
  "top_keys": [
    {
      "_id": "651a1b2c3d4e5f6789012345",
      "name": "Production Script",
      "usage_count": 1500,
      "last_used_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

## 🔄 Migration Guide

### For Existing Users
1. **No breaking changes** - All existing JWT authentication continues to work
2. **Optional upgrade** - API keys can be used alongside existing auth
3. **Gradual adoption** - Users can generate API keys as needed

### Database Migration
```bash
# 1. Create indexes (recommended for performance)
python scripts/create_api_indexes.py

# 2. Optional: Seed sample data for testing
python scripts/seed_api_keys.py
```

### Code Integration
```python
# Before: Only JWT authentication
from auth.dependencies import get_current_user

# After: Supports both JWT and API keys automatically
# No code changes needed in existing routes!
from auth.dependencies import get_current_user  # Same import, enhanced functionality

@router.get("/courses")
async def get_courses(
    current_user: dict = Depends(get_current_user)  # Works with both!
):
    return await course_service.get_all()
```

## 🧪 Testing

### Test API Key Creation
```python
import requests

# 1. Get JWT token
login_response = requests.post(
    "http://localhost:8000/api/v1/auth/local/login",
    json={"username": "test@example.com", "password": "password123"}
)
jwt_token = login_response.json()["access_token"]

# 2. Create API key
api_key_response = requests.post(
    "http://localhost:8000/api/v1/api-keys",
    headers={"Authorization": f"Bearer {jwt_token}"},
    json={
        "name": "Test Key",
        "description": "For testing",
        "permissions": ["read:courses"],
        "rate_limit": 100
    }
)

api_key = api_key_response.json()["api_key"]["api_key_full"]

# 3. Use API key
courses_response = requests.get(
    "http://localhost:8000/api/v1/courses",
    headers={"Authorization": f"Bearer {api_key}"}
)
```

### Load Testing with API Keys
```python
import asyncio
from datetime import datetime

async def test_rate_limit(api_key, endpoint, requests_per_second=10):
    """Test API key rate limiting"""
    headers = {"Authorization": f"Bearer {api_key}"}
    successes = 0
    failures = 0
    
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(100):  # 100 requests
            task = asyncio.create_task(
                session.get(f"http://localhost:8000{endpoint}", headers=headers)
            )
            tasks.append(task)
            await asyncio.sleep(1/requests_per_second)  # Control rate
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        for response in responses:
            if isinstance(response, Exception) or response.status != 200:
                failures += 1
            else:
                successes += 1
    
    return successes, failures
```

## 🚨 Troubleshooting

### Common Issues

1. **API Key Not Working**
   ```
   Error: 401 Unauthorized - "Invalid API key"
   
   Solutions:
   - Check if API key starts with 'kplabs_' (required for prefixed format)
   - Verify API key is 64 characters after prefix
   - Ensure API key is active and not expired
   - Check database connection
   ```

2. **Rate Limiting Issues**
   ```
   Error: 429 Too Many Requests
   
   Solutions:
   - Check current rate_limit for the API key
   - Implement exponential backoff in client
   - Request higher rate limit if needed
   ```

3. **Permission Denied**
   ```
   Error: 403 Forbidden - "Insufficient permissions"
   
   Solutions:
   - Check API key permissions array
   - Ensure required permissions are included
   - Contact admin for permission updates
   ```

### Debug Mode
```python
# Enable detailed logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Check authentication flow
from auth.dependencies import get_current_user
from fastapi.testclient import TestClient

# Test with different auth methods
test_cases = [
    ("Valid JWT", "Bearer eyJ0eXAiOi..."),
    ("Valid API Key", "Bearer kplabs_1234..."),
    ("Invalid", "Bearer invalid"),
    ("Missing", None)
]
```

## 📚 Best Practices

### For API Key Users
1. **Store securely** - Use environment variables or secret management
2. **Rotate regularly** - Set expiration dates and create new keys periodically
3. **Limit permissions** - Use principle of least privilege
4. **Monitor usage** - Regularly check audit logs for anomalies
5. **Revoke unused keys** - Delete keys that are no longer needed

### For Administrators
1. **Enable auditing** - Keep audit logs for security compliance
2. **Set policies** - Define rate limits and permission templates
3. **Regular reviews** - Audit API key usage quarterly
4. **Clean up logs** - Implement automated log rotation
5. **Monitor anomalies** - Set up alerts for unusual patterns

## 🔮 Future Enhancements

### Planned Features
```mermaid
gantt
    title API Key Management Roadmap
    dateFormat  YYYY-MM-DD
    section Phase 1
    Core Implementation     :done, 2024-01-01, 30d
    Audit System            :done, 2024-01-15, 30d
    
    section Phase 2
    Rate Limiting           :active, 2024-02-01, 30d
    Webhook Integration     :2024-02-15, 45d
    
    section Phase 3
    Key Groups & Policies   :2024-03-15, 45d
    Advanced Analytics      :2024-04-01, 45d
    
    section Phase 4
    OAuth2 Integration      :2024-05-15, 60d
    Machine Learning AI     :2024-06-01, 90d
```

### Feature Requests
- [ ] Webhook notifications for key events
- [ ] Key groups and inheritance
- [ ] Geographic rate limiting
- [ ] Machine learning anomaly detection
- [ ] OAuth2 client credentials flow
- [ ] Key versioning and rollback

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

### Development Setup
```bash
# Clone repository
git clone https://github.com/yourorg/course-scanner-api.git
cd course-scanner-api

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run tests
pytest tests/ -v

# Run with coverage
pytest --cov=app tests/
```

## 📄 License

MIT License - See LICENSE file for details.