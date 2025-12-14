# Course Video Portal API

A FastAPI-based REST API for managing course videos, content, and section assets with MongoDB, featuring hybrid authentication, API key management, role-based access control, and comprehensive user engagement features.

## 🚀 Features

- **Course Content Management**: Full CRUD operations for courses, content, and assets with bulk operations
- **Hybrid Authentication**: JWT-based auth with both Google OAuth and Local email/password login
- **API Key Management**: Secure API key generation, validation, and management with rate limiting
- **Authentication & Authorization**: JWT-based auth with Google OAuth and role-based access control
- **User Engagement**: Continue watching progress, bookmarks, and user preferences
- **Search & Discovery**: Advanced search across transcripts and multiple fields
- **ETag Support**: Optimistic concurrency control for atomic updates
- **Health Monitoring**: Comprehensive system and application health checks
- **Device Detection**: Cross-device progress synchronization
- **Admin Dashboard**: User management and platform analytics
- **OpenAPI Documentation**: Complete API specification with interactive documentation

## 🏗️ System Architecture

### Full Stack Architecture
```mermaid
graph TB
    subgraph "Frontend - React"
        UI[UI Components]
        STATE[State Management]
        HOOKS[Custom Hooks]
        ROUTER[React Router]
    end
    
    subgraph "Backend - FastAPI"
        API[API Routes]
        AUTH[Authentication]
        API_KEY[API Key Management]
        SERVICE[Business Logic]
        DB[(MongoDB)]
    end
    
    subgraph "Integration Layer"
        HTTP[HTTP Client]
        CACHE[React Query]
        FORMIK[Form Management]
    end
    
    subgraph "Authentication Providers"
        GOOGLE[Google OAuth]
        LOCAL[Local Auth]
        HYBRID[Hybrid Login System]
        API_KEY_AUTH[API Key Auth]
    end
    
    UI --> STATE
    STATE --> HOOKS
    HOOKS --> HTTP
    HTTP --> API
    API --> AUTH
    API --> API_KEY
    AUTH --> HYBRID
    HYBRID --> GOOGLE
    HYBRID --> LOCAL
    AUTH --> SERVICE
    API_KEY --> SERVICE
    SERVICE --> DB
    
    ROUTER --> UI
    FORMIK --> UI
    CACHE --> STATE
    
    style UI fill:#e3f2fd
    style API fill:#f3e5f5
    style HTTP fill:#e8f5e8
    style HYBRID fill:#fff3e0
    style API_KEY fill:#fce4ec
```

### Database Schema Overview
```mermaid
erDiagram
    USERS ||--o{ CONTINUE_WATCHING : has
    USERS ||--o{ SECTION_BOOKMARKS : creates
    USERS ||--o{ API_KEYS : generates
    COURSES ||--o{ COURSE_CONTENTS : contains
    COURSES ||--o{ COURSE_SECTION_ASSETS : has
    COURSES ||--o{ CONTINUE_WATCHING : referenced_in
    COURSE_CONTENTS ||--o{ CONTINUE_WATCHING : watched_as
    COURSE_CONTENTS ||--o{ SECTION_BOOKMARKS : bookmarked_in
    
    USERS {
        string _id PK
        string email
        string username
        string password_hash
        string name
        string provider
        array roles
        boolean is_active
        boolean is_admin
        datetime created_at
        datetime updated_at
    }
    
    API_KEYS {
        string _id PK
        string userId FK
        string keyName
        string apiKey
        string keyHash
        array scopes
        number rateLimit
        string lastUsedFrom
        datetime lastUsedAt
        datetime expiresAt
        boolean isActive
        datetime created_at
    }
    
    COURSES {
        string _id PK
        string key
        string title
        string folderName
        number sizeBytes
        string courseDescription
        number sectionCount
        number totalVideos
        boolean isYouTube
        datetime created_at
        datetime updated_at
    }
    
    COURSE_CONTENTS {
        string _id PK
        string courseId FK
        string courseTitle
        string title
        string section
        string videoFilename
        number fileSizeBytes
        string lessonTranscript
        number lessonCount
        boolean isYouTube
        datetime created_at
        datetime updated_at
    }
    
    CONTINUE_WATCHING {
        string _id PK
        string userId FK
        string courseId FK
        string sectionId FK
        string contentId FK
        number currentTime
        number duration
        number progressPercentage
        boolean completed
        json deviceInfo
        datetime lastWatchedAt
        datetime created_at
        datetime updated_at
    }
    
    SECTION_BOOKMARKS {
        string _id PK
        string userId FK
        string courseId FK
        string sectionId FK
        string contentId FK
        string title
        string notes
        array tags
        number position
        boolean isActive
        datetime created_at
        datetime updated_at
    }
```

### Course Content Management System Architecture
```mermaid
graph TB
    CLIENT[Client Frontend] --> ROUTER[FastAPI Router]
    ROUTER --> AUTH[Authentication Middleware]
    ROUTER --> API_KEY_MW[API Key Middleware]
    AUTH --> SERVICE[CourseContentService]
    API_KEY_MW --> SERVICE
    SERVICE --> DB[(MongoDB)]
    
    ROUTER --> VALIDATION[Input Validation]
    ROUTER --> ETAG[ETag Handler]
    SERVICE --> CACHE[ETag Cache]
    SERVICE --> SEARCH[Search Engine]
    
    subgraph "Course Content Features"
        CRUD[CRUD Operations]
        BULK[Bulk Operations]
        SEARCH_F[Advanced Search]
        PROJECTION[Field Projection]
    end
    
    subgraph "Admin Features"
        ADMIN[Admin Panel] --> ROUTER
        BULK_UPLOAD[Bulk Upload] --> SERVICE
        AUDIT[Audit Logger] --> SERVICE
        USER_MGMT[User Management] --> SERVICE
        API_KEY_MGMT[API Key Management] --> SERVICE
    end
    
    SERVICE --> CRUD
    SERVICE --> BULK
    SERVICE --> SEARCH_F
    SERVICE --> PROJECTION
    
    style ROUTER fill:#e1f5fe
    style SERVICE fill:#f3e5f5
    style DB fill:#e8f5e8
    style CRUD fill:#fff3e0
    style API_KEY_MW fill:#fce4ec
```

## 📁 Project Structure

```
.
├── auth/                    # Authentication & Authorization
│   ├── config.py           # Auth configuration and environment settings
│   ├── dependencies.py     # FastAPI dependencies for auth
│   ├── models.py           # User and token data models
│   ├── roles.py            # Role-based access control utilities
│   ├── service.py          # Authentication business logic
│   └── hybrid_auth.py      # Hybrid login system
├── api_keys/               # API Key Management
│   ├── models.py           # API key data models
│   ├── service.py          # API key generation and validation
│   ├── middleware.py       # API key authentication middleware
│   ├── dependencies.py     # API key dependencies
│   └── router.py           # API key management endpoints
├── db/
│   └── conn.py             # MongoDB connection management
├── models/                 # Data models
│   ├── continue_watching.py
│   ├── course.py
│   ├── course_content.py
│   ├── course_section_assets.py
│   └── section_bookmark.py
├── routers/                # API route handlers
│   ├── admin.py           # Admin-only endpoints
│   ├── auth.py            # Authentication routes (hybrid)
│   ├── continue_watching.py
│   ├── course_contents.py  # Course content management
│   ├── course_section_assets.py
│   ├── courses.py
│   ├── health.py
│   └── section_bookmarks.py
├── services/              # Business logic layer
│   ├── continue_watching_service.py
│   ├── course_content_service.py  # Course content service
│   ├── course_section_assets_service.py
│   ├── course_service.py
│   ├── health_service.py
│   └── section_bookmark_service.py
├── social_auth/           # Social authentication
│   └── service.py         # OpenID/OAuth providers
├── utils/                 # Utility functions
│   ├── device_detection.py
│   ├── etag.py
│   ├── system_info.py
│   └── validation.py
├── server.py              # FastAPI application entry point
├── requirements.txt       # Python dependencies
├── docker-compose.yml    # Docker development setup
└── .env                  # Environment configuration
```

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.9+
- MongoDB 4.4+
- Docker & Docker Compose (optional)
- Node.js 16+ (for frontend)

### Local Development

1. **Clone and setup environment**
```bash
git clone <repository-url>
cd course-video-portal-api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Run the application**
```bash
python server.py
```

### Frontend Setup
```bash
# Create React app (if separate frontend)
npx create-react-app course-content-frontend
cd course-content-frontend

# Install dependencies
npm install axios react-query react-router-dom formik yup
npm install @mui/material @emotion/react @emotion/styled
npm install @mui/icons-material
```

### Docker Development
```bash
docker-compose up --build
```

### Full Stack Running
```bash
# Terminal 1 - Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn server:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm start
```

## ⚙️ Configuration

### Environment Variables (.env)
```env
# Database
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
JWT_EXPIRE_MINUTES=30
JWT_REFRESH_EXPIRE_DAYS=7

# API Key Configuration
API_KEY_ENABLED=true
API_KEY_DEFAULT_RATE_LIMIT=100
API_KEY_EXPIRY_DAYS=90
API_KEY_HASH_ALGORITHM=sha256
API_KEY_PREFIX=cvp_

# Authentication
AUTH_ENABLED=true
GOOGLE_OAUTH_CLIENT_ID=your-google-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-google-client-secret
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback

# Local Authentication
LOCAL_AUTH_ENABLED=true
PASSWORD_HASH_ALGORITHM=bcrypt
PASSWORD_SALT_ROUNDS=12

# Feature Flags
CONTINUE_WATCHING_ENABLED=true
BOOKMARKS_ENABLED=true
ADMIN_FEATURES_ENABLED=true
COURSE_CONTENT_MGMT_ENABLED=true
HYBRID_AUTH_ENABLED=true
API_KEY_MANAGEMENT_ENABLED=true
```

### Frontend Environment
```env
# .env
REACT_APP_API_BASE_URL=http://localhost:8000/api/v1
REACT_APP_APP_NAME=Course Content Manager
REACT_APP_VERSION=1.0.0
REACT_APP_HYBRID_AUTH_ENABLED=true
REACT_APP_API_KEY_AUTH_ENABLED=true
```

## 📚 API Documentation

### Base URL
- **Development**: `http://localhost:8000`
- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **Redoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

### API Endpoints Overview

