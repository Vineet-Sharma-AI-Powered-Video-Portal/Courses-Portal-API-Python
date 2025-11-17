# Course Video Portal API

A FastAPI-based REST API for managing course videos, content, and section assets with MongoDB.

## Features

- CRUD operations for Courses, Course Contents, and Course Section Assets
- MongoDB integration with connection pooling
- CORS enabled
- Environment-based configuration
- Comprehensive logging
- Input validation with Pydantic models

## Setup

### Install dependencies
``` 
pip install -r requirements.txt 
```

### Update .env with your MongoDB connection details:
``` 
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner
LOG_LEVEL=INFO
```

### Running the Server
``` 
python server.py
```

# API Documentation
* API URI: http://localhost:8000
* Swagger UI: http://localhost:8000/docs
* ReDoc: http://localhost:8000/redoc

# API Endpoints
## Courses
* GET /api/v1/courses - List all courses
* GET /api/v1/courses/{id} - Get course by ID
* POST /api/v1/courses - Create a new course
* PUT /api/v1/courses/{id} - Update a course
* DELETE /api/v1/courses/{id} - Delete a course
* GET /api/v1/courses/search/{query} - Search courses

## Course Contents
* GET /api/v1/course-contents - List all course contents
* GET /api/v1/course-contents/{id} - Get course content by ID
* GET /api/v1/courses/{course_id}/contents - Get contents by course
* POST /api/v1/course-contents - Create new course content
* PUT /api/v1/course-contents/{id} - Update course content
* DELETE /api/v1/course-contents/{id} - Delete course content

## Course Section Assets
* GET /api/v1/course-section-assets - List all section assets
* GET /api/v1/course-section-assets/{id} - Get section assets by ID
* GET /api/v1/courses/{course_id}/section-assets - Get section assets by course
* POST /api/v1/course-section-assets - Create new section assets
* PUT /api/v1/course-section-assets/{id} - Update section assets
* DELETE /api/v1/course-section-assets/{id} - Delete section assets

# Logging
Logs are written to logs.txt and printed to console. Log level can be configured via LOG_LEVEL environment variable.

# Docker setup for local development with hot-reload
## Dockerfile

* Python 3.9-slim: Lightweight base image
* PYTHONUNBUFFERED=1: Ensures Python output is sent straight to terminal
* Volume mount: /app directory is mounted for live code changes
* CMD with --reload: Enables FastAPI's hot-reload feature

## docker-compose.yml

* Volume mounting: ```.:/app``` syncs local code with container
* Service networking: Uses Docker's internal DNS (```mongodb``` hostname)
* Port mapping: Exposes both app (8000) and MongoDB (27017)
* Data persistence: Named volume mongodb_data preserves database



# Development workflow (With Docker):
* Make code changes locally
* Changes automatically reflect in running container (hot-reload)
* No need to rebuild or restart containers

## Start the application:
```
docker-compose up --build
```
## Key Benefits
* Hot-reload: Code changes instantly reflected without container rebuild
* Isolated environment: Consistent development setup across machines
* Service discovery: App automatically connects to MongoDB using service name
* Data persistence: Database survives container restarts
* Easy debugging: Access both app logs and database directly


# OpentID and Google Authentication
## Setup Instructions
* Create a Google OAuth App:
* Go to Google Cloud Console
* Create a new project or select existing one
* Enable Google+ API
* Create OAuth 2.0 credentials
* Save OAuth client secret JSON locally (Starting in June 2025, you will no longer be able to view or download the client secret once you close this dialog. Make sure you have copied or downloaded the information below and securely stored it.) 
* Add http://localhost:8000/api/v1/auth/google/callback to authorized redirect URIs
* Update ```.env``` file
* Update ```docker-compose.yml``` file

## Authentication Flow
1. Initiate Login: GET /api/v1/auth/google/login
2. Google OAuth: User authenticates with Google
3. Callback: Google redirects to /api/v1/auth/google/callback
4. Token Exchange: Backend exchanges code for user profile
5. JWT Issuance: Backend creates JWT token and returns to client
6. API Access: Client includes JWT in Authorization: Bearer <token> header

## Protected Endpoints Example
```
from auth.dependencies import get_current_active_user

@router.get("/protected-route")
async def protected_route(current_user: dict = Depends(get_current_active_user)):
    return {"message": "This is protected", "user": current_user}
```

# Authentication Feature Flag
## Enable/Disable Authentication in .env
```
AUTH_ENABLED=true
```

## Test the Feature
Check authentication status:
```
bash
curl http://localhost:8000/api/v1/auth/status
```
### 1. With AUTH_ENABLED=true:
* All routes require JWT tokens
* OAuth endpoints work normally
* Unauthorized requests get 401 errors

### 2. With AUTH_ENABLED=false:
* All routes are publicly accessible
* OAuth endpoints return "Authentication is disabled" message
* Dummy user is automatically provided to routes

