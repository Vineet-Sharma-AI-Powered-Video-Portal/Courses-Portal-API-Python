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

## Tenant with OAuth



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