```mermaid
graph TB
    subgraph "Authentication"
        A1[Local Auth]
        A2[OAuth Auth]
        A3[Hybrid Auth]
        A4[Token Management]
        A5[API Key Auth]
    end
    
    subgraph "Course Management"
        C1[Course CRUD]
        C2[Course Search]
        C3[Course Contents]
    end
    
    subgraph "Content Management"
        CN1[Content CRUD]
        CN2[Bulk Operations]
        CN3[Advanced Search]
        CN4[Field Projection]
    end
    
    subgraph "User Features"
        U1[Continue Watching]
        U2[Bookmarks]
        U3[Progress Tracking]
    end
    
    subgraph "API Key Management"
        AK1[API Key CRUD]
        AK2[Key Validation]
        AK3[Rate Limiting]
        AK4[Usage Analytics]
    end
    
    subgraph "Admin Features"
        AD1[User Management]
        AD2[Audit Logs]
        AD3[System Monitoring]
    end
    
    subgraph "Health & System"
        H1[Health Checks]
        H2[System Info]
        H3[Database Status]
    end
    
    A1 -->|JWT| API
    A2 -->|OAuth| API
    A3 -->|Hybrid| API
    A5 -->|API Key| API
    C1 -->|CRUD| API
    CN1 -->|CRUD| API
    CN2 -->|Batch| API
    U1 -->|Progress| API
    AK1 -->|Management| API
    AD1 -->|Admin| API
    H1 -->|Monitoring| API
    
    style API fill:#e1f5fe
    style A1 fill:#f3e5f5
    style C1 fill:#e8f5e8
    style CN1 fill:#fff3e0
    style AK1 fill:#fce4ec
```

### API Key Management Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `POST` | `/api/v1/api-keys` | Generate new API key | JWT |
| `GET` | `/api/v1/api-keys` | List user's API keys | JWT |
| `GET` | `/api/v1/api-keys/{key_id}` | Get specific API key | JWT (owner) |
| `PUT` | `/api/v1/api-keys/{key_id}` | Update API key metadata | JWT (owner) |
| `DELETE` | `/api/v1/api-keys/{key_id}` | Revoke API key | JWT (owner) |
| `POST` | `/api/v1/api-keys/{key_id}/rotate` | Rotate API key | JWT (owner) |
| `POST` | `/api/v1/api-keys/validate` | Validate API key | Public |
| `GET` | `/api/v1/api-keys/stats/usage` | Get usage statistics | JWT (owner) |
| `GET` | `/api/v1/admin/api-keys` | List all API keys | Admin |
| `GET` | `/api/v1/admin/api-keys/user/{user_id}` | Get user's API keys | Admin |
| `POST` | `/api/v1/admin/api-keys/user/{user_id}` | Generate API key for user | Admin |
| `DELETE` | `/api/v1/admin/api-keys/{key_id}` | Admin revoke API key | Admin |
| `GET` | `/api/v1/admin/api-keys/analytics` | Usage analytics | Admin |
| `GET` | `/api/v1/admin/api-keys/rate-limits` | Rate limit analytics | Admin |

### Authentication Endpoints (Hybrid System)

| Method | Endpoint | Description | Auth Type |
|--------|----------|-------------|-----------|
| `POST` | `/api/v1/auth/local/register` | Register new user with email/password | Local |
| `POST` | `/api/v1/auth/local/login` | Login with email/password | Local |
| `GET` | `/api/v1/auth/{provider}/login` | Initiate OAuth login | OAuth |
| `GET` | `/api/v1/auth/{provider}/callback` | OAuth callback handler | OAuth |
| `POST` | `/api/v1/auth/hybrid/login` | Hybrid login for both local and social users | Hybrid |
| `POST` | `/api/v1/auth/hybrid/set-password` | Set password for social users | Hybrid |
| `POST` | `/api/v1/auth/hybrid/convert-to-local` | Convert social to local user | Hybrid |
| `POST` | `/api/v1/auth/refresh` | Refresh access token | Both |
| `POST` | `/api/v1/auth/refresh-json` | Refresh token (JSON body) | Both |
| `POST` | `/api/v1/auth/revoke` | Revoke all user tokens | Both |
| `GET` | `/api/v1/auth/me` | Get current user info | Both |
| `POST` | `/api/v1/auth/logout` | Logout user | Both |
| `POST` | `/api/v1/auth/local/change-password` | Change user password | Local |
| `POST` | `/api/v1/auth/local/forgot-password` | Request password reset | Local |
| `POST` | `/api/v1/auth/local/reset-password` | Reset password using token | Local |
| `GET` | `/api/v1/auth/providers` | List available auth providers | Public |
| `GET` | `/api/v1/auth/status` | Check auth system status | Public |
| `GET` | `/api/v1/auth/token-info` | Get token information | Both |
| `POST` | `/api/v1/auth/local/check-username` | Check username availability | Public |
| `POST` | `/api/v1/auth/local/check-email` | Check email availability | Public |
| `GET` | `/api/v1/auth/hybrid/can-set-password/{email}` | Check if social user can set password | Public |
| `GET` | `/api/v1/auth/local/profile` | Get local user profile | Local |
| `PUT` | `/api/v1/auth/local/profile` | Update local user profile | Local |

### Course Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/courses` | List all courses | Yes |
| `POST` | `/api/v1/courses` | Create new course | Admin/Instructor |
| `GET` | `/api/v1/courses/{course_id}` | Get course by ID | Yes |
| `HEAD` | `/api/v1/courses/{course_id}` | Get course headers/ETag | Yes |
| `PUT` | `/api/v1/courses/{course_id}` | Update course | Admin/Instructor |
| `PATCH` | `/api/v1/courses/{course_id}` | Partial update course | Admin/Instructor |
| `DELETE` | `/api/v1/courses/{course_id}` | Delete course | Admin |
| `GET` | `/api/v1/courses/search/{query}` | Search courses | Yes |
| `DELETE` | `/api/v1/admin/courses/{course_id}` | Admin course deletion | Admin |

### Course Content Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/course-contents` | List all course contents | Yes |
| `POST` | `/api/v1/course-contents` | Create new content | Admin/Instructor |
| `GET` | `/api/v1/course-contents/{content_id}` | Get content by ID | Yes |
| `HEAD` | `/api/v1/course-contents/{content_id}` | Get content headers/ETag | Yes |
| `PUT` | `/api/v1/course-contents/{content_id}` | Update content | Admin/Instructor |
| `PATCH` | `/api/v1/course-contents/{content_id}` | Partial update content | Admin/Instructor |
| `DELETE` | `/api/v1/course-contents/{content_id}` | Delete content | Admin |
| `GET` | `/api/v1/courses/{course_id}/contents` | Get contents for specific course | Yes |
| `POST` | `/api/v1/course-contents/bulk` | Bulk create contents | Admin |
| `PUT` | `/api/v1/course-contents/bulk` | Bulk update contents | Admin |
| `GET` | `/api/v1/course-contents/fields/presets` | Get field presets | Yes |

### Content Search & Discovery

| Method | Endpoint | Description | Parameters |
|--------|----------|-------------|------------|
| `GET` | `/api/v1/course-contents/search/transcript` | Search in transcripts | `keywords`, `courseId`, `fields`, `preset` |
| `GET` | `/api/v1/course-contents/search/multi-field` | Multi-field search | `query`, `search_fields`, `return_fields`, `courseId` |
| `POST` | `/api/v1/course-contents/search/advanced` | Advanced search | JSON criteria, `fields`, `preset` |

### Course Section Assets

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/course-section-assets` | List all assets | Yes |
| `POST` | `/api/v1/course-section-assets` | Create new assets | Admin/Instructor |
| `GET` | `/api/v1/course-section-assets/{assets_id}` | Get assets by ID | Yes |
| `HEAD` | `/api/v1/course-section-assets/{assets_id}` | Get assets headers/ETag | Yes |
| `PUT` | `/api/v1/course-section-assets/{assets_id}` | Update assets | Admin/Instructor |
| `PATCH` | `/api/v1/course-section-assets/{assets_id}` | Partial update assets | Admin/Instructor |
| `DELETE` | `/api/v1/course-section-assets/{assets_id}` | Delete assets | Admin |
| `GET` | `/api/v1/courses/{course_id}/section-assets` | Get assets for specific course | Yes |

### Bookmarks Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/bookmarks` | Get user's bookmarks | Yes |
| `POST` | `/api/v1/bookmarks` | Create bookmark | Yes |
| `GET` | `/api/v1/bookmarks/{bookmark_id}` | Get specific bookmark | Yes |
| `HEAD` | `/api/v1/bookmarks/{bookmark_id}` | Get bookmark headers/ETag | Yes |
| `PUT` | `/api/v1/bookmarks/{bookmark_id}` | Update bookmark | Yes |
| `DELETE` | `/api/v1/bookmarks/{bookmark_id}` | Delete bookmark | Yes |
| `GET` | `/api/v1/bookmarks/search` | Search bookmarks | Yes |
| `GET` | `/api/v1/sections/{section_id}/bookmarks` | Get section bookmarks | Yes |
| `GET` | `/api/v1/bookmarks/stats` | Get bookmark statistics | Yes |
| `PATCH` | `/api/v1/bookmarks/{bookmark_id}/restore` | Restore soft-deleted bookmark | Yes |

