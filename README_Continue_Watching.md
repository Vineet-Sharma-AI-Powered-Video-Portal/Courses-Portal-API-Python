Here's a consolidated usage guide and examples for the Continue Watching API:

## Continue Watching API - Usage Guide

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
All endpoints require authentication unless AUTH_ENABLED is set to false. Include the JWT token in the Authorization header:
```
Authorization: Bearer <your_jwt_token>
```

---

## 📋 API Endpoints Overview

### 1. Get Continue Watching Items
**GET** `/continue-watching`

Get the current user's continue watching items.

**Query Parameters:**
- `limit` (optional): Number of items to return (default: 20, max: 50)
- `include_completed` (optional): Include completed content (default: false)
- `user_id` (optional): User ID (admin only)

**Example:**
```bash
# Get current user's continue watching
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching?limit=10"

# Admin: Get specific user's continue watching
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/continue-watching?user_id=507f1f77bcf86cd799439011&limit=15"
```

### 2. Get Continue Watching for Specific User
**GET** `/continue-watching/user/{user_id}`

Get continue watching items for a specific user (admin or same user only).

**Example:**
```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/user/507f1f77bcf86cd799439011"
```

### 3. Get Progress for Specific Content
**GET** `/continue-watching/content/{content_id}`

Get watch progress for specific content.

**Query Parameters:**
- `user_id` (optional): User ID (admin only)

**Example:**
```bash
# Get current user's progress for content
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/content/64d5f8a9b4f7a2c1e4f8b9c1"

# Admin: Get specific user's progress
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/continue-watching/content/64d5f8a9b4f7a2c1e4f8b9c1?user_id=507f1f77bcf86cd799439011"
```

### 4. Create or Update Watch Progress
**POST** `/continue-watching`

Create or update watch progress for content.

**Request Body:**
```json
{
  "userId": "507f1f77bcf86cd799439011",
  "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
  "sectionId": "64d5f8a9b4f7a2c1e4f8b9c3",
  "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
  "title": "Introduction to Python",
  "description": "Learn Python basics",
  "thumbnail": "https://example.com/thumb.jpg",
  "currentTime": 1250,
  "duration": 3600,
  "progressPercentage": 35,
  "completed": false
}
```

**Example:**
```bash
curl -X POST -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
    "sectionId": "64d5f8a9b4f7a2c1e4f8b9c3",
    "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
    "title": "Introduction to Python",
    "currentTime": 1250,
    "duration": 3600,
    "progressPercentage": 35
  }' \
  "http://localhost:8000/api/v1/continue-watching"
```

### 5. Update Watch Progress (with ETag support)
**PUT** `/continue-watching/{progress_id}`

Update existing watch progress with ETag for concurrency control.

**Headers:**
- `If-Match`: ETag for optimistic concurrency control

**Example:**
```bash
curl -X PUT -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -H "If-Match: \"abc123etag\"" \
  -d '{"currentTime": 1400, "progressPercentage": 39}' \
  "http://localhost:8000/api/v1/continue-watching/64d5f8a9b4f7a2c1e4f8b9c4"
```

### 6. Mark Content as Completed
**POST** `/continue-watching/content/{content_id}/complete`

Mark specific content as completed.

**Example:**
```bash
curl -X POST -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/content/64d5f8a9b4f7a2c1e4f8b9c1/complete"
```

### 7. Reset Content Progress
**POST** `/continue-watching/content/{content_id}/reset`

Reset watch progress for content.

**Example:**
```bash
curl -X POST -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/content/64d5f8a9b4f7a2c1e4f8b9c1/reset"
```

### 8. Get Recently Completed Content
**GET** `/continue-watching/completed`

Get recently completed content.

**Example:**
```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/completed?limit=5"
```

### 9. Get Watch Statistics
**GET** `/continue-watching/stats`

Get comprehensive watch statistics.

**Example:**
```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/stats"
```