## Key Features
✅ Environment-controlled: Toggle auth with AUTH_ENABLED environment variable

✅ Backward compatible: All existing code works without changes

✅ Smart dependencies: Routes automatically adapt to auth setting

✅ Informative: API docs and responses show current auth status

✅ Secure defaults: Authentication enabled by default

✅ No code changes: Just update .env file to toggle

## Usage Examples
### 1. Refresh Tokens (Form data)

```POST /api/v1/auth/refresh
Content-Type: application/x-www-form-urlencoded

refresh_token=your_refresh_token_here
```
### 2. Refresh Tokens (JSON body)
```
POST /api/v1/auth/refresh-json
Content-Type: application/json

{
  "refresh_token": "your_refresh_token_here"
}
```
### 3. Revoke All Tokens

```POST /api/v1/auth/revoke
Authorization: Bearer <access_token>
```
### 4. Get Token Information
```
GET /api/v1/auth/token-info
Authorization: Bearer <access_token>
```
### 5. OAuth Login (Now returns both tokens)
```
GET /api/v1/auth/google/login

# After OAuth flow, returns:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": { ... }
}
```
## Sample Token Refresh Flow
### Step 1: Initial Authentication

```
* User logs in via OAuth
GET /api/v1/auth/google/login

# Response includes both tokens
{
  "access_token": "access_token_123",
  "refresh_token": "refresh_token_456", 
  "token_type": "bearer",
  "expires_in": 1800,
  "user": { ... }
}
```
### Step 2: Access Token Expires

```# API returns 401 when access token expires
GET /api/v1/courses
# Response: 401 Unauthorized
Step 3: Refresh Tokens
bash
# Use refresh token to get new tokens
POST /api/v1/auth/refresh
Content-Type: application/x-www-form-urlencoded

refresh_token=refresh_token_456

# Response with new tokens
{
  "access_token": "new_access_token_789",
  "refresh_token": "new_refresh_token_abc",
  "token_type": "bearer", 
  "expires_in": 1800,
  "user": { ... }
}
```

### Step 4: Continue with New Tokens

```# Use new access token for API calls
GET /api/v1/courses
Authorization: Bearer new_access_token_789

```

### Key Features
✅ Token Refresh Endpoint: /auth/refresh and /auth/refresh-json

✅ Dual Token System: Access tokens (short-lived) + Refresh tokens (long-lived)

✅ Secure Token Verification: Separate verification for access vs refresh tokens

✅ Token Revocation: Ability to revoke all tokens for a user

✅ Token Information: Endpoint to inspect token details

✅ Flexible Input: Support for both form data and JSON requests

✅ Proper Error Handling: Clear error messages for various failure scenarios

✅ Security Best Practices: Refresh tokens are long-lived but can be revoked

✅ Backward Compatible: Existing OAuth flow now returns both tokens


# ETag functionality for atomic updates with proper HTTP status codes.

## [ETag functionality for atomic updates README](README_ETag.md)

## HTTP Status Codes Implementation
The ETag implementation uses these HTTP status codes:

* 200 OK: Successful GET, PUT, PATCH without ETag
* 201 Created: Successful POST with Location header
* 304 Not Modified: Can be implemented for conditional GET with If-None-Match
* 412 Precondition Failed: ETag mismatch in If-Match header
* 404 Not Found: Resource not found
* 400 Bad Request: Invalid data

## Key Features Implemented
✅ Complete ETag support for all three resources (courses, course_contents, course_section_assets)

✅ Atomic updates with If-Match header verification

✅ Conditional GET with If-None-Match header (304 Not Modified)

✅ HEAD requests for metadata retrieval

✅ Proper HTTP status codes for all scenarios

✅ Consistent API pattern across all resources

✅ Cache control headers for proper client caching

✅ ETag Generation: MD5 hash of content + timestamp

✅ Conditional Operations: PUT, PATCH, DELETE with ETag

✅ Proper HTTP Status Codes: 412 for precondition failures


## Usage Examples
### 1. Get resource with ETag
```
GET /api/v1/course-contents/690e3aeba665142da640b72c123

# Response includes: ETag: "abc123"
 cache-control: must-revalidate 
 content-length: 9115 
 content-type: application/json 
 date: Sun,09 Nov 2025 17:20:13 GMT 
 etag: "c396530a17019954a51cf860dfc73adc" 
 server: uvicorn 
 
```