### Continue Watching & Progress Tracking

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/continue-watching` | Get user's continue watching | Yes |
| `POST` | `/api/v1/continue-watching` | Upsert watch progress | Yes |
| `GET` | `/api/v1/continue-watching/user/{user_id}` | Get progress by user (admin) | Admin |
| `GET` | `/api/v1/continue-watching/content/{content_id}` | Get content progress | Yes |
| `GET` | `/api/v1/users/{user_id}/continue-watching/content/{content_id}` | Get user content progress (admin) | Admin |
| `POST` | `/api/v1/users/{user_id}/continue-watching` | Upsert progress for user (admin) | Admin |
| `PUT` | `/api/v1/continue-watching/{progress_id}` | Update watch progress | Yes |
| `POST` | `/api/v1/continue-watching/content/{content_id}/complete` | Mark content completed | Yes |
| `POST` | `/api/v1/users/{user_id}/continue-watching/content/{content_id}/complete` | Mark user content completed (admin) | Admin |
| `POST` | `/api/v1/continue-watching/content/{content_id}/reset` | Reset content progress | Yes |
| `GET` | `/api/v1/continue-watching/completed` | Get recently completed | Yes |
| `GET` | `/api/v1/continue-watching/stats` | Get watch statistics | Yes |
| `GET` | `/api/v1/users/{user_id}/continue-watching/stats` | Get user watch statistics (admin) | Admin |
| `POST` | `/api/v1/continue-watching/cleanup` | Cleanup old progress | Yes |
| `GET` | `/api/v1/continue-watching/device/stats` | Get device statistics | Yes |
| `GET` | `/api/v1/continue-watching/device/filter` | Get progress by device | Yes |
| `POST` | `/api/v1/continue-watching/device/migrate` | Migrate device progress | Yes |
| `GET` | `/api/v1/admin/continue-watching` | Get all progress (admin) | Admin |
| `GET` | `/api/v1/admin/continue-watching/course/{course_id}` | Get progress by course (admin) | Admin |
| `GET` | `/api/v1/admin/continue-watching/activity/recent` | Get recent activity (admin) | Admin |
| `POST` | `/api/v1/admin/continue-watching/bulk-update` | Bulk update progress (admin) | Admin |
| `GET` | `/api/v1/admin/continue-watching/devices/popular` | Get popular devices (admin) | Admin |

### Admin Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/admin/users` | List all users | Admin |
| `GET` | `/api/v1/admin/users/{user_id}` | Get user details | Admin |
| `PUT` | `/api/v1/admin/users/{user_id}/roles` | Replace user roles | Admin |
| `POST` | `/api/v1/admin/users/{user_id}/roles/{role}` | Add user role | Admin |
| `DELETE` | `/api/v1/admin/users/{user_id}/roles/{role}` | Remove user role | Admin |
| `GET` | `/api/v1/admin/audit/events` | Get audit events | Admin |
| `GET` | `/api/v1/admin/audit/security-report` | Get security report | Admin |

### Health & System Monitoring

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/health` | Comprehensive health check | Public |
| `GET` | `/api/v1/health/basic` | Basic health check | Public |
| `GET` | `/api/v1/health/system` | Detailed system information | Public |
| `GET` | `/api/v1/health/database` | Database health check | Public |
| `GET` | `/` | Root endpoint | Public |

## 🔐 Authentication & Authorization

### Hybrid Authentication System

```mermaid
graph TB
    subgraph "Authentication Providers"
        LOCAL[Local Auth<br/>Email/Password]
        GOOGLE[Google OAuth<br/>Social Login]
        GITHUB[GitHub OAuth<br/>Social Login]
        API_KEY[API Key Auth<br/>Programmatic Access]
    end
    
    subgraph "Hybrid Auth System"
        PROVIDER_SELECT[Provider Selection UI]
        AUTH_FLOW[Unified Auth Flow]
        TOKEN_GEN[JWT Token Generation]
        USER_CREATE[User Creation/Update]
    end
    
    subgraph "Database Layer"
        USER_DB[(User Database)]
        TOKEN_DB[(Token Store)]
        API_KEY_DB[(API Key Store)]
        AUDIT_DB[(Audit Logs)]
    end
    
    USER[User] --> PROVIDER_SELECT
    PROVIDER_SELECT --> LOCAL
    PROVIDER_SELECT --> GOOGLE
    PROVIDER_SELECT --> API_KEY
    
    LOCAL --> AUTH_FLOW
    GOOGLE --> AUTH_FLOW
    API_KEY --> AUTH_FLOW
    
    AUTH_FLOW --> USER_CREATE
    USER_CREATE --> USER_DB
    USER_CREATE --> TOKEN_GEN
    USER_CREATE --> AUDIT_DB
    
    TOKEN_GEN --> TOKEN_DB
    TOKEN_GEN --> RESPONSE[JWT Tokens]
    
    subgraph "API Key Features"
        KEY_GEN[API Key<br/>Generation]
        KEY_VALID[API Key<br/>Validation]
        RATE_LIMIT[Rate<br/>Limiting]
        USAGE_TRACK[Usage<br/>Tracking]
    end
    
    API_KEY_DB --> KEY_GEN
    API_KEY_DB --> KEY_VALID
    API_KEY_DB --> RATE_LIMIT
    API_KEY_DB --> USAGE_TRACK
    
    subgraph "Hybrid Features"
        PASSWORD_SET[Set Password<br/>for Social Users]
        PROVIDER_LINK[Link Multiple<br/>Providers]
        CONVERSION[Social to Local<br/>Conversion]
    end
    
    USER_DB --> PASSWORD_SET
    USER_DB --> PROVIDER_LINK
    USER_DB --> CONVERSION
    
    style LOCAL fill:#e1f5fe
    style GOOGLE fill:#f3e5f5
    style API_KEY fill:#fce4ec
    style AUTH_FLOW fill:#e8f5e8
    style HYBRID fill:#fff3e0
```

### API Key Authentication Flow
```mermaid
sequenceDiagram
    participant C as Client
    participant M as API Key Middleware
    participant S as API Key Service
    participant D as Database
    participant A as Application
    
    Note over C,A: API Key Authentication
    C->>M: Request with API Key Header
    M->>S: validate_api_key(api_key)
    S->>D: Find key by hash
    D-->>S: Key document
    
    alt Key valid and active
        S->>S: Check rate limits
        S->>S: Check expiration
        S->>S: Check scopes
        alt All checks pass
            S->>S: Update last used
            S->>D: Update usage stats
            S-->>M: Validated user + scopes
            M->>A: Pass request with user context
            A-->>C: Success response
        else Rate limit exceeded
            S-->>M: 429 Too Many Requests
            M-->>C: Rate limit error
        else Key expired
            S-->>M: 401 Unauthorized
            M-->>C: Key expired
        else Insufficient scopes
            S-->>M: 403 Forbidden
            M-->>C: Insufficient permissions
        end
    else Key invalid or revoked
        S-->>M: 401 Unauthorized
        M-->>C: Invalid API key
    end
    
    Note over C,A: API Key Management
    C->>S: POST /api-keys/generate
    S->>D: Create new API key record
    D-->>S: Created key
    S->>S: Generate secure API key string
    S-->>C: Return API key (display once)
    
    Note over C,A: Key Rotation
    C->>S: POST /api-keys/{id}/rotate
    S->>D: Get current key
    D-->>S: Key document
    S->>D: Deactivate old key
    S->>D: Create new key
    D-->>S: New key created
    S-->>C: New API key
```

### Role-Based Access Control
The system implements four main roles with hierarchical permissions:

```mermaid
graph TB
    LEARNER[learner<br/>Default User] --> MODERATOR[moderator<br/>Content Moderation]
    MODERATOR --> INSTRUCTOR[instructor<br/>Course Creation]
    INSTRUCTOR --> ADMIN[admin<br/>Full System Access]
    
    subgraph "Learner Permissions"
        L1[View Courses]
        L2[Watch Content]
        L3[Create Bookmarks]
        L4[Track Progress]
        L5[Generate API Keys]
    end
    
    subgraph "Moderator Permissions"
        M1[All Learner]
        M2[Moderate Content]
        M3[Manage Users]
        M4[View Analytics]
    end
    
    subgraph "Instructor Permissions"
        I1[All Moderator]
        I2[Create Courses]
        I3[Upload Content]
        I4[Manage Sections]
    end
    
    subgraph "Admin Permissions"
        A1[All Instructor]
        A2[System Settings]
        A3[User Management]
        A4[Audit Logs]
        A5[Manage All API Keys]
    end
    
    LEARNER --> L1
    MODERATOR --> M1
    INSTRUCTOR --> I1
    ADMIN --> A1
    
    style LEARNER fill:#e8f5e8
    style MODERATOR fill:#e1f5fe
    style INSTRUCTOR fill:#f3e5f5
    style ADMIN fill:#fff3e0
```

### Hybrid Authentication Flow
```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API Gateway
    participant LA as Local Auth
    participant GA as Google Auth
    participant HA as Hybrid Auth
    participant AK as API Key Auth
    participant DB as Database
    
    Note over U,DB: User Authentication Selection
    U->>F: Choose auth method
    F->>F: Display auth options
    
    alt Local Authentication
        U->>F: Enter email/password
        F->>A: POST /auth/local/login
        A->>LA: Verify credentials
        LA->>DB: Check user + password
        DB-->>LA: User verified
        LA->>LA: Generate JWT tokens
        LA-->>A: {access_token, refresh_token, user}
        A-->>F: Auth success
        
    else Google OAuth
        U->>F: Click "Login with Google"
        F->>A: GET /auth/google/login
        A->>GA: Redirect to Google
        GA->>U: Google login page
        U->>GA: Enter Google credentials
        GA->>A: OAuth callback with code
        A->>GA: Exchange code for tokens
        GA-->>A: Google profile + tokens
        A->>HA: Process social login
        HA->>DB: Find or create user
        DB-->>HA: User data
        HA->>HA: Generate JWT tokens
        HA-->>A: Auth success
        
    else Hybrid Login (Existing Social User)
        U->>F: Click "Login with Password"
        F->>A: POST /auth/hybrid/login
        A->>HA: Verify hybrid credentials
        HA->>DB: Check user + password
        DB-->>HA: User verified
        HA->>HA: Generate JWT tokens
        HA-->>A: Auth success
        
    else API Key Authentication
        U->>F: Enter API Key
        F->>A: Request with X-API-Key header
        A->>AK: Validate API key
        AK->>DB: Check API key
        DB-->>AK: Key valid
        AK->>AK: Check rate limits + scopes
        AK-->>A: User context
        A-->>F: Auth success
    end
    
    A-->>F: Return JWT tokens + user data
    F->>U: Login successful
    F->>localStorage: Store tokens
    
    Note over U,DB: Post-Login Actions
    F->>A: GET /auth/me (with token)
    A->>DB: Verify token + get user
    DB-->>A: User profile
    A-->>F: User data
    F->>U: Load user-specific content
```

### Token Management Flow
```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant DB as Database
    
    Note over C,DB: Initial Authentication
    C->>A: Login request
    A->>DB: Verify credentials
    DB-->>A: User valid
    A->>A: Generate access + refresh tokens
    A-->>C: Return tokens (30min access, 7d refresh)
    C->>C: Store tokens securely
    
    Note over C,DB: Token Refresh Flow
    C->>A: Request with expired token
    A-->>C: 401 Unauthorized
    C->>A: POST /auth/refresh (refresh token)
    A->>DB: Validate refresh token
    DB-->>A: Token valid
    A->>A: Generate new tokens
    A-->>C: New access + refresh tokens
    C->>C: Update stored tokens
    
    Note over C,DB: Token Revocation
    C->>A: POST /auth/revoke
    A->>DB: Blacklist tokens
    DB-->>A: Tokens revoked
    A-->>C: Revocation successful
    C->>C: Clear local tokens
    
    Note over C,DB: Secure Token Storage
    C->>C: Store in HTTP-only cookies
    C->>C: Or secure localStorage with XSS protection
    C->>C: Implement token rotation
