# Course Content Management System - Implementation Guide

## 📋 Table of Contents
- [System Architecture](#system-architecture)
- [Database Schema](#database-schema)
- [API Endpoints](#api-endpoints)
- [Entity Relationships](#entity-relationships)
- [ETag Implementation](#etag-implementation)
- [Authentication & Authorization](#authentication--authorization)
- [Search Features](#search-features)
- [Field Projection System](#field-projection-system)
- [Error Handling](#error-handling)
- [Development Setup](#development-setup)

## 🏗️ System Architecture

```mermaid
graph TB
    CLIENT[Client Frontend] --> ROUTER[FastAPI Router]
    ROUTER --> AUTH[Authentication Middleware]
    AUTH --> SERVICE[CourseContentService]
    SERVICE --> DB[(MongoDB)]
    
    ROUTER --> VALIDATION[Input Validation]
    ROUTER --> ETAG[ETag Handler]
    SERVICE --> CACHE[ETag Cache]
    SERVICE --> SEARCH[Search Engine]
    
    subgraph "Admin Features"
        ADMIN[Admin Panel] --> ROUTER
        BULK[Bulk Operations] --> SERVICE
        AUDIT[Audit Logger] --> SERVICE
    end
    
    style ROUTER fill:#e1f5fe
    style SERVICE fill:#f3e5f5
    style DB fill:#e8f5e8
```

## 🗄️ Database Schema

```mermaid
erDiagram
    COURSE_CONTENT {
        ObjectId _id
        string courseTitle
        string title
        string section
        string videoFilename
        int fileSizeBytes
        string lessonDescription
        int lessonCount
        string lessonImg
        string topicThumb
        string lessonTranscript
        int sectionDocs
        int sectionPDF
        int sectionAssets
        boolean isYouTube
        string youTubePlayListURL
        string youTubeURL
        ObjectId courseId
        datetime createdAt
        datetime updatedAt
    }
    
    COURSE {
        ObjectId _id
        string key
        string title
    }
    
    COURSE_CONTENT }o--|| COURSE : belongs_to
```

## 🌐 API Endpoints

```mermaid
graph LR
    subgraph "CRUD Operations"
        A1[POST /course-contents] --> Create
        A2[GET /course-contents] --> ReadAll
        A3[GET /course-contents/:id] --> ReadOne
        A4[PUT /course-contents/:id] --> UpdateFull
        A5[PATCH /course-contents/:id] --> UpdatePartial
        A6[DELETE /course-contents/:id] --> Delete
    end
    
    subgraph "Bulk Operations"
        B1[POST /course-contents/bulk] --> BulkCreate
        B2[PUT /course-contents/bulk] --> BulkUpdate
    end
    
    subgraph "Search Operations"
        C1[GET /search/transcript] --> TranscriptSearch
        C2[GET /search/multi-field] --> MultiFieldSearch
        C3[POST /search/advanced] --> AdvancedSearch
    end
    
    subgraph "Utility Endpoints"
        D1[HEAD /course-contents/:id] --> Head
        D2[GET /fields/presets] --> FieldPresets
        D3[GET /courses/:id/contents] --> ByCourse
    end
    
    style Create fill:#c8e6c9
    style ReadAll fill:#bbdefb
    style ReadOne fill:#bbdefb
    style UpdateFull fill:#fff9c4
    style UpdatePartial fill:#fff9c4
    style Delete fill:#ffcdd2
```

## 🔗 Entity Relationships

```mermaid
classDiagram
    class CourseContentModel {
        +create_content(data: Dict) Dict
        +update_content(data: Dict) Dict
        +serialize_content(doc: Dict) Dict
        +serialize_content_list(docs: List) List
    }
    
    class CourseContentService {
        -collection: MongoCollection
        +get_all_contents() List
        +get_content_by_id() Dict
        +create_content() Dict
        +update_content() Dict
        +delete_content() bool
        +search_in_transcript() List
        +search_in_multiple_fields() List
        +advanced_search() List
        -_build_projection() Dict
        -_filter_fields() Dict
    }
    
    class CourseContentRouter {
        +get_course_contents()
        +create_course_content()
        +update_course_content()
        +delete_course_content()
        +bulk_create_course_contents()
        +bulk_update_course_contents()
        +search_in_transcript()
        +search_in_multiple_fields()
        +advanced_search()
    }
    
    CourseContentRouter --> CourseContentService : uses
    CourseContentService --> CourseContentModel : uses
```

## 🔄 ETag Implementation

```mermaid
sequenceDiagram
    participant C as Client
    participant R as Router
    participant S as Service
    participant D as Database
    
    Note over C,S: GET Request with ETag
    C->>R: GET /course-contents/123
    R->>S: get_content_with_etag(123)
    S->>D: find_one({_id: 123})
    D-->>S: content_data
    S-->>R: content + etag
    R-->>C: 200 OK + ETag header
    
    Note over C,S: Conditional GET with If-None-Match
    C->>R: GET /course-contents/123<br/>If-None-Match: "etag123"
    R->>S: get_content_with_etag(123)
    S->>D: find_one({_id: 123})
    D-->>S: content_data
    S->>S: verify_etag(content, "etag123")
    S-->>R: 304 Not Modified
    R-->>C: 304 Not Modified
    
    Note over C,S: PUT Request with ETag Validation
    C->>R: PUT /course-contents/123<br/>If-Match: "etag123"
    R->>S: atomic_update_content(123, data, "etag123")
    S->>D: find_one({_id: 123})
    D-->>S: current_content
    S->>S: verify_etag(current_content, "etag123")
    alt ETag matches
        S->>D: update_one({_id: 123})
        D-->>S: success
        S-->>R: updated_content
        R-->>C: 200 OK + new ETag
    else ETag mismatch
        S-->>R: precondition_failed
        R-->>C: 412 Precondition Failed
    end
```

## 🔐 Authentication & Authorization

```mermaid
graph TB
    REQ[Request] --> AUTH[Auth Middleware]
    AUTH -->|No Token| UNAUTH[401 Unauthorized]
    AUTH -->|Invalid Token| FORBIDDEN[403 Forbidden]
    AUTH -->|Valid Token| DECODE[JWT Decode]
    DECODE --> ROLE[Role Check]
    
    subgraph "Public Endpoints"
        P1[GET /course-contents]
        P2[GET /course-contents/:id]
        P3[GET /search/*]
        P4[HEAD /course-contents/:id]
    end
    
    subgraph "Admin Endpoints"
        A1[POST /course-contents]
        A2[PUT/PATCH /course-contents/:id]
        A3[DELETE /course-contents/:id]
        A4[POST/PUT /course-contents/bulk]
    end
    
    ROLE -->|User Role| P1
    ROLE -->|User Role| P2
    ROLE -->|User Role| P3
    ROLE -->|User Role| P4
    ROLE -->|Admin Role| A1
    ROLE -->|Admin Role| A2
    ROLE -->|Admin Role| A3
    ROLE -->|Admin Role| A4
    
    style A1 fill:#ffebee
    style A2 fill:#ffebee
    style A3 fill:#ffebee
    style A4 fill:#ffebee
```

## 🔍 Search Features Architecture

```mermaid
graph TB
    SUB1[Transcript Search]
    SUB2[Multi-field Search]
    SUB3[Advanced Search]
    
    SUB1 --> Q1[AND logic<br/>Multiple keywords]
    SUB2 --> Q2[OR logic<br/>Across fields]
    SUB3 --> Q3[Complex criteria<br/>Range queries]
    
    Q1 --> R1[Regex matching<br/>Case insensitive]
    Q2 --> R2[Field selection<br/>Flexible query]
    Q3 --> R3[Combined filters<br/>Size ranges]
    
    R1 --> M1[MongoDB $and<br/>$regex]
    R2 --> M2[MongoDB $or<br/>$regex]
    R3 --> M3[MongoDB $gte/$lte<br/>Multiple conditions]
    
    M1 --> RES1[Ranked results]
    M2 --> RES2[Field-specific results]
    M3 --> RES3[Filtered results]
    
    style SUB1 fill:#e3f2fd
    style SUB2 fill:#e8f5e8
    style SUB3 fill:#fff3e0
```

## 📊 Field Projection System

```mermaid
graph LR
    REQ[Request] --> PARAM[Fields Parameter]
    PARAM --> PRESET{Preset?}
    
    PRESET -->|Yes| LOAD[Load Preset]
    PRESET -->|No| CUSTOM[Custom Fields]
    
    LOAD --> P1[minimal]
    LOAD --> P2[basic]
    LOAD --> P3[transcript]
    LOAD --> P4[list]
    LOAD --> P5[search_results]
    LOAD --> P6[full]
    
    CUSTOM --> SPLIT[Split by comma]
    SPLIT --> EXCLUDE{Exclude fields?}
    EXCLUDE -->|Yes| EXCL[Projection with 0]
    EXCLUDE -->|No| INCL[Projection with 1]
    
    EXCL --> BUILD[Build Projection]
    INCL --> BUILD
    
    BUILD --> EXEC[Execute Query]
    EXEC --> RESP[Response with selected fields]
    
    style P1 fill:#f3e5f5
    style P2 fill:#e1f5fe
    style P3 fill:#e8f5e8
    style P4 fill:#fff3e0
    style P5 fill:#fce4ec
    style P6 fill:#fafafa
```

## 🚨 Error Handling Flow

```mermaid
graph TB
    REQ[Request] --> VALID{Validation}
    VALID -->|Invalid| ERR1[400 Bad Request]
    
    VALID -->|Valid| AUTH{Auth Check}
    AUTH -->|Failed| ERR2[401/403 Unauthorized]
    
    AUTH -->|Success| DB[Database Operation]
    DB -->|Not Found| ERR3[404 Not Found]
    
    DB -->|ETag Mismatch| ERR4[412 Precondition Failed]
    DB -->|Duplicate| ERR5[409 Conflict]
    
    DB -->|Success| RESP[200/201 Success]
    
    DB -->|Server Error| ERR6[500 Internal Error]
    
    style ERR1 fill:#ffebee
    style ERR2 fill:#ffebee
    style ERR3 fill:#fff3e0
    style ERR4 fill:#fff3e0
    style ERR5 fill:#fff3e0
    style ERR6 fill:#ffebee
    style RESP fill:#e8f5e8
```

## 🛠️ Development Setup

### Prerequisites
```bash
Python 3.8+
MongoDB 4.4+
FastAPI 0.104+
```

### Installation
```bash
# Clone repository
git clone <repository-url>
cd course-content-api

# Install dependencies
pip install -r requirements.txt

# Environment setup
cp .env.example .env
# Edit .env with your configuration
```

### Environment Variables
```env
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner
JWT_SECRET_KEY=your-secret-key
AUTH_ENABLED=true
```

### Running the Application
```bash
# Development server
uvicorn server:app --reload --host 0.0.0.0 --port 8000

# Production server
uvicorn server:app --host 0.0.0.0 --port 8000 --workers 4
```

### Testing Endpoints
```bash
# Get all course contents
curl -X GET "http://localhost:8000/api/v1/course-contents"

# Create new content (Admin)
curl -X POST "http://localhost:8000/api/v1/course-contents" \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "courseTitle": "Advanced Python",
    "title": "Python Decorators",
    "section": "Advanced Concepts",
    "videoFilename": "decorators.mp4",
    "fileSizeBytes": 10485760,
    "lessonCount": 5,
    "courseId": "507f1f77bcf86cd799439011"
  }'

# Search in transcript
curl -X GET "http://localhost:8000/api/v1/course-contents/search/transcript?keywords=python,decorators"
```

## 📝 Key Features Summary

| Feature | Description | Implementation |
|---------|-------------|----------------|
| **CRUD Operations** | Full Create, Read, Update, Delete | RESTful endpoints with proper HTTP verbs |
| **Bulk Operations** | Mass create/update operations | Batch processing with error handling |
| **Advanced Search** | Multi-field, transcript search | MongoDB regex and aggregation |
| **Field Projection** | Selective field returns | MongoDB projection with presets |
| **ETag Support** | Concurrent update protection | MD5 hash of content + timestamp |
| **Role-based Auth** | Admin vs User access | JWT tokens with role claims |
| **Input Validation** | Data integrity checks | Pydantic-like validation |
| **Audit Logging** | Track admin actions | Integrated logging system |

This implementation provides a robust, scalable course content management system with comprehensive features for both end-users and administrators.