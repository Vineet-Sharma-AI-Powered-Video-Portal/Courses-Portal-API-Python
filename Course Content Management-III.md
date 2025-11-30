# Course Content Management System - Full Stack Implementation Guide

## 📋 Table of Contents
- [Full Stack Architecture](#full-stack-architecture)
- [Frontend React Components](#frontend-react-components)
- [Backend API Integration](#backend-api-integration)
- [Database Schema](#database-schema)
- [State Management](#state-management)
- [Authentication Flow](#authentication-flow)
- [Component Hierarchy](#component-hierarchy)
- [API Integration Patterns](#api-integration-patterns)
- [Error Handling](#error-handling)
- [Development Setup](#development-setup)
- [System Architecture](#system-architecture)
- [API Endpoints](#api-endpoints)
- [Entity Relationships](#entity-relationships)
- [ETag Implementation](#etag-implementation)
- [Search Features](#search-features)
- [Field Projection System](#field-projection-system)

## 🏗️ Full Stack Architecture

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
        SERVICE[Business Logic]
        DB[(MongoDB)]
    end
    
    subgraph "Integration Layer"
        HTTP[HTTP Client]
        CACHE[React Query]
        FORMIK[Form Management]
    end
    
    UI --> STATE
    STATE --> HOOKS
    HOOKS --> HTTP
    HTTP --> API
    API --> AUTH
    AUTH --> SERVICE
    SERVICE --> DB
    
    ROUTER --> UI
    FORMIK --> UI
    CACHE --> STATE
    
    style UI fill:#e3f2fd
    style API fill:#f3e5f5
    style HTTP fill:#e8f5e8
```

## System Architecture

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

## ⚛️ Frontend React Components

```mermaid
graph TB
    subgraph "Layout Components"
        LAYOUT[Main Layout]
        NAV[Navigation]
        SIDEBAR[Admin Sidebar]
        HEADER[Page Header]
    end
    
    subgraph "Course Content Components"
        LIST[ContentList]
        CARD[ContentCard]
        FORM[ContentForm]
        DETAIL[ContentDetail]
        SEARCH[SearchPanel]
    end
    
    subgraph "Admin Components"
        ADMIN[AdminDashboard]
        BULK[BulkUpload]
        STATS[ContentStats]
    end
    
    subgraph "Shared Components"
        MODAL[Modal]
        TABLE[DataTable]
        PAGINATION[Pagination]
        LOADING[Loading]
        ERROR[ErrorBoundary]
    end
    
    LAYOUT --> NAV
    LAYOUT --> SIDEBAR
    LAYOUT --> HEADER
    
    HEADER --> SEARCH
    LAYOUT --> LIST
    LIST --> CARD
    LIST --> PAGINATION
    
    CARD --> MODAL
    MODAL --> DETAIL
    MODAL --> FORM
    
    ADMIN --> BULK
    ADMIN --> STATS
    ADMIN --> TABLE
    
    style LIST fill:#e1f5fe
    style FORM fill:#f3e5f5
    style ADMIN fill:#fff3e0
```

## 🔄 Backend API Integration

```mermaid
sequenceDiagram
    participant React as React Component
    participant Hook as Custom Hook
    participant API as API Client
    participant Backend as FastAPI
    participant DB as MongoDB
    
    Note over React,DB: Fetch Course Contents
    React->>Hook: useCourseContents()
    Hook->>API: GET /course-contents
    API->>Backend: HTTP Request
    Backend->>DB: find()
    DB-->>Backend: data
    Backend-->>API: response
    API-->>Hook: parsed data
    Hook-->>React: { data, loading, error }
    
    Note over React,DB: Create Course Content
    React->>Hook: useCreateContent()
    Hook->>API: POST /course-contents
    API->>Backend: HTTP Request + Auth
    Backend->>Backend: validate admin
    Backend->>DB: insertOne()
    DB-->>Backend: insertedId
    Backend-->>API: 201 Created
    API-->>Hook: new content
    Hook-->>React: success callback
    
    Note over React,DB: Update with ETag
    React->>Hook: useUpdateContent()
    Hook->>API: PUT /course-contents/:id
    API->>Backend: If-Match: etag
    Backend->>DB: findOne()
    DB-->>Backend: current data
    Backend->>Backend: verify ETag
    Backend->>DB: updateOne()
    DB-->>Backend: success
    Backend-->>API: 200 + new ETag
    API-->>Hook: updated data
    Hook-->>React: update state
```

## 🗄️ Database Schema

```mermaid
erDiagram
    USER {
        ObjectId _id
        string email
        string username
        string password_hash
        string name
        string provider
        array roles
        boolean is_active
        boolean is_admin
        datetime last_login
        datetime created_at
        datetime updated_at
    }
    
    COURSE {
        ObjectId _id
        string key
        string title
        string folderName
        int sizeBytes
        string courseDescription
        int sectionCount
        int totalVideos
        datetime createdAt
        datetime updatedAt
    }
    
    COURSE_CONTENT {
        ObjectId _id
        string courseTitle
        string title
        string section
        string videoFilename
        int fileSizeBytes
        string lessonDescription
        int lessonCount
        string lessonTranscript
        ObjectId courseId
        datetime createdAt
        datetime updatedAt
    }
    
    AUDIT_LOG {
        ObjectId _id
        string event_type
        ObjectId user_id
        string email
        string ip_address
        string user_agent
        json details
        boolean success
        datetime timestamp
    }
    
    USER ||--o{ COURSE_CONTENT : creates
    COURSE ||--o{ COURSE_CONTENT : contains
    USER ||--o{ AUDIT_LOG : generates
```

## Database Schema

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

## 🔐 Authentication Flow

```mermaid
sequenceDiagram
    participant React as React App
    participant Auth as AuthContext
    participant API as API Client
    participant Backend as FastAPI Auth
    participant DB as MongoDB
    
    Note over React,DB: Login Flow
    React->>Auth: login(email, password)
    Auth->>API: POST /auth/local/login
    API->>Backend: credentials
    Backend->>DB: find user + verify password
    DB-->>Backend: user data
    Backend->>Backend: generate tokens
    Backend-->>API: { access_token, refresh_token, user }
    API-->>Auth: auth data
    Auth->>React: set auth state
    Auth->>localStorage: store tokens
    
    Note over React,DB: Protected Route Access
    React->>Auth: check auth
    Auth->>localStorage: get tokens
    Auth->>API: set auth header
    React->>API: GET /course-contents
    API->>Backend: with Authorization header
    Backend->>Backend: verify JWT
    Backend->>DB: get contents
    DB-->>Backend: data
    Backend-->>API: response
    API-->>React: course contents
    
    Note over React,DB: Token Refresh
    Auth->>API: request with expired token
    API->>Backend: with expired token
    Backend-->>API: 401 Unauthorized
    API->>Auth: token expired
    Auth->>API: POST /auth/refresh
    API->>Backend: refresh token
    Backend->>Backend: validate refresh token
    Backend-->>API: new tokens
    API-->>Auth: update tokens
    Auth->>React: continue request
```

## 📁 Component Hierarchy

```mermaid
graph TB
    APP[App] --> AUTH[AuthProvider]
    APP --> ROUTER[BrowserRouter]
    
    ROUTER --> LAYOUT[MainLayout]
    ROUTER --> ADMIN[AdminLayout]
    
    LAYOUT --> NAV[Navigation]
    LAYOUT --> HERO[HeroSection]
    LAYOUT --> CONTENT[ContentRoutes]
    
    ADMIN --> SIDEBAR[AdminSidebar]
    ADMIN --> DASHBOARD[AdminDashboard]
    
    CONTENT --> LIST[ContentList]
    CONTENT --> DETAIL[ContentDetail]
    CONTENT --> SEARCH[SearchPage]
    
    LIST --> CARD[ContentCard]
    LIST --> PAGINATION[Pagination]
    LIST --> FILTERS[ContentFilters]
    
    DASHBOARD --> STATS[ContentStats]
    DASHBOARD --> FORMS[BulkUploadForm]
    DASHBOARD --> TABLE[AdminTable]
    
    CARD --> MODAL[ContentModal]
    MODAL --> FORM[ContentForm]
    MODAL --> PREVIEW[ContentPreview]
    
    style APP fill:#f5f5f5
    style AUTH fill:#fff3e0
    style LAYOUT fill:#e3f2fd
    style ADMIN fill:#fce4ec
    style CONTENT fill:#e8f5e8
```

## 🔌 API Integration Patterns

```mermaid
graph LR
    subgraph "React Custom Hooks"
        USE_CONTENTS[useCourseContents]
        USE_CONTENT[useCourseContent]
        USE_CREATE[useCreateContent]
        USE_UPDATE[useUpdateContent]
        USE_DELETE[useDeleteContent]
        USE_SEARCH[useContentSearch]
    end
    
    subgraph "API Client Layer"
        CLIENT[HTTP Client]
        INTERCEPTORS[Request Interceptors]
        CACHE[React Query Cache]
    end
    
    subgraph "Backend Endpoints"
        GET_ALL[GET /course-contents]
        GET_ONE[GET /course-contents/:id]
        POST[POST /course-contents]
        PUT[PUT /course-contents/:id]
        DELETE[DELETE /course-contents/:id]
        SEARCH[GET /search/transcript]
    end
    
    USE_CONTENTS --> CLIENT
    USE_CONTENT --> CLIENT
    USE_CREATE --> CLIENT
    USE_UPDATE --> CLIENT
    USE_DELETE --> CLIENT
    USE_SEARCH --> CLIENT
    
    CLIENT --> INTERCEPTORS
    INTERCEPTORS --> GET_ALL
    INTERCEPTORS --> GET_ONE
    INTERCEPTORS --> POST
    INTERCEPTORS --> PUT
    INTERCEPTORS --> DELETE
    INTERCEPTORS --> SEARCH
    
    CLIENT --> CACHE
    
    style USE_CONTENTS fill:#e1f5fe
    style CLIENT fill:#f3e5f5
    style GET_ALL fill:#e8f5e8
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
    REQ[User Action] --> COMP[Component]
    COMP --> HOOK[Custom Hook]
    HOOK --> API[API Call]
    
    API --> SUCCESS{Success?}
    
    SUCCESS -->|Yes| UPDATE[Update State]
    UPDATE --> UI[Update UI]
    
    SUCCESS -->|No| ERROR[Error Handler]
    
    subgraph "Error Types"
        NETWORK[Network Error]
        AUTH[Auth Error]
        VALIDATION[Validation Error]
        SERVER[Server Error]
        NOT_FOUND[Not Found]
    end
    
    ERROR --> NETWORK
    ERROR --> AUTH
    ERROR --> VALIDATION
    ERROR --> SERVER
    ERROR --> NOT_FOUND
    
    NETWORK --> RETRY{Retry?}
    AUTH --> LOGOUT[Logout User]
    VALIDATION --> SHOW[Show Errors]
    SERVER --> NOTIFY[Notify User]
    NOT_FOUND --> REDIRECT[Redirect]
    
    RETRY -->|Yes| API
    RETRY -->|No| NOTIFY
    
    SHOW --> FORM[Update Form]
    NOTIFY --> TOAST[Show Toast]
    LOGOUT --> LOGIN[Redirect to Login]
    REDIRECT --> HOME[Redirect Home]
    
    style SUCCESS fill:#e8f5e8
    style ERROR fill:#ffebee
```

## 🛠️ Development Setup

### Frontend Setup

```bash
# Create React app
npx create-react-app course-content-frontend
cd course-content-frontend

# Install dependencies
npm install axios react-query react-router-dom formik yup
npm install @mui/material @emotion/react @emotion/styled
npm install @mui/icons-material

# Install dev dependencies
npm install --save-dev @types/react @types/react-dom
```

### Frontend Environment
```env
# .env
REACT_APP_API_BASE_URL=http://localhost:8000/api/v1
REACT_APP_APP_NAME=Course Content Manager
REACT_APP_VERSION=1.0.0
```

### Backend Setup
```bash
# Backend directory structure
backend/
├── auth/
├── db/
├── models/
├── routers/
├── services/
├── utils/
├── requirements.txt
├── server.py
└── .env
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

## 📁 Complete File Structure

```mermaid
graph TB
    subgraph "Frontend - React"
        F_SRC[src/]
        F_SRC --> F_COMP[components/]
        F_SRC --> F_HOOKS[hooks/]
        F_SRC --> F_SERVICES[services/]
        F_SRC --> F_CONTEXTS[contexts/]
        F_SRC --> F_PAGES[pages/]
        F_SRC --> F_UTILS[utils/]
        
        F_COMP --> F_COMP_CONTENT[content/]
        F_COMP --> F_COMP_ADMIN[admin/]
        F_COMP --> F_COMP_SHARED[shared/]
        F_COMP --> F_COMP_LAYOUT[layout/]
        
        F_HOOKS --> F_HOOKS_API[api.js]
        F_HOOKS --> F_HOOKS_AUTH[auth.js]
        F_HOOKS --> F_HOOKS_CONTENT[content.js]
        
        F_SERVICES --> F_SERVICES_API[apiClient.js]
        F_SERVICES --> F_SERVICES_AUTH[authService.js]
        F_SERVICES --> F_SERVICES_CONTENT[contentService.js]
    end
    
    subgraph "Backend - FastAPI"
        B_AUTH[auth/]
        B_DB[db/]
        B_MODELS[models/]
        B_ROUTERS[routers/]
        B_SERVICES[services/]
        B_UTILS[utils/]
        B_MAIN[server.py]
        B_REQ[requirements.txt]
        B_ENV[.env]
        
        B_ROUTERS --> B_ROUTERS_CONTENT[course_contents.py]
        B_ROUTERS --> B_ROUTERS_AUTH[auth.py]
        B_ROUTERS --> B_ROUTERS_ADMIN[admin.py]
        
        B_SERVICES --> B_SERVICES_CONTENT[course_content_service.py]
        B_SERVICES --> B_SERVICES_AUTH[auth_service.py]
    end
    
    style F_SRC fill:#e3f2fd
    style B_AUTH fill:#f3e5f5
    style F_HOOKS fill:#e8f5e8
    style B_ROUTERS fill:#fff3e0
```

## 🔧 Key Implementation Files

### Frontend Core Files

**1. services/apiClient.js**
```javascript
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL;

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// Request interceptor for auth
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Token refresh logic
      await handleTokenRefresh();
    }
    return Promise.reject(error);
  }
);

export default apiClient;
```

**2. hooks/useCourseContents.js**
```javascript
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { contentService } from '../services/contentService';

export const useCourseContents = (params = {}) => {
  return useQuery(
    ['courseContents', params],
    () => contentService.getContents(params),
    {
      staleTime: 5 * 60 * 1000, // 5 minutes
      keepPreviousData: true,
    }
  );
};

export const useCreateContent = () => {
  const queryClient = useQueryClient();
  
  return useMutation(contentService.createContent, {
    onSuccess: () => {
      queryClient.invalidateQueries('courseContents');
    },
  });
};

export const useUpdateContent = () => {
  const queryClient = useQueryClient();
  
  return useMutation(
    ({ id, data, etag }) => contentService.updateContent(id, data, etag),
    {
      onSuccess: (updatedContent) => {
        queryClient.setQueryData(
          ['courseContent', updatedContent._id],
          updatedContent
        );
        queryClient.invalidateQueries('courseContents');
      },
    }
  );
};
```

**3. components/content/ContentForm.js**
```javascript
import React from 'react';
import { Formik, Form, Field } from 'formik';
import * as Yup from 'yup';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
} from '@mui/material';

const validationSchema = Yup.object({
  courseTitle: Yup.string().required('Required'),
  title: Yup.string().required('Required'),
  section: Yup.string().required('Required'),
  videoFilename: Yup.string().required('Required'),
  fileSizeBytes: Yup.number().positive('Must be positive').required('Required'),
  lessonCount: Yup.number().positive('Must be positive').required('Required'),
  courseId: Yup.string().required('Required'),
});

const ContentForm = ({ open, onClose, initialValues, onSubmit, mode = 'create' }) => {
  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        {mode === 'create' ? 'Create New Content' : 'Edit Content'}
      </DialogTitle>
      
      <Formik
        initialValues={initialValues}
        validationSchema={validationSchema}
        onSubmit={onSubmit}
      >
        {({ errors, touched, isSubmitting }) => (
          <Form>
            <DialogContent>
              <Grid container spacing={2}>
                <Grid item xs={12} sm={6}>
                  <Field
                    as={TextField}
                    name="courseTitle"
                    label="Course Title"
                    fullWidth
                    error={touched.courseTitle && !!errors.courseTitle}
                    helperText={touched.courseTitle && errors.courseTitle}
                  />
                </Grid>
                
                <Grid item xs={12} sm={6}>
                  <Field
                    as={TextField}
                    name="title"
                    label="Content Title"
                    fullWidth
                    error={touched.title && !!errors.title}
                    helperText={touched.title && errors.title}
                  />
                </Grid>
                
                <Grid item xs={12} sm={6}>
                  <Field
                    as={TextField}
                    name="section"
                    label="Section"
                    fullWidth
                    error={touched.section && !!errors.section}
                    helperText={touched.section && errors.section}
                  />
                </Grid>
                
                <Grid item xs={12} sm={6}>
                  <Field
                    as={TextField}
                    name="videoFilename"
                    label="Video Filename"
                    fullWidth
                    error={touched.videoFilename && !!errors.videoFilename}
                    helperText={touched.videoFilename && errors.videoFilename}
                  />
                </Grid>
                
                <Grid item xs={12}>
                  <Field
                    as={TextField}
                    name="lessonDescription"
                    label="Description"
                    multiline
                    rows={3}
                    fullWidth
                  />
                </Grid>
              </Grid>
            </DialogContent>
            
            <DialogActions>
              <Button onClick={onClose}>Cancel</Button>
              <Button 
                type="submit" 
                variant="contained" 
                disabled={isSubmitting}
              >
                {mode === 'create' ? 'Create' : 'Update'}
              </Button>
            </DialogActions>
          </Form>
        )}
      </Formik>
    </Dialog>
  );
};

export default ContentForm;
```

### Backend Core Files

**1. routers/course_contents.py** (Complete implementation as shown earlier)

**2. services/course_content_service.py** (Complete implementation as shown earlier)

**3. services/apiClient.js** - Frontend API Client
```javascript
import axios from 'axios';

class ApiClient {
  constructor() {
    this.client = axios.create({
      baseURL: process.env.REACT_APP_API_BASE_URL,
      timeout: 10000,
    });
    
    this.setupInterceptors();
  }
  
  setupInterceptors() {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        
        // Add ETag if available
        if (config.etag) {
          config.headers['If-Match'] = config.etag;
        }
        
        return config;
      },
      (error) => Promise.reject(error)
    );
    
    // Response interceptor
    this.client.interceptors.response.use(
      (response) => {
        // Store ETag from response
        if (response.headers.etag) {
          response.data._etag = response.headers.etag;
        }
        return response;
      },
      async (error) => {
        if (error.response?.status === 401) {
          await this.handleTokenRefresh();
        }
        return Promise.reject(error);
      }
    );
  }
  
  async handleTokenRefresh() {
    try {
      const refreshToken = localStorage.getItem('refresh_token');
      const response = await this.client.post('/auth/refresh', {
        refresh_token: refreshToken,
      });
      
      const { access_token, refresh_token } = response.data;
      localStorage.setItem('access_token', access_token);
      localStorage.setItem('refresh_token', refresh_token);
      
      // Retry original request
      return Promise.resolve();
    } catch (refreshError) {
      // Redirect to login
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/login';
      return Promise.reject(refreshError);
    }
  }
  
  // Content methods
  async getContents(params = {}) {
    const response = await this.client.get('/course-contents', { params });
    return response.data;
  }
  
  async getContent(id) {
    const response = await this.client.get(`/course-contents/${id}`);
    return response.data;
  }
  
  async createContent(data) {
    const response = await this.client.post('/course-contents', data);
    return response.data;
  }
  
  async updateContent(id, data, etag = null) {
    const config = etag ? { etag } : {};
    const response = await this.client.put(`/course-contents/${id}`, data, config);
    return response.data;
  }
  
  async deleteContent(id, etag = null) {
    const config = etag ? { etag } : {};
    await this.client.delete(`/course-contents/${id}`, config);
  }
  
  async searchTranscript(keywords, courseId = null) {
    const params = { keywords: keywords.join(',') };
    if (courseId) params.courseId = courseId;
    
    const response = await this.client.get('/course-contents/search/transcript', { params });
    return response.data;
  }
}

export const apiClient = new ApiClient();
```

## 📝 Key Features Summary

| Feature | Description | Implementation |
|---------|-------------|----------------|
| **Full CRUD Operations** | Complete Create, Read, Update, Delete | RESTful endpoints + React components |
| **Bulk Operations** | Mass create/update operations | Batch processing with error handling |
| **Advanced Search** | Multi-field, transcript search | MongoDB regex + React search UI |
| **Field Projection** | Selective field returns | MongoDB projection + field presets |
| **ETag Support** | Concurrent update protection | MD5 hash + React state management |
| **Role-based Auth** | Admin vs User access | JWT tokens + React context |
| **Input Validation** | Data integrity checks | Formik + Yup frontend, Pydantic-like backend |
| **Real-time Updates** | Live data synchronization | React Query caching + invalidation |
| **Responsive UI** | Mobile-first design | Material-UI components |
| **Error Handling** | Comprehensive error management | React error boundaries + API interceptors |

This complete full-stack implementation provides a robust, scalable course content management system with React frontend and FastAPI backend, featuring proper authentication, state management, error handling, and optimized user experience across all devices.