```

## 🔑 API Key Management System

### Key Features
- **Secure Generation**: Cryptographically secure API key generation using secrets module
- **Hash Storage**: Keys stored as SHA-256 hashes for security (never plaintext)
- **Scope-based Access**: Fine-grained permission control with 8+ predefined scopes
- **Rate Limiting**: Configurable rate limits per key (1-10,000 requests/hour)
- **Usage Tracking**: Detailed usage analytics, last used IP, and timestamp
- **Key Rotation**: Secure key rotation with grace periods for migration
- **Expiration**: Automatic key expiration (1-365 days) with renewal options
- **Admin Management**: Complete admin control over all keys in the system

### API Key Structure
```json
{
  "_id": "67b3e8f2a1b2c3d4e5f67890",
  "userId": "67b3e8f2a1b2c3d4e5f67891",
  "keyName": "Production Integration",
  "apiKey": "cvp_live_sk_abcdef1234567890", // Only shown once during creation
  "keyHash": "sha256$abcdef1234567890...", // Stored in database
  "scopes": ["courses:read", "content:read", "users:read"],
  "rateLimit": 100,
  "usageCount": 42,
  "lastUsedFrom": "203.0.113.1",
  "lastUsedAt": "2025-12-15T10:30:00Z",
  "expiresAt": "2026-03-15T10:30:00Z",
  "isActive": true,
  "createdAt": "2025-12-15T10:30:00Z"
}
```

### Available Scopes
| Scope | Description | Access Level |
|-------|-------------|--------------|
| `courses:read` | Read course information | Basic |
| `courses:write` | Create/update courses | Instructor |
| `content:read` | Read course content | Basic |
| `content:write` | Create/update content | Instructor |
| `users:read` | Read user profiles | Admin |
| `users:write` | Manage users | Admin |
| `admin:read` | Read admin data | Admin |
| `admin:write` | Full admin access | Admin |
| `analytics:read` | Read analytics | Moderator+ |

### Usage Examples

#### 1. Generate an API Key
```bash
# Generate a new API key with specific scopes
curl -X POST http://localhost:8000/api/v1/api-keys \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "keyName": "My Integration",
    "scopes": ["courses:read", "content:read"],
    "rateLimit": 50,
    "expiresInDays": 90
  }'
```

**Response:**
```json
{
  "id": "67b3e8f2a1b2c3d4e5f67890",
  "keyName": "My Integration",
  "apiKey": "cvp_live_sk_abcdef1234567890abcdef1234567890",
  "scopes": ["courses:read", "content:read"],
  "rateLimit": 50,
  "expiresAt": "2026-03-15T10:30:00Z",
  "isActive": true,
  "createdAt": "2025-12-15T10:30:00Z",
  "warning": "Store this key securely. It will not be shown again."
}
```

#### 2. Authenticate with API Key
```bash
# Using X-API-Key header
curl -X GET http://localhost:8000/api/v1/courses \
  -H "X-API-Key: cvp_live_sk_abcdef1234567890abcdef1234567890"

# Using Authorization header
curl -X GET http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer cvp_live_sk_abcdef1234567890abcdef1234567890"
```

#### 3. Validate API Key
```bash
# Validate an API key (public endpoint)
curl -X POST http://localhost:8000/api/v1/api-keys/validate \
  -H "Content-Type: application/json" \
  -d '{"apiKey": "cvp_live_sk_abcdef1234567890abcdef1234567890"}'
```

**Response:**
```json
{
  "valid": true,
  "keyName": "My Integration",
  "scopes": ["courses:read", "content:read"],
  "rateLimit": 50,
  "expiresIn": 89,
  "lastUsed": "2025-12-15T10:30:00Z"
}
```

#### 4. List Your API Keys
```bash
# List all API keys for current user
curl -X GET http://localhost:8000/api/v1/api-keys \
  -H "Authorization: Bearer <your_jwt_token>"
```

**Response:**
```json
{
  "keys": [
    {
      "id": "67b3e8f2a1b2c3d4e5f67890",
      "keyName": "My Integration",
      "scopes": ["courses:read", "content:read"],
      "rateLimit": 50,
      "usageCount": 42,
      "lastUsedAt": "2025-12-15T10:30:00Z",
      "lastUsedFrom": "203.0.113.1",
      "expiresAt": "2026-03-15T10:30:00Z",
      "isActive": true,
      "createdAt": "2025-12-15T10:30:00Z"
    }
  ],
  "total": 1
}
```

#### 5. Rotate API Key
```bash
# Generate a new key and deactivate the old one
curl -X POST http://localhost:8000/api/v1/api-keys/67b3e8f2a1b2c3d4e5f67890/rotate \
  -H "Authorization: Bearer <your_jwt_token>"
```

#### 6. Revoke API Key
```bash
# Deactivate an API key
curl -X DELETE http://localhost:8000/api/v1/api-keys/67b3e8f2a1b2c3d4e5f67890 \
  -H "Authorization: Bearer <your_jwt_token>"
```

### Rate Limiting Implementation
```python
# Example rate limiting middleware
from fastapi import Request, HTTPException
import redis
from datetime import datetime

async def rate_limit_middleware(request: Request, call_next):
    api_key = request.headers.get("X-API-Key")
    if api_key:
        # Get rate limit from database (simplified example)
        key_data = await get_api_key_data(api_key)
        rate_limit = key_data.get("rateLimit", 100)
        
        # Use Redis for rate limiting
        redis_client = redis.Redis(host='localhost', port=6379)
        hour_key = f"rate_limit:{api_key}:{datetime.utcnow().strftime('%Y-%m-%d-%H')}"
        
        current = redis_client.get(hour_key)
        if current and int(current) >= rate_limit:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "Rate limit exceeded",
                    "limit": rate_limit,
                    "reset": "next hour"
                }
            )
        
        # Increment counter
        redis_client.incr(hour_key)
        redis_client.expire(hour_key, 3600)  # 1 hour TTL
    
    return await call_next(request)
```

### Best Practices for API Key Usage

1. **Secure Storage**: Store API keys in environment variables or secret managers
2. **Key Rotation**: Rotate keys every 90 days or after security incidents
3. **Scope Minimization**: Grant only necessary scopes for each integration
4. **Rate Limiting**: Set appropriate rate limits based on usage patterns
5. **Monitoring**: Monitor usage patterns for anomalies
6. **Revocation**: Immediately revoke compromised keys
7. **Testing**: Use separate keys for development, staging, and production

## 📊 Course Content Management Features

### Content CRUD Operations with ETag
```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API Gateway
    participant S as Content Service
    participant DB as MongoDB
    
    Note over U,DB: Create Content
    U->>F: Fill content form
    F->>A: POST /course-contents (with auth)
    A->>S: Validate + authorize
    S->>DB: Insert content document
    DB-->>S: Content created
    S->>S: Generate ETag
    S-->>A: 201 Created + ETag
    A-->>F: Success response
    F->>U: Content created
    
    Note over U,DB: Read Content with ETag
    U->>F: View content list
    F->>A: GET /course-contents
    A->>S: Query with projection
    S->>DB: Find documents
    DB-->>S: Content list + ETags
    S-->>A: 200 OK with ETags
    A-->>F: Content data
    F->>U: Display content
    
    Note over U,DB: Update with ETag Validation
    U->>F: Edit content
    F->>A: PUT /course-contents/{id}<br/>If-Match: "etag123"
    A->>S: Verify ETag
    S->>DB: Get current content
    DB-->>S: Current document
    alt ETag matches
        S->>DB: Update document
        DB-->>S: Update successful
        S->>S: Generate new ETag
        S-->>A: 200 OK + new ETag
        A-->>F: Update successful
        F->>U: Content updated
    else ETag mismatch
        S-->>A: 412 Precondition Failed
        A-->>F: ETag conflict
        F->>U: Refresh and retry
    end
    
    Note over U,DB: Bulk Operations
    U->>F: Upload CSV/JSON file
    F->>A: POST /course-contents/bulk
    A->>S: Process bulk create
    S->>DB: Bulk insert with validation
    DB-->>S: Bulk results
    S-->>A: 201 Created + summary
    A-->>F: Bulk operation results
    F->>U: Bulk upload completed
```

### Advanced Search System Architecture
```mermaid
graph TB
    subgraph "Search Interface"
        KEYWORDS[Keywords Input<br/>Comma-separated]
        COURSE_FILTER[Course Filter<br/>Dropdown]
        FIELD_SELECT[Field Selection<br/>Checkboxes]
        ADVANCED[Advanced Criteria<br/>JSON Editor]
    end
    
    subgraph "Query Processing"
        QUERY_BUILD[Query Builder]
        TEXT_SEARCH[Text Search Engine]
        FIELD_SEARCH[Field Search Engine]
        FILTER_APPLY[Filter Application]
    end
    
    subgraph "Database Layer"
        MONGO_QUERY[MongoDB Query<br/>with Projection]
        INDEX_USE[Index Optimization]
        SORTING[Result Sorting]
        PAGINATION[Pagination]
    end
    
    subgraph "Result Processing"
        RESULTS[Search Results]
        HIGHLIGHTS[Text Highlights]
        FACETS[Search Facets]
        SUGGESTIONS[Auto-suggestions]
        METADATA[Result Metadata]
    end
    
    KEYWORDS --> QUERY_BUILD
    COURSE_FILTER --> QUERY_BUILD
    FIELD_SELECT --> QUERY_BUILD
    ADVANCED --> QUERY_BUILD
    
    QUERY_BUILD --> TEXT_SEARCH
    QUERY_BUILD --> FIELD_SEARCH
    
    TEXT_SEARCH --> FILTER_APPLY
    FIELD_SEARCH --> FILTER_APPLY
    
    FILTER_APPLY --> MONGO_QUERY
    MONGO_QUERY --> INDEX_USE
    INDEX_USE --> SORTING
    SORTING --> PAGINATION
    
    PAGINATION --> RESULTS
    PAGINATION --> HIGHLIGHTS
    RESULTS --> FACETS
    RESULTS --> SUGGESTIONS
    RESULTS --> METADATA
    
    style TEXT_SEARCH fill:#e1f5fe
    style FIELD_SEARCH fill:#f3e5f5
    style RESULTS fill:#e8f5e8
```

### Field Projection System
```mermaid
graph LR
    REQ[Client Request] --> PARAM[Fields Parameter]
    PARAM --> PRESET{Preset Specified?}
    
    PRESET -->|Yes| LOAD[Load Preset Configuration]
    PRESET -->|No| CUSTOM[Parse Custom Fields]
    
    LOAD --> P1[minimal<br/>_id, title]
    LOAD --> P2[basic<br/>Core fields]
    LOAD --> P3[transcript<br/>Search fields]
    LOAD --> P4[list<br/>Listing view]
    LOAD --> P5[search_results<br/>Optimized]
    LOAD --> P6[full<br/>All fields]
    
    CUSTOM --> SPLIT[Split by comma]
    SPLIT --> EXCLUDE{Exclude fields?}
    EXCLUDE -->|Yes| EXCL[Projection with 0]
    EXCLUDE -->|No| INCL[Projection with 1]
    
    EXCL --> BUILD[Build Projection Object]
    INCL --> BUILD
    
    BUILD --> VALIDATE[Validate Field Names]
    VALIDATE --> EXEC[Execute Query with Projection]
    EXEC --> RESP[Return Filtered Response]
    RESP --> CACHE[Cache Projection Pattern]
    
    style P1 fill:#f3e5f5
    style P2 fill:#e1f5fe
    style P3 fill:#e8f5e8
    style P4 fill:#fff3e0
    style P5 fill:#fce4ec
    style P6 fill:#fafafa
```

### Search Types Comparison

| Search Type | Endpoint | Logic | Use Case | Performance |
|-------------|----------|-------|----------|-------------|
| **Transcript Search** | `/search/transcript` | AND logic across keywords | Deep content discovery | Medium (regex) |
| **Multi-field Search** | `/search/multi-field` | OR logic across fields | Quick search | Fast (indexed) |
| **Advanced Search** | `/search/advanced` | Complex criteria with ranges | Admin/analytics | Variable |
| **Course Search** | `/courses/search/{query}` | Simple text search | Course discovery | Very Fast |

## 🔄 ETag & Concurrency Control

The API implements ETags for optimistic concurrency control:

```python
# Example: Update with ETag verification
PUT /api/v1/course-contents/abc123
Authorization: Bearer <token>
If-Match: "etag-value"
Content-Type: application/json

{
  "title": "Updated Content Title",
  "lessonTranscript": "Updated transcript..."
}
```

**Response Codes:**
- `200 OK`: Update successful
- `412 Precondition Failed`: ETag mismatch
- `404 Not Found`: Resource not found
- `401 Unauthorized`: Authentication required

### ETag Implementation Flow
```mermaid
sequenceDiagram
    participant C as Client
    participant R as Router
    participant S as Content Service
    participant D as Database
    
    Note over C,D: GET Request with ETag Generation
    C->>R: GET /course-contents/123
    R->>S: get_content_with_etag(123)
    S->>D: find_one({_id: 123})
    D-->>S: content_data
    S->>S: generate_etag(content_data)
    S-->>R: content + etag
    R-->>C: 200 OK + ETag header
    
    Note over C,D: Conditional GET (Cache Validation)
    C->>R: GET /course-contents/123<br/>If-None-Match: "etag123"
    R->>S: get_content_with_etag(123)
    S->>D: find_one({_id: 123})
    D-->>S: content_data
    S->>S: verify_etag(content_data, "etag123")
    alt ETag matches
        S-->>R: 304 Not Modified
        R-->>C: 304 Not Modified
    else ETag differs
        S->>S: generate_new_etag(content_data)
        S-->>R: content + new etag
        R-->>C: 200 OK + new ETag
    end
    
    Note over C,D: Conditional Update with ETag
    C->>R: PUT /course-contents/123<br/>If-Match: "etag123"
    R->>S: atomic_update(123, data, "etag123")
    S->>D: find_one({_id: 123})
    D-->>S: current_content
    S->>S: verify_etag(current_content, "etag123")
    alt ETag matches
        S->>D: update_one({_id: 123}, data)
        D-->>S: success
        S->>S: generate_new_etag(updated)
        S-->>R: 200 OK + new ETag
        R-->>C: Update successful
    else ETag mismatch
        S-->>R: 412 Precondition Failed
        R-->>C: Please refresh and retry
    end
```

## ⚛️ Frontend React Components

### Component Hierarchy for Course Content Management
```mermaid
graph TB
    subgraph "Layout Components"
        MAIN[MainLayout]
        NAV[AppNavigation]
        SIDEBAR[CourseSidebar]
        HEADER[ContentHeader]
    end
    
    subgraph "Content Management"
        CONTENT_MGMT[ContentManagement]
        CONTENT_LIST[ContentList]
        CONTENT_FORM[ContentForm]
        CONTENT_DETAIL[ContentDetail]
        BULK_UPLOAD[BulkUpload]
        SEARCH_PANEL[SearchPanel]
    end
    
    subgraph "Authentication"
        LOGIN_PAGE[LoginPage]
        REGISTER_PAGE[RegisterPage]
        PROFILE_PAGE[ProfilePage]
        AUTH_MODAL[AuthModal]
    end
    
    subgraph "Admin Components"
        ADMIN_DASH[AdminDashboard]
        USER_MGMT[UserManagement]
        ANALYTICS[AnalyticsDashboard]
        AUDIT_LOG[AuditLogViewer]
    end
    
    subgraph "Shared Components"
        MODAL[ModalManager]
        TABLE[DataTable]
        PAGINATION[PaginatedTable]
        LOADING[LoadingSpinner]
        ERROR[ErrorBoundary]
        TOAST[ToastNotifier]
    end
    
    MAIN --> NAV
    MAIN --> SIDEBAR
    MAIN --> HEADER
    
    MAIN --> CONTENT_MGMT
    CONTENT_MGMT --> CONTENT_LIST
    CONTENT_MGMT --> CONTENT_FORM
    CONTENT_MGMT --> CONTENT_DETAIL
    CONTENT_MGMT --> BULK_UPLOAD
    CONTENT_MGMT --> SEARCH_PANEL
    
    NAV --> LOGIN_PAGE
    NAV --> PROFILE_PAGE
    
    MAIN --> ADMIN_DASH
    ADMIN_DASH --> USER_MGMT
    ADMIN_DASH --> ANALYTICS
    ADMIN_DASH --> AUDIT_LOG
    
    CONTENT_LIST --> TABLE
    CONTENT_LIST --> PAGINATION
    CONTENT_FORM --> MODAL
    ERROR --> TOAST
    
    style CONTENT_MGMT fill:#e1f5fe
    style AUTH_MODAL fill:#f3e5f5
    style ADMIN_DASH fill:#fff3e0
    style SHARED fill:#e8f5e8
```

## 🔧 Key Implementation Files

### Backend Core Files

**1. api_keys/models.py** - API Key Data Models
```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

class ScopeEnum(str, Enum):
    COURSES_READ = "courses:read"
    COURSES_WRITE = "courses:write"
    CONTENT_READ = "content:read"
    CONTENT_WRITE = "content:write"
    USERS_READ = "users:read"
    USERS_WRITE = "users:write"
    ADMIN_READ = "admin:read"
    ADMIN_WRITE = "admin:write"
    ANALYTICS_READ = "analytics:read"

class APIKeyCreate(BaseModel):
    keyName: str = Field(..., min_length=1, max_length=100, description="Descriptive name for the API key")
    scopes: List[ScopeEnum] = Field(
        default=[ScopeEnum.COURSES_READ, ScopeEnum.CONTENT_READ],
        description="Access scopes for the API key"
    )
    rateLimit: int = Field(default=100, ge=1, le=10000, description="Requests per hour")
    expiresInDays: int = Field(default=90, ge=1, le=365, description="Days until key expires")

class APIKeyResponse(BaseModel):
    id: str
    keyName: str
    apiKey: Optional[str] = Field(None, description="Only returned during creation")
    scopes: List[str]
    rateLimit: int
    usageCount: int = 0
    lastUsedAt: Optional[datetime]
    lastUsedFrom: Optional[str]
    expiresAt: datetime
    isActive: bool
    createdAt: datetime

class APIKeyUpdate(BaseModel):
    keyName: Optional[str] = Field(None, min_length=1, max_length=100)
    scopes: Optional[List[ScopeEnum]] = None
    rateLimit: Optional[int] = Field(None, ge=1, le=10000)
    isActive: Optional[bool] = None
    
    @validator('scopes')
    def validate_scopes(cls, v):
        if v is not None and len(v) == 0:
            raise ValueError('At least one scope is required')
        return v
```

**2. api_keys/service.py** - API Key Service Implementation
```python
import secrets
import hashlib
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from fastapi import HTTPException, status

