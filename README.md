
# Course Video Portal API

A FastAPI-based REST API for managing course videos, content, and section assets with MongoDB, featuring authentication, role-based access control, and comprehensive user engagement features.

## 🚀 Features

- **Course Management**: Full CRUD operations for courses, content, and assets
- **Authentication & Authorization**: JWT-based auth with Google OAuth and role-based access control
- **User Engagement**: Continue watching progress, bookmarks, and user preferences
- **Search & Discovery**: Advanced search across transcripts and multiple fields
- **ETag Support**: Optimistic concurrency control for atomic updates
- **Health Monitoring**: Comprehensive system and application health checks
- **Device Detection**: Cross-device progress synchronization
- **Admin Dashboard**: User management and platform analytics

## 🏗️ System Architecture

### High-Level Architecture
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Frontend      │    │   FastAPI API    │    │   MongoDB       │
│   (React/Next)  │◄──►│   Gateway        │◄──►│   Database      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │   External       │
                       │   Auth Providers │
                       │   (Google OAuth) │
                       └──────────────────┘
```

### Database Schema Overview
```mermaid
erDiagram
    USERS ||--o{ CONTINUE_WATCHING : has
    USERS ||--o{ SECTION_BOOKMARKS : creates
    COURSES ||--o{ COURSE_CONTENTS : contains
    COURSES ||--o{ COURSE_SECTION_ASSETS : has
    COURSES ||--o{ CONTINUE_WATCHING : referenced_in
    COURSE_CONTENTS ||--o{ CONTINUE_WATCHING : watched_as
    COURSE_CONTENTS ||--o{ SECTION_BOOKMARKS : bookmarked_in
    
    USERS {
        string _id PK
        string email
        string name
        string provider
        array roles
        boolean is_active
        boolean is_admin
        datetime created_at
        datetime updated_at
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

## 📁 Project Structure

```
.
├── auth/                    # Authentication & Authorization
│   ├── config.py           # Auth configuration and environment settings
│   ├── dependencies.py     # FastAPI dependencies for auth
│   ├── models.py           # User and token data models
│   ├── roles.py            # Role-based access control utilities
│   └── service.py          # Authentication business logic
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
│   ├── auth.py            # Authentication routes
│   ├── continue_watching.py
│   ├── course_contents.py
│   ├── course_section_assets.py
│   ├── courses.py
│   ├── health.py
│   └── section_bookmarks.py
├── services/              # Business logic layer
│   ├── continue_watching_service.py
│   ├── course_content_service.py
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

### Docker Development
```bash
docker-compose up --build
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

# Authentication
AUTH_ENABLED=true
GOOGLE_OAUTH_CLIENT_ID=your-google-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-google-client-secret
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback

# Feature Flags
CONTINUE_WATCHING_ENABLED=true
BOOKMARKS_ENABLED=true
ADMIN_FEATURES_ENABLED=true
```

## 📚 API Documentation

### Base URL
- **Development**: `http://localhost:8000`
- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **Redoc**: `http://localhost:8000/redoc`

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/auth/{provider}/login` | Initiate OAuth login |
| `GET` | `/auth/{provider}/callback` | OAuth callback handler |
| `POST` | `/auth/refresh` | Refresh access token |
| `POST` | `/auth/revoke` | Revoke all user tokens |
| `GET` | `/auth/me` | Get current user info |
| `GET` | `/auth/status` | Check auth system status |

### Course Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/courses` | List all courses |
| `GET` | `/courses/{id}` | Get course by ID |
| `POST` | `/courses` | Create new course |
| `PUT` | `/courses/{id}` | Update course |
| `DELETE` | `/courses/{id}` | Delete course |

### Content & Search

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/course-contents` | List all course contents |
| `GET` | `/course-contents/{id}` | Get content by ID |
| `GET` | `/course-contents/search/transcript` | Search in transcripts |
| `GET` | `/course-contents/search/multi-field` | Multi-field search |
| `POST` | `/course-contents/search/advanced` | Advanced search |

### User Features

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/continue-watching` | Get user's continue watching |
| `POST` | `/continue-watching` | Update watch progress |
| `GET` | `/bookmarks` | Get user's bookmarks |
| `POST` | `/bookmarks` | Create bookmark |
| `GET` | `/bookmarks/stats` | Get bookmark statistics |

### Admin Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/admin/users` | List all users |
| `PUT` | `/admin/users/{id}/roles` | Update user roles |
| `GET` | `/admin/continue-watching` | All watch progress |
| `DELETE` | `/admin/courses/{id}` | Admin course deletion |

## 🔐 Authentication & Authorization

### Role-Based Access Control
The system implements four main roles:

- **learner**: Default role for all users
- **moderator**: Can manage content and moderate users
- **instructor**: Can create and manage courses
- **admin**: Full system access

### Authentication Flow
```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Google
    participant MongoDB

    Client->>API: GET /auth/google/login
    API->>Client: 302 Redirect to Google
    Client->>Google: Authenticate user
    Google->>Client: 302 Redirect with code
    Client->>API: GET /callback?code=xyz
    API->>Google: Exchange code for tokens
    Google->>API: User profile + tokens
    API->>MongoDB: Create/update user
    API->>Client: JWT tokens + user data
```

## 🔄 ETag & Concurrency Control

The API implements ETags for optimistic concurrency control:

```python
# Example: Update with ETag verification
PUT /api/v1/courses/abc123
If-Match: "etag-value"
Content-Type: application/json

{
  "title": "Updated Course Title"
}
```

**Response Codes:**
- `200 OK`: Update successful
- `412 Precondition Failed`: ETag mismatch
- `404 Not Found`: Resource not found

## 🔍 Advanced Search Features

### Transcript Search
Search across lesson transcripts with multiple keywords:
```http
GET /api/v1/course-contents/search/transcript?keywords=python,machine,learning
```

### Field Projection
Control returned fields for performance:
```http
GET /api/v1/course-contents?fields=title,section,videoFilename&preset=minimal
```

### Available Presets
- `minimal`: Core identifiers only
- `basic`: Essential course info
- `transcript`: Focus on searchable content
- `search_results`: Optimized for search UIs

## 🎯 Continue Watching Feature

Netflix-style progress tracking across devices:

- **Progress Synchronization**: Seamless cross-device experience
- **Device Detection**: Automatic device information capture
- **Watch Statistics**: User engagement analytics
- **Resume Points**: Precise video position tracking

## 🐳 Docker Development

### Quick Start
```bash
# Start all services
docker-compose up --build

# View logs
docker-compose logs -f app

# Stop services
docker-compose down
```

### Development Features
- **Hot Reload**: Code changes instantly applied
- **Volume Mounting**: Live code synchronization
- **Network Isolation**: Dedicated Docker network
- **Data Persistence**: MongoDB data preserved

## 🩺 Health Monitoring

Comprehensive health checks with system metrics:

```bash
# Basic health check
curl http://localhost:8000/api/v1/health/basic

# Comprehensive system info
curl http://localhost:8000/api/v1/health

# Database status only
curl http://localhost:8000/api/v1/health/database
```

## 🧪 Testing

```bash
# Run tests
pytest tests/

# Test with coverage
pytest --cov=app tests/

# Specific test module
pytest tests/test_auth.py -v
```

## 📊 Monitoring & Logging

### Log Levels
- `DEBUG`: Detailed development information
- `INFO`: General application events
- `WARNING`: Notable but handled events
- `ERROR`: Runtime errors that need attention

### Access Logs
All API requests are logged with:
- Timestamp
- HTTP method and endpoint
- Response status
- User agent
- Processing time

## 🔧 Utility Features

### Device Detection
Automatic device information from user agents:
- Platform detection (Windows, macOS, iOS, Android)
- Browser identification
- Device type classification (Mobile, Tablet, Desktop)

### System Information
Comprehensive system metrics collection:
- CPU usage and load averages
- Memory consumption (virtual + swap)
- Disk I/O and usage statistics
- Network interface monitoring
- GPU utilization (when available)

## 🚀 Deployment

### Production Considerations
1. **Environment Variables**: Set all required production values
2. **JWT Secret**: Use strong, randomly generated secret
3. **MongoDB**: Use replica sets for high availability
4. **CORS**: Configure allowed origins for your frontend
5. **SSL/TLS**: Enable HTTPS in production

### Performance Optimizations
- Database connection pooling
- ETag-based caching
- Field projection for reduced payloads
- MongoDB indexing on frequently queried fields

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
1. Check API documentation at `/docs`
2. Review application logs
3. Check system health endpoints
4. Open an issue on GitHub

---

## Change Log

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
```