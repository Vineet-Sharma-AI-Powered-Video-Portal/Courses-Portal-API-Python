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