class APIKeyService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db.api_keys
        self.key_prefix = "cvp_"
    
    async def generate_api_key(self, user_id: str, key_data: Dict) -> Tuple[str, Dict]:
        """Generate a new API key and store its hash"""
        # Validate scopes
        scopes = [scope.value for scope in key_data.get("scopes", [])]
        if not scopes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one scope is required"
            )
        
        # Generate secure random key
        random_part = secrets.token_urlsafe(32)
        raw_key = f"{self.key_prefix}{random_part}"
        
        # Create hash for secure storage
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        stored_hash = f"sha256${key_hash}"
        
        # Calculate expiration
        expires_in_days = key_data.get("expiresInDays", 90)
        expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        
        # Create API key document
        api_key_doc = {
            "userId": user_id,
            "keyName": key_data["keyName"],
            "keyHash": stored_hash,
            "scopes": scopes,
            "rateLimit": key_data.get("rateLimit", 100),
            "usageCount": 0,
            "expiresAt": expires_at,
            "isActive": True,
            "createdAt": datetime.utcnow(),
            "lastUsedAt": None,
            "lastUsedFrom": None
        }
        
        # Insert into database
        result = await self.collection.insert_one(api_key_doc)
        
        # Prepare response (raw key only shown once)
        response = {
            "id": str(result.inserted_id),
            "keyName": api_key_doc["keyName"],
            "apiKey": raw_key,  # Only time the raw key is exposed
            "scopes": api_key_doc["scopes"],
            "rateLimit": api_key_doc["rateLimit"],
            "expiresAt": api_key_doc["expiresAt"],
            "isActive": api_key_doc["isActive"],
            "createdAt": api_key_doc["createdAt"]
        }
        
        return raw_key, response
    
    async def validate_api_key(self, api_key: str, client_ip: Optional[str] = None) -> Optional[Dict]:
        """Validate an API key and return user context if valid"""
        if not api_key or not api_key.startswith(self.key_prefix):
            return None
        
        # Hash the provided key
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        stored_hash = f"sha256${key_hash}"
        
        # Find the key in database
        key_doc = await self.collection.find_one({
            "keyHash": stored_hash,
            "isActive": True,
            "expiresAt": {"$gt": datetime.utcnow()}
        })
        
        if not key_doc:
            return None
        
        # Update usage statistics
        update_data = {
            "$inc": {"usageCount": 1},
            "$set": {"lastUsedAt": datetime.utcnow()}
        }
        
        if client_ip:
            update_data["$set"]["lastUsedFrom"] = client_ip
        
        await self.collection.update_one(
            {"_id": key_doc["_id"]},
            update_data
        )
        
        # Return user context
        return {
            "userId": key_doc["userId"],
            "keyId": str(key_doc["_id"]),
            "scopes": key_doc.get("scopes", []),
            "rateLimit": key_doc.get("rateLimit", 100),
            "keyName": key_doc.get("keyName", "Unknown")
        }
    
    async def get_user_api_keys(self, user_id: str, include_inactive: bool = False) -> List[Dict]:
        """Get all API keys for a user"""
        query = {"userId": user_id}
        if not include_inactive:
            query["isActive"] = True
        
        cursor = self.collection.find(
            query,
            {"keyHash": 0}  # Don't return the hash
        ).sort("createdAt", -1)
        
        keys = await cursor.to_list(length=100)
        
        # Convert ObjectId to string and format dates
        for key in keys:
            key["id"] = str(key.pop("_id"))
            # Don't include the actual API key value
            
        return keys
    
    async def revoke_api_key(self, key_id: str, user_id: str, is_admin: bool = False) -> bool:
        """Revoke/disable an API key"""
        query = {"_id": ObjectId(key_id)}
        if not is_admin:
            query["userId"] = user_id
        
        result = await self.collection.update_one(
            query,
            {"$set": {"isActive": False}}
        )
        
        return result.modified_count > 0
    
    async def rotate_api_key(self, key_id: str, user_id: str) -> Optional[Dict]:
        """Generate a new key and deactivate the old one"""
        # Get the old key
        old_key = await self.collection.find_one({
            "_id": ObjectId(key_id),
            "userId": user_id,
            "isActive": True
        })
        
        if not old_key:
            return None
        
        # Deactivate old key
        await self.collection.update_one(
            {"_id": ObjectId(key_id)},
            {"$set": {"isActive": False, "rotatedAt": datetime.utcnow()}}
        )
        
        # Generate new key with same parameters
        key_data = {
            "keyName": f"{old_key.get('keyName', 'Key')} (Rotated)",
            "scopes": old_key.get("scopes", []),
            "rateLimit": old_key.get("rateLimit", 100),
            "expiresInDays": 90  # Reset expiration
        }
        
        raw_key, response = await self.generate_api_key(user_id, key_data)
        return response
    
    async def get_api_key_stats(self, user_id: str) -> Dict:
        """Get statistics for user's API keys"""
        pipeline = [
            {"$match": {"userId": user_id}},
            {"$group": {
                "_id": None,
                "totalKeys": {"$sum": 1},
                "activeKeys": {"$sum": {"$cond": [{"$eq": ["$isActive", True]}, 1, 0]}},
                "totalUsage": {"$sum": "$usageCount"},
                "avgRateLimit": {"$avg": "$rateLimit"}
            }}
        ]
        
        cursor = self.collection.aggregate(pipeline)
        stats = await cursor.to_list(length=1)
        
        return stats[0] if stats else {
            "totalKeys": 0,
            "activeKeys": 0,
            "totalUsage": 0,
            "avgRateLimit": 0
        }
```

**3. api_keys/middleware.py** - API Key Authentication Middleware
```python
from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, Dict, List
import redis
from datetime import datetime

from .service import APIKeyService

class APIKeyBearer(HTTPBearer):
    def __init__(self, auto_error: bool = True, required_scopes: Optional[List[str]] = None):
        super().__init__(auto_error=auto_error)
        self.required_scopes = required_scopes or []
    
    async def __call__(self, request: Request) -> Optional[Dict]:
        # Try to get API key from various headers
        api_key = (
            request.headers.get("X-API-Key") or
            request.headers.get("X-API-KEY") or
            request.headers.get("Api-Key")
        )
        
        # Fall back to Authorization header
        if not api_key:
            try:
                credentials: HTTPAuthorizationCredentials = await super().__call__(request)
                if credentials and credentials.scheme.lower() == "bearer":
                    # Check if it looks like an API key (starts with cvp_)
                    if credentials.credentials.startswith("cvp_"):
                        api_key = credentials.credentials
            except HTTPException:
                if self.auto_error:
                    raise
                return None
        
        if not api_key:
            if self.auto_error:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="API key or bearer token required"
                )
            return None
        
        # Get client IP for logging
        client_ip = request.client.host if request.client else "unknown"
        
        # Validate API key
        api_key_service = APIKeyService(request.app.state.db)
        user_context = await api_key_service.validate_api_key(api_key, client_ip)
        
        if not user_context:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired API key"
            )
        
        # Check rate limits
        if not await self.check_rate_limit(api_key, user_context["rateLimit"]):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "limit": user_context["rateLimit"],
                    "reset": "next hour"
                }
            )
        
        # Check required scopes
        if self.required_scopes:
            user_scopes = set(user_context.get("scopes", []))
            required_scopes = set(self.required_scopes)
            
            if not required_scopes.issubset(user_scopes):
                missing = required_scopes - user_scopes
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing required scopes: {', '.join(missing)}"
                )
        
        return user_context
    
    async def check_rate_limit(self, api_key: str, limit: int) -> bool:
        """Check if request is within rate limits using Redis"""
        try:
            # Initialize Redis client
            redis_client = redis.Redis(
                host='localhost',
                port=6379,
                decode_responses=True
            )
            
            # Create key for current hour
            current_hour = datetime.utcnow().strftime("%Y-%m-%d-%H")
            rate_key = f"rate_limit:{api_key}:{current_hour}"
            
            # Check current count
            current = redis_client.get(rate_key)
            if current and int(current) >= limit:
                return False
            
            # Increment counter with transaction
            pipe = redis_client.pipeline()
            pipe.incr(rate_key)
            pipe.expire(rate_key, 3600)  # 1 hour TTL
            pipe.execute()
            
            return True
            
        except redis.RedisError:
            # If Redis is unavailable, allow the request
            # In production, you might want to log this and/or fail differently
            return True

def require_api_key(required_scopes: Optional[List[str]] = None):
    """Dependency for endpoints requiring API key authentication"""
    return Depends(APIKeyBearer(required_scopes=required_scopes))

def require_scope(scope: str):
    """Dependency for endpoints requiring specific scope"""
    return Depends(APIKeyBearer(required_scopes=[scope]))
```

**4. api_keys/router.py** - API Key Management Endpoints
```python
from fastapi import APIRouter, Depends, HTTPException, status, Request
from typing import List, Dict, Any
from bson import ObjectId

from .models import APIKeyCreate, APIKeyResponse, APIKeyUpdate
from .service import APIKeyService
from auth.dependencies import get_current_user, require_admin

router = APIRouter(prefix="/api/v1/api-keys", tags=["api-keys"])