**Response:**
```json
{
  "totalWatchTime": 154200,
  "totalContent": 25,
  "completedContent": 8,
  "completionRate": 32.0,
  "recentActivity7Days": 12,
  "topCourses": [
    {
      "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
      "watchCount": 15,
      "totalTime": 85400
    }
  ]
}
```

### 10. Cleanup Old Progress
**POST** `/continue-watching/cleanup`

Clean up old watch progress records.

**Example:**
```bash
curl -X POST -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/cleanup?days_old=60"
```

---

## 🔧 Admin-Only Endpoints

### 1. Get All Continue Watching Items
**GET** `/admin/continue-watching`

Get all continue watching items across all users.

**Example:**
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching?limit=50"
```

### 2. Get Continue Watching by Course
**GET** `/admin/continue-watching/course/{course_id}`

Get continue watching items for a specific course.

**Example:**
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/course/64d5f8a9b4f7a2c1e4f8b9c2"
```

### 3. Get Recent Activity
**GET** `/admin/continue-watching/activity/recent`

Get recent watch activity across all users.

**Example:**
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/activity/recent?hours=48&limit=100"
```

### 4. Bulk Update Progress
**POST** `/admin/continue-watching/bulk-update`

Bulk update watch progress for multiple users.

**Request Body:**
```json
[
  {
    "userId": "507f1f77bcf86cd799439011",
    "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
    "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
    "currentTime": 1200,
    "progressPercentage": 33
  }
]
```

---

## 📊 Common Use Cases

### 1. Video Player Integration
```javascript
// Update progress every 10 seconds
async function updateProgress(videoElement, contentId, courseId, sectionId) {
  const progressData = {
    contentId: contentId,
    courseId: courseId,
    sectionId: sectionId,
    currentTime: Math.floor(videoElement.currentTime),
    duration: Math.floor(videoElement.duration),
    progressPercentage: (videoElement.currentTime / videoElement.duration) * 100,
    completed: videoElement.currentTime >= videoElement.duration * 0.95
  };
  
  await fetch('/api/v1/continue-watching', {
    method: 'POST',
    headers: {
      'Authorization': 'Bearer ' + token,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(progressData)
  });
}
```

### 2. Continue Watching Carousel
```javascript
// Load continue watching items for dashboard
async function loadContinueWatching() {
  const response = await fetch('/api/v1/continue-watching?limit=10', {
    headers: { 'Authorization': 'Bearer ' + token }
  });
  const items = await response.json();
  
  items.forEach(item => {
    if (item.progressPercentage < 95) {
      displayContinueWatchingCard(item);
    }
  });
}
```

### 3. Resume Video from Last Position
```javascript
// Check if user has existing progress for content
async function getResumePosition(contentId) {
  const response = await fetch(`/api/v1/continue-watching/content/${contentId}`, {
    headers: { 'Authorization': 'Bearer ' + token }
  });
  
  if (response.status === 200) {
    const progress = await response.json();
    return progress.currentTime;
  }
  return 0; // Start from beginning
}
```

---

## 🔒 ETag Support

The API supports ETags for optimistic concurrency control:

```bash
# First, get the resource with ETag
curl -H "Authorization: Bearer <token>" \
  -I "http://localhost:8000/api/v1/continue-watching/64d5f8a9b4f7a2c1e4f8b9c4"

# Response includes ETag header
# ETag: "abc123etag"

# Update with ETag verification
curl -X PUT -H "Authorization: Bearer <token>" \
  -H "If-Match: \"abc123etag\"" \
  -H "Content-Type: application/json" \
  -d '{"currentTime": 1500}' \
  "http://localhost:8000/api/v1/continue-watching/64d5f8a9b4f7a2c1e4f8b9c4"
```

---

## 🚨 Error Handling

| Status Code | Description |
|-------------|-------------|
| 400 | Bad Request - Invalid input data |
| 401 | Unauthorized - Invalid or missing token |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found - Resource not found |
| 412 | Precondition Failed - ETag mismatch |
| 500 | Internal Server Error |

This API provides a complete Continue Watching functionality similar to popular streaming platforms, with support for progress tracking, statistics, and admin features.