### 2. Atomic update with ETag
```
'PUT' \
  'http://localhost:8000/api/v1/course-contents/690e3aeba665142da640b72c' \
  -H 'accept: application/json' \
  -H 'If-Match: c396530a17019954a51cf860dfc73adc' \
  -H 'Content-Type: application/json' \
  -d '{
  "lessonImg":"img URL11"
}'

# Response Header includes: ETag: "8b245dd2b75beca344e0e9c412a4787f"
    access-control-allow-credentials: true 
    content-length: 9116 
    content-type: application/json 
    date: Sun,09 Nov 2025 17:21:38 GMT 
    etag: "8b245dd2b75beca344e0e9c412a4787f" 
    server: uvicorn 


# Response with invalid ETag: "8b245dd2b75beca344e0e9c42a4787f"
# Response Body 
{
  "detail": "Precondition Failed - Resource has been modified"
}
Response Header
    access-control-allow-credentials: true 
    content-length: 61 
    content-type: application/json 
    date: Sun,09 Nov 2025 17:37:06 GMT 
    server: uvicorn 
```

### 3. Conditional delete with ETag
```
    DELETE /api/v1/course-contents/690e3aeba665142da640b72c123
    If-Match: "8b245dd2b75beca344e0e9c42a4787f"
```


### 4. HEAD request to get ETag
```
    HEAD /api/v1/courses/8b245dd2b75beca344e0e9c42a4787f

    # Response includes ETag header
        cache-control: must-revalidate 
        content-length: 0 
        date: Sun,09 Nov 2025 17:42:04 GMT 
        etag: "48724e956394b9b1029d7179663a2183" 
        server: uvicorn 
```


# Content Search functionality
## Usage Examples
### 1. Field Presets
```
    # Minimal fields
    GET /api/v1/course-contents?preset=minimal


    # Transcript-focused fields
    GET /api/v1/course-contents?preset=transcript

    # Search results (optimized for search)
    GET /api/v1/course-contents/search/transcript?keywords=python&preset=search_results
```

### 2. Custom Field Selection

```
    # Include specific fields
    GET /api/v1/course-contents?fields=title,section,videoFilename

    # Exclude specific fields
    GET /api/v1/course-contents?fields=-lessonTranscript,-lessonDescription

    # Mixed include/exclude
    GET /api/v1/course-contents?fields=title,section,-_id,-createdAt

```

### 3. Search with Field Limiting

```
    # Search with minimal fields

    GET /api/v1/course-contents/search/transcript?keywords=machine,learning&fields=title,section,courseTitle

    # Multi-field search with custom return fields
    GET /api/v1/course-contents/search/multi-field?query=python&return_fields=title,section,lessonTranscript

```
### 4. Advanced Search with Field Control

```
    POST /api/v1/course-contents/search/advanced?fields=title,section,courseTitle,fileSizeBytes
    Content-Type: application/json

    {
    "transcript_keywords": ["machine", "learning"],
    "min_file_size": 1000000
    }

```

### 5. Get Available Presets

```
GET /api/v1/course-contents/fields/presets

```

### Available Field Presets
* minimal: ["_id", "title", "section", "courseId"]

* basic: ["_id", "title", "section", "courseTitle", "videoFilename", "fileSizeBytes"]

* transcript: ["_id", "title", "section", "lessonTranscript", "courseTitle"]

* list: ["_id", "title", "section", "courseTitle", "lessonCount", "videoFilename"]

* search_results: ["_id", "title", "section", "courseTitle", "lessonTranscript", "videoFilename"]

* full: All fields (default)

### Key Features
✅ Field Presets: Predefined field sets for common use cases

✅ Custom Field Selection: Include/exclude specific fields

✅ Field Exclusion: Use -field_name to exclude fields

✅ Database-Level Optimization: MongoDB projection for efficient queries

✅ Nested Field Support: Support for nested field selection

✅ Backward Compatible: Default behavior returns all fields

✅ Performance: Reduced data transfer and processing

✅ Flexible API: Works with all search endpoints

# Comprehensive Health Check

## Updated requirements.txt

```
fastapi==0.104.1
uvicorn==0.24.0
pymongo==4.5.0
python-dotenv==1.0.0
python-multipart==0.0.6
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
authlib==1.3.0
httpx==0.27.0
python-social-auth==0.3.6
PyJWT==2.8.0
psutil==5.9.6
gpustat==1.1.0
netifaces==0.11.0
```

## Usage Examples
### 1. Comprehensive Health Check

```GET /health```

Returns complete system information including:

* CPU usage, cores, frequency, load average
* Memory usage (virtual and swap)
* Disk usage and I/O statistics
* Network interfaces and traffic
* GPU information (if available)
* Process-specific metrics
* Docker container info
* Database connection status

### 2. Basic Health Check
```
GET /health/basic
Returns minimal health information.
```
### 3. System Information Only
```
GET /health/system
Returns only system hardware information.
```
4. Database Health Only
```
GET /health/database
Returns only database connection and statistics.
```

# Continue Watching API - Complete Guide

A comprehensive Continue Watching functionality similar to Netflix/YouTube with cross-devi

* ## [Continue Watching API README](README_Continue_Watching.md)

# Admin Functionality

* ## [Admin Functionality README](README_Admin_Features.md)