@router.post("/", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_data: APIKeyCreate,
    request: Request,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """
    Generate a new API key.
    
    **Important**: The `apiKey` field in the response contains the actual key value.
    This is the only time it will be shown. Store it securely.
    """
    raw_key, response = await api_key_service.generate_api_key(
        user_id=current_user["_id"],
        key_data=key_data.dict()
    )
    
    # Log the creation (in production, you might want more detailed logging)
    request.app.state.logger.info(
        f"API key created for user {current_user['_id']}: {response['keyName']}"
    )
    
    return response

@router.get("/", response_model=List[APIKeyResponse])
async def list_api_keys(
    include_inactive: bool = False,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """List all API keys for the current user"""
    keys = await api_key_service.get_user_api_keys(
        user_id=current_user["_id"],
        include_inactive=include_inactive
    )
    return keys

@router.get("/{key_id}", response_model=APIKeyResponse)
async def get_api_key(
    key_id: str,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """Get details for a specific API key (without the actual key value)"""
    # Get all user's keys
    keys = await api_key_service.get_user_api_keys(current_user["_id"], include_inactive=True)
    
    # Find the specific key
    key = next((k for k in keys if k["id"] == key_id), None)
    
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    return key

@router.put("/{key_id}", response_model=APIKeyResponse)
async def update_api_key(
    key_id: str,
    updates: APIKeyUpdate,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """Update API key metadata (name, scopes, rate limit, active status)"""
    # First, verify the key belongs to the user
    keys = await api_key_service.get_user_api_keys(current_user["_id"], include_inactive=True)
    key_exists = any(k["id"] == key_id for k in keys)
    
    if not key_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    # Update the key
    update_data = {k: v for k, v in updates.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided"
        )
    
    # Convert scopes to strings if provided
    if "scopes" in update_data:
        update_data["scopes"] = [scope.value for scope in update_data["scopes"]]
    
    result = await api_key_service.collection.update_one(
        {"_id": ObjectId(key_id), "userId": current_user["_id"]},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found or no changes made"
        )
    
    # Return updated key
    keys = await api_key_service.get_user_api_keys(current_user["_id"], include_inactive=True)
    updated_key = next((k for k in keys if k["id"] == key_id), None)
    
    return updated_key

@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: str,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """Revoke (deactivate) an API key"""
    success = await api_key_service.revoke_api_key(key_id, current_user["_id"])
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

@router.post("/{key_id}/rotate", response_model=APIKeyResponse)
async def rotate_api_key(
    key_id: str,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """Generate a new API key and deactivate the old one"""
    new_key = await api_key_service.rotate_api_key(key_id, current_user["_id"])
    
    if not new_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found or already inactive"
        )
    
    return new_key

@router.post("/validate", status_code=status.HTTP_200_OK)
async def validate_api_key(
    validation_data: Dict[str, Any],
    api_key_service: APIKeyService = Depends()
):
    """
    Validate an API key.
    
    This is a public endpoint that allows clients to check if an API key is valid
    without making an actual API call.
    """
    api_key = validation_data.get("apiKey")
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="API key is required"
        )
    
    user_context = await api_key_service.validate_api_key(api_key)
    
    if not user_context:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    # Get key details without exposing sensitive information
    key_doc = await api_key_service.collection.find_one(
        {"_id": ObjectId(user_context["keyId"])},
        {"keyHash": 0}
    )
    
    if not key_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    # Calculate days until expiration
    expires_at = key_doc.get("expiresAt")
    days_until_expiry = None
    if expires_at:
        days_until_expiry = (expires_at - datetime.utcnow()).days
    
    return {
        "valid": True,
        "keyName": key_doc.get("keyName"),
        "scopes": key_doc.get("scopes", []),
        "rateLimit": key_doc.get("rateLimit", 100),
        "usageCount": key_doc.get("usageCount", 0),
        "expiresInDays": days_until_expiry,
        "lastUsedAt": key_doc.get("lastUsedAt"),
        "isActive": key_doc.get("isActive", False)
    }

@router.get("/stats/usage", status_code=status.HTTP_200_OK)
async def get_api_key_usage_stats(
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(get_current_user)
):
    """Get usage statistics for the current user's API keys"""
    stats = await api_key_service.get_api_key_stats(current_user["_id"])
    return stats

# ===== ADMIN ENDPOINTS =====

@router.get("/admin/all", response_model=List[Dict])
async def get_all_api_keys_admin(
    limit: int = 100,
    skip: int = 0,
    active_only: bool = True,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(require_admin)
):
    """Get all API keys in the system (admin only)"""
    query = {}
    if active_only:
        query["isActive"] = True
    
    cursor = api_key_service.collection.find(
        query,
        {"keyHash": 0}
    ).sort("createdAt", -1).skip(skip).limit(limit)
    
    keys = await cursor.to_list(length=limit)
    
    # Format keys
    for key in keys:
        key["id"] = str(key.pop("_id"))
        key["userId"] = str(key.get("userId", ""))
    
    return keys

@router.get("/admin/user/{user_id}", response_model=List[APIKeyResponse])
async def get_user_api_keys_admin(
    user_id: str,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(require_admin)
):
    """Get API keys for a specific user (admin only)"""
    keys = await api_key_service.get_user_api_keys(user_id, include_inactive=True)
    return keys

@router.post("/admin/user/{user_id}", response_model=APIKeyResponse)
async def create_api_key_for_user_admin(
    user_id: str,
    key_data: APIKeyCreate,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(require_admin)
):
    """Generate an API key for a specific user (admin only)"""
    raw_key, response = await api_key_service.generate_api_key(user_id, key_data.dict())
    return response

@router.delete("/admin/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key_admin(
    key_id: str,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(require_admin)
):
    """Revoke any API key (admin only)"""
    success = await api_key_service.revoke_api_key(key_id, "", is_admin=True)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

@router.get("/admin/analytics", status_code=status.HTTP_200_OK)
async def get_api_key_analytics_admin(
    days: int = 30,
    api_key_service: APIKeyService = Depends(),
    current_user: Dict = Depends(require_admin)
):
    """Get API key usage analytics (admin only)"""
    pipeline = [
        {
            "$match": {
                "createdAt": {
                    "$gte": datetime.utcnow() - timedelta(days=days)
                }
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {
                        "format": "%Y-%m-%d",
                        "date": "$createdAt"
                    }
                },
                "keysCreated": {"$sum": 1},
                "activeKeys": {
                    "$sum": {"$cond": [{"$eq": ["$isActive", True]}, 1, 0]}
                },
                "totalUsage": {"$sum": "$usageCount"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    cursor = api_key_service.collection.aggregate(pipeline)
    analytics = await cursor.to_list(length=days)
    
    return {
        "periodDays": days,
        "analytics": analytics,
        "summary": {
            "totalKeys": await api_key_service.collection.count_documents({}),
            "activeKeys": await api_key_service.collection.count_documents({"isActive": True}),
            "expiredKeys": await api_key_service.collection.count_documents({
                "expiresAt": {"$lt": datetime.utcnow()},
                "isActive": True
            })
        }
    }
```

**5. routers/course_contents.py** - Course Content Management with API Key Support
```python
from fastapi import APIRouter, Depends, HTTPException, Query, Header, status
from typing import List, Optional, Dict, Any
from datetime import datetime

from models.course_content import CourseContent, CourseContentCreate, CourseContentUpdate
from services.course_content_service import CourseContentService
from auth.dependencies import get_current_user, require_admin, require_instructor
from api_keys.middleware import APIKeyBearer, require_scope
from utils.etag import generate_etag, verify_etag

router = APIRouter(prefix="/api/v1/course-contents", tags=["course-contents"])

@router.get("/", response_model=List[CourseContent])
async def get_course_contents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    course_id: Optional[str] = None,
    fields: Optional[str] = None,
    preset: Optional[str] = None,
    service: CourseContentService = Depends(),
    # Support both JWT and API key authentication
    current_user: Optional[Dict] = Depends(get_current_user, use_cache=False),
    api_key_context: Optional[Dict] = Depends(APIKeyBearer(auto_error=False))
):
    """
    Get all course contents with optional filtering and field projection.
    
    Supports both JWT authentication and API key authentication.
    API keys require the 'content:read' scope.
    """
    # Determine user context from either JWT or API key
    user_context = current_user if current_user else api_key_context
    
    if not user_context:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    
    # Check scope for API key users
    if api_key_context and "content:read" not in api_key_context.get("scopes", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions. Required scope: content:read"
        )
    
    projection = service.build_projection(fields, preset)
    query = {}
    if course_id:
        query["courseId"] = course_id
    
    contents = await service.get_contents(query, skip, limit, projection)
    return contents

@router.get("/search/transcript", response_model=List[CourseContent])
async def search_transcript(
    keywords: str = Query(..., description="Comma-separated keywords"),
    course_id: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    fields: Optional[str] = None,
    preset: str = Query("search_results", description="Field preset"),
    service: CourseContentService = Depends(),
    # This endpoint requires specific scope for API key access
    user_context: Dict = Depends(APIKeyBearer(required_scopes=["content:read"]))
):
    """
    Search in lesson transcripts.
    
    **Authentication**: Requires JWT token or API key with 'content:read' scope.
    """
    keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]
    projection = service.build_projection(fields, preset)
    
    results = await service.search_in_transcript(
        keywords=keyword_list,
        course_id=course_id,
        skip=skip,
        limit=limit,
        projection=projection
    )
    return results

@router.post("/", response_model=CourseContent, status_code=status.HTTP_201_CREATED)
async def create_course_content(
    content: CourseContentCreate,
    service: CourseContentService = Depends(),
    # This endpoint only allows JWT authentication with instructor role
    current_user: Dict = Depends(require_instructor)
):
    """
    Create new course content.
    
    **Authentication**: Requires JWT token with instructor role.
    API keys cannot be used for this endpoint.
    """
    content_data = content.dict()
    content_data["created_by"] = current_user["_id"]
    content_data["created_at"] = datetime.utcnow()
    content_data["updated_at"] = content_data["created_at"]
    
    created_content = await service.create_content(content_data)
    return created_content

# API Key specific endpoints
@router.get("/api-key/accessible", response_model=List[CourseContent])
async def get_accessible_with_api_key(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseContentService = Depends(),
    # This endpoint specifically for API key access
    api_key_context: Dict = Depends(APIKeyBearer())
):
    """
    Get course contents accessible with current API key.
    
    **Authentication**: Requires API key with 'content:read' scope.
    JWT authentication is not supported for this endpoint.
    """
    # Filter based on API key scopes
    scopes = api_key_context.get("scopes", [])
    
    query = {}
    projection = {"_id": 1, "title": 1, "courseTitle": 1, "section": 1}
    
    # Apply additional fields based on scopes
    if "content:write" in scopes:
        projection["lessonTranscript"] = 1
        projection["videoFilename"] = 1
    elif "content:read" in scopes:
        projection["lessonTranscript"] = 1
    
    contents = await service.get_contents(query, skip, limit, projection)
    return contents

@router.get("/api-key/info")
async def get_api_key_content_info(
    service: CourseContentService = Depends(),
    api_key_context: Dict = Depends(APIKeyBearer())
):
    """
    Get information about what content is accessible with current API key.
    
    **Authentication**: Requires API key with any scope.
    """
    scopes = api_key_context.get("scopes", [])
    
    # Get counts based on scopes
    total_contents = await service.get_content_count({})
    
    # Get sample of accessible content
    sample_query = {}
    sample_projection = {"_id": 1, "title": 1}
    
    sample = await service.get_contents(sample_query, 0, 5, sample_projection)
    
    return {
        "keyName": api_key_context.get("keyName", "Unknown"),
        "scopes": scopes,
        "totalContentAccessible": total_contents,
        "sampleContent": sample,
        "permissions": {
            "canReadContent": "content:read" in scopes,
            "canWriteContent": "content:write" in scopes,
            "canReadCourses": "courses:read" in scopes,
            "canWriteCourses": "courses:write" in scopes
        }
    }
```

## 🐳 Docker Development

### Quick Start
```bash
# Start all services
docker-compose up --build

# View logs
docker-compose logs -f app

# Stop services
docker-compose down

# Run tests
docker-compose exec app pytest tests/

# Access MongoDB
docker-compose exec mongo mongosh
```

### Development Features
- **Hot Reload**: Code changes instantly applied
- **Volume Mounting**: Live code synchronization
- **Network Isolation**: Dedicated Docker network
- **Data Persistence**: MongoDB data preserved
- **Environment Variables**: Easy configuration management

## 🧪 Testing

### Backend Tests
```bash
# Run all tests
pytest tests/

# Test with coverage
pytest --cov=app --cov-report=html --cov-report=term tests/

# Specific test modules
pytest tests/test_auth.py -v
pytest tests/test_course_contents.py -v
pytest tests/test_api_keys.py -v
pytest tests/test_hybrid_auth.py -v

# Run tests with specific markers
pytest -m "integration" tests/
pytest -m "not slow" tests/
```

### API Testing Examples

#### Authentication Testing
```bash
# Test local authentication
curl -X POST http://localhost:8000/api/v1/auth/local/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password123"}'

# Test API key generation (requires JWT token first)
JWT_TOKEN="your_jwt_token_here"

curl -X POST http://localhost:8000/api/v1/api-keys \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "keyName": "Test Integration",
    "scopes": ["courses:read", "content:read"],
    "rateLimit": 10,
    "expiresInDays": 30
  }'
```

#### API Key Usage Testing
```bash
# Store your API key
API_KEY="cvp_live_sk_your_generated_key_here"

# Test API key validation
curl -X POST http://localhost:8000/api/v1/api-keys/validate \
  -H "Content-Type: application/json" \
  -d "{\"apiKey\": \"$API_KEY\"}"

# Use API key to access courses
curl -X GET "http://localhost:8000/api/v1/courses" \
  -H "X-API-Key: $API_KEY"

# Use API key to search content
curl -X GET "http://localhost:8000/api/v1/course-contents/search/transcript?keywords=python,machine,learning" \
  -H "X-API-Key: $API_KEY"

# Test rate limiting (make 11 requests with limit 10)
for i in {1..11}; do
  curl -s -X GET "http://localhost:8000/api/v1/courses" \
    -H "X-API-Key: $API_KEY" \
    -w "Request $i: %{http_code}\n"
done
```

#### Course Content Testing
```bash
# Test course content search with API key
curl -X GET "http://localhost:8000/api/v1/course-contents/search/transcript?keywords=python,machine,learning&preset=search_results" \
  -H "X-API-Key: $API_KEY"

# Test bulk operations (requires admin JWT token)
curl -X POST http://localhost:8000/api/v1/course-contents/bulk \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '[{"courseTitle": "Python Basics", "title": "Introduction", "section": "1"}]'
```

#### Admin API Key Management Testing
```bash
# List all API keys (admin only)
curl -X GET http://localhost:8000/api/v1/admin/api-keys \
  -H "Authorization: Bearer $ADMIN_JWT_TOKEN"

# Create API key for specific user (admin only)
curl -X POST http://localhost:8000/api/v1/admin/api-keys/user/67b3e8f2a1b2c3d4e5f67891 \
  -H "Authorization: Bearer $ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "keyName": "System Integration",
    "scopes": ["courses:read", "content:read", "analytics:read"],
    "rateLimit": 1000,
    "expiresInDays": 365
  }'
```

## 🚀 Deployment

### Production Considerations
1. **Environment Variables**: Set all required production values
2. **JWT Secret**: Use strong, randomly generated secret (32+ chars)
3. **API Key Security**: Rotate API keys regularly, use strong prefixes
4. **MongoDB**: Use replica sets for high availability
5. **Redis**: Required for rate limiting (use Redis Cluster for production)
6. **CORS**: Configure allowed origins for your frontend
7. **SSL/TLS**: Enable HTTPS in production (use reverse proxy)
8. **Rate Limiting**: Implement API rate limiting at multiple levels
9. **Load Balancing**: Use multiple application instances behind load balancer
10. **Monitoring**: Implement logging, metrics, and alerting
11. **Backup**: Regular database backups including API key collections
12. **Security**: Regular security updates and penetration testing

### Performance Optimizations
- **Database Indexing**: Create indexes on frequently queried fields
  - `api_keys.keyHash` (unique)
  - `api_keys.userId`
  - `api_keys.expiresAt`
  - `api_keys.isActive`
- **Connection Pooling**: Configure MongoDB and Redis connection pooling
- **Caching**: Implement Redis for frequent queries and rate limiting
- **CDN**: Use CDN for static assets and video content
- **Compression**: Enable response compression (gzip/brotli)
- **Pagination**: Always implement pagination for large datasets
- **Field Projection**: Use field projection to reduce payload size
- **ETag Caching**: Leverage ETag for conditional requests
- **Connection Limits**: Limit concurrent connections per API key

### Security Best Practices
1. **API Key Storage**: Store API keys as hashes, never plaintext
2. **Key Rotation**: Implement automatic key rotation every 90 days
3. **Scope Minimization**: Grant minimum necessary scopes per key
4. **Input Validation**: Validate all user inputs with Pydantic
5. **SQL/NoSQL Injection Prevention**: Use parameterized queries
6. **XSS Protection**: Sanitize user-generated content, set Content-Type headers
7. **CSRF Protection**: Implement anti-CSRF tokens for web endpoints
8. **Rate Limiting**: Prevent brute force attacks with aggressive rate limits
9. **Secure Headers**: Implement security headers (HSTS, CSP, X-Frame-Options)
10. **Audit Logging**: Log all API key usage and security-relevant events
11. **IP Whitelisting**: Optional IP restriction for sensitive API keys
12. **Regular Updates**: Keep all dependencies updated, monitor security advisories

### Monitoring & Alerting
```yaml
# Example monitoring configuration
monitoring:
  metrics:
    - api_key_usage_per_hour
    - rate_limit_violations
    - failed_authentication_attempts
    - average_response_time
    - error_rate_by_endpoint
  
  alerts:
    - high_rate_limit_violations: ">100/hour"
    - suspicious_api_key_usage: "unusual pattern detection"
    - key_expiration_soon: "<7 days"
    - high_error_rate: ">5%"
  
  logging:
    level: INFO
    format: json
    fields:
      - api_key_id
      - user_id
      - endpoint
      - response_time
      - status_code
```

## 📝 Key Features Summary

| Feature | Description | Implementation |
|---------|-------------|----------------|
| **Full CRUD Operations** | Complete Create, Read, Update, Delete | RESTful endpoints + React components |
| **Hybrid Authentication** | Local + OAuth with password setting | JWT tokens + hybrid auth service |
| **API Key Management** | Secure API key generation and validation | SHA-256 hashing + Redis rate limiting |
| **Bulk Operations** | Mass create/update operations | Batch processing with error handling |
| **Advanced Search** | Multi-field, transcript search | MongoDB regex + optimized queries |
| **Field Projection** | Selective field returns | MongoDB projection + field presets |
| **ETag Support** | Concurrent update protection | MD5 hash + conditional requests |
| **Role-based Auth** | Admin/Instructor/Moderator/Learner | JWT tokens + role middleware |
| **Scope-based Auth** | Fine-grained API key permissions | Scope validation middleware |
| **Rate Limiting** | Per-key request limiting | Redis counters + hourly windows |
| **Input Validation** | Data integrity checks | Pydantic models + custom validators |
| **Real-time Updates** | Live data synchronization | WebSocket support + cache invalidation |
| **Responsive UI** | Mobile-first design | Material-UI components + responsive layout |
| **Error Handling** | Comprehensive error management | Custom exceptions + error responses |
| **Audit Logging** | Security event tracking | MongoDB audit collection |
| **Health Monitoring** | System health checks | Comprehensive health endpoints |
| **OpenAPI Docs** | Interactive API documentation | Auto-generated from FastAPI |
| **Docker Support** | Containerized development | Docker Compose with hot reload |

## Change Log

### 2025-12-15
- **Added**: Complete API Key Management System with secure key generation and validation
- **Added**: API Key authentication middleware supporting X-API-Key and Authorization headers
- **Added**: Scope-based access control for API keys with 8+ predefined scopes
- **Added**: Rate limiting per API key using Redis with configurable limits
- **Added**: API key usage tracking, last used IP, and comprehensive analytics
- **Added**: Key rotation functionality with secure key regeneration
- **Added**: Admin management endpoints for API keys (view, create, revoke)
- **Added**: API key validation endpoint for client-side verification
- **Enhanced**: Authentication system to support both JWT and API key authentication
- **Added**: New database models for API key storage with hash-based security
- **Updated**: All API endpoints to support API key authentication where appropriate
- **Added**: Comprehensive API key testing examples and curl commands
- **Enhanced**: Security documentation with API key best practices
- **Added**: Rate limiting implementation details and examples
- **Updated**: Project structure with new `api_keys/` directory
- **Added**: Environment variables for API key configuration
- **Enhanced**: System architecture diagrams with API key components

### 2025-12-02
- **Added**: Complete OpenAPI specification integration with 200+ endpoints
- **Enhanced**: Hybrid authentication system with local + OAuth support
- **Added**: Comprehensive course content management API endpoints
- **Enhanced**: Advanced search capabilities with multiple search types
- **Added**: Bulk operations for course content management
- **Enhanced**: Field projection system with presets and custom fields
- **Added**: Complete ETag implementation for concurrency control
- **Enhanced**: Role-based access control with hierarchical permissions
- **Added**: Comprehensive continue watching and progress tracking
- **Enhanced**: Bookmarks management with search and statistics
- **Added**: Admin dashboard endpoints for user and content management
- **Enhanced**: Health monitoring and system information endpoints
- **Updated**: All API documentation with complete endpoint tables
- **Added**: Mermaid diagrams for system architecture and flows
- **Enhanced**: Security features with audit logging and token management
- **Added**: Production deployment guidelines and best practices
- **Improved**: Overall documentation organization and readability

### 2025-11-28
- **Added**: Comprehensive UML diagrams and system architecture documentation
- **Enhanced**: Project structure documentation with detailed module descriptions
- **Improved**: API endpoint documentation with complete endpoint tables
- **Added**: Database schema visualization using Mermaid.js
- **Enhanced**: Authentication flow diagrams and RBAC documentation
- **Updated**: Deployment guidelines and production considerations
- **Added**: Contributing guidelines and support information
- **Improved**: Overall readability and organization of the README

### Previous Features
- FastAPI backend with MongoDB integration
- JWT authentication with Google OAuth
- Role-based access control system
- Continue watching functionality with cross-device sync
- Advanced search across transcripts and multiple fields
- ETag support for optimistic concurrency control
- Comprehensive health monitoring
- Docker development environment
- Admin dashboard and user management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 for Python code
- Use type hints for all function signatures
- Write comprehensive tests for new features
- Update documentation for any API changes
- Include examples for new endpoints
- Follow security best practices for authentication/authorization

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
1. Check API documentation at `/docs` or `/redoc`
2. Review application logs for errors
3. Check system health endpoints: `/api/v1/health`
4. Test API key validation: `/api/v1/api-keys/validate`
5. Open an issue on GitHub with detailed reproduction steps
6. Contact: [support@example.com](mailto:support@example.com)

### Troubleshooting Common Issues

#### API Key Issues
```bash
# Key not working
curl -X POST http://localhost:8000/api/v1/api-keys/validate \
  -H "Content-Type: application/json" \
  -d '{"apiKey": "your_key_here"}'

# Check if key is expired or revoked
# Generate new key if needed
```

#### Authentication Issues
```bash
# Test authentication endpoint
curl -X POST http://localhost:8000/api/v1/auth/local/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password123"}'

# Check token validity
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer your_token_here"
```

#### Database Issues
```bash
# Check database connection
curl -X GET http://localhost:8000/api/v1/health/database

# Check MongoDB directly
docker-compose exec mongo mongosh --eval "db.runCommand({ping: 1})"
```

