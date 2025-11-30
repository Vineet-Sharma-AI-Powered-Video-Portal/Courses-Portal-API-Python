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

This complete implementation provides a robust full-stack solution for course content management with React frontend and FastAPI backend, featuring proper authentication, state management, error handling, and optimized user experience.