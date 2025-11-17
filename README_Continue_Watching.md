# Continue Watching API - Complete Guide

A comprehensive Continue Watching functionality similar to Netflix/YouTube with cross-device synchronization, progress tracking, and advanced analytics.

## 🚀 Features

- **Progress Tracking**: Track video progress with timestamps and percentages
- **Cross-Device Sync**: Seamlessly continue watching across different devices
- **Device Detection**: Automatic platform, browser, and device type detection
- **ETag Support**: Optimistic concurrency control for concurrent updates
- **Admin Dashboard**: Comprehensive analytics and management tools
- **Bulk Operations**: Efficient batch processing for administrators
- **Progress Migration**: Transfer progress between devices
- **Smart Cleanup**: Automatic cleanup of old progress records

## 📋 API Endpoints

### Core Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/continue-watching` | Get user's continue watching list | User |
| `POST` | `/continue-watching` | Create/update watch progress | User |
| `GET` | `/continue-watching/content/{content_id}` | Get progress for specific content | User |
| `PUT` | `/continue-watching/{progress_id}` | Update progress with ETag | User |
| `POST` | `/continue-watching/content/{content_id}/complete` | Mark content as completed | User |
| `POST` | `/continue-watching/content/{content_id}/reset` | Reset progress for content | User |
| `GET` | `/continue-watching/completed` | Get recently completed content | User |
| `GET` | `/continue-watching/stats` | Get watch statistics | User |

### Device Management

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/continue-watching/device/stats` | Get device usage statistics | User |
| `GET` | `/continue-watching/device/filter` | Filter progress by device | User |
| `POST` | `/continue-watching/device/migrate` | Migrate progress between devices | User |

### Admin Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/admin/continue-watching` | Get all continue watching items | Admin |
| `GET` | `/admin/continue-watching/course/{course_id}` | Get progress by course | Admin |
| `GET` | `/admin/continue-watching/activity/recent` | Get recent platform activity | Admin |
| `GET` | `/admin/continue-watching/devices/popular` | Get popular devices | Admin |
| `POST` | `/admin/continue-watching/bulk-update` | Bulk update progress | Admin |

## 🛠️ Quick Start

### 1. Update Watch Progress

```bash
curl -X POST "http://localhost:8000/api/v1/continue-watching" \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
    "sectionId": "64d5f8a9b4f7a2c1e4f8b9c3",
    "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
    "title": "Introduction to Python Programming",
    "description": "Learn Python basics from scratch",
    "thumbnail": "https://example.com/thumb.jpg",
    "currentTime": 1250,
    "duration": 3600,
    "progressPercentage": 35,
    "completed": false
  }'
```

**Response:**
```json
{
  "_id": "64d5f8a9b4f7a2c1e4f8b9c4",
  "userId": "507f1f77bcf86cd799439011",
  "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
  "sectionId": "64d5f8a9b4f7a2c1e4f8b9c3",
  "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
  "title": "Introduction to Python Programming",
  "currentTime": 1250,
  "duration": 3600,
  "progressPercentage": 35,
  "completed": false,
  "lastWatchedAt": "2024-01-15T10:30:00Z",
  "deviceInfo": {
    "platform": "Windows",
    "browser": "Chrome",
    "deviceType": "Desktop",
    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36...",
    "ipAddress": "192.168.1.100",
    "isMobile": false,
    "isTablet": false,
    "isDesktop": true
  }
}
```

### 2. Get Continue Watching List

```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching?limit=10&include_completed=false"
```

### 3. Get Progress for Specific Content

```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/content/64d5f8a9b4f7a2c1e4f8b9c1"
```

### 4. Mark Content as Completed

```bash
curl -X POST -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/content/64d5f8a9b4f7a2c1e4f8b9c1/complete"
```

## 📱 Device Information

The API automatically tracks device information for cross-device synchronization:

### Device Info Structure
```json
{
  "deviceInfo": {
    "platform": "Windows",
    "browser": "Chrome",
    "deviceType": "Desktop",
    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
    "ipAddress": "192.168.1.100",
    "screenResolution": "1920x1080",
    "isMobile": false,
    "isTablet": false,
    "isDesktop": true
  }
}
```

### Device Analytics

```bash
# Get device usage statistics
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/device/stats"
```

**Response:**
```json
{
  "deviceTypes": [
    {
      "deviceType": "Desktop",
      "count": 15,
      "totalWatchTime": 85400,
      "lastWatched": "2024-01-15T10:30:00Z"
    },
    {
      "deviceType": "Mobile",
      "count": 8,
      "totalWatchTime": 32400,
      "lastWatched": "2024-01-14T15:20:00Z"
    }
  ],
  "platforms": [
    {"platform": "Windows", "count": 10},
    {"platform": "Android", "count": 5},
    {"platform": "macOS", "count": 3}
  ],
  "browsers": [
    {"browser": "Chrome", "count": 12},
    {"browser": "Firefox", "count": 3},
    {"browser": "Safari", "count": 2}
  ]
}
```

### Filter by Device

```bash
# Get only mobile progress
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/device/filter?device_type=Mobile"

# Get Windows progress only
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/device/filter?platform=Windows"
```

### Migrate Progress Between Devices

```bash
curl -X POST -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "oldDeviceInfo": {
      "deviceType": "Mobile",
      "platform": "Android"
    },
    "newDeviceInfo": {
      "deviceType": "Desktop",
      "platform": "Windows",
      "browser": "Chrome"
    }
  }' \
  "http://localhost:8000/api/v1/continue-watching/device/migrate"
```

## 🔧 Advanced Usage

### ETag Support for Concurrency Control

```bash
# First, get the resource with ETag
curl -I -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/64d5f8a9b4f7a2c1e4f8b9c4"

# Response includes ETag header
# ETag: "abc123etag"

# Update with ETag verification
curl -X PUT -H "Authorization: Bearer <token>" \
  -H "If-Match: \"abc123etag\"" \
  -H "Content-Type: application/json" \
  -d '{"currentTime": 1500, "progressPercentage": 42}' \
  "http://localhost:8000/api/v1/continue-watching/64d5f8a9b4f7a2c1e4f8b9c4"
```

### Watch Statistics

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

### Cleanup Old Progress

```bash
curl -X POST -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/continue-watching/cleanup?days_old=60"
```

## 👨‍💼 Admin Operations

### Get Platform Analytics

```bash
# Get all continue watching items
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching?limit=50"

# Get progress by course
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/course/64d5f8a9b4f7a2c1e4f8b9c2"

# Get recent activity
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/activity/recent?hours=48"
```

### Popular Devices Across Platform

```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/devices/popular?limit=10"
```

**Response:**
```json
[
  {
    "deviceType": "Desktop",
    "platform": "Windows",
    "browser": "Chrome",
    "userCount": 150,
    "totalSessions": 450,
    "totalWatchTime": 1254000
  },
  {
    "deviceType": "Mobile",
    "platform": "Android",
    "browser": "Chrome",
    "userCount": 89,
    "totalSessions": 267,
    "totalWatchTime": 623000
  }
]
```

### Bulk Update Progress

```bash
curl -X POST -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '[
    {
      "userId": "507f1f77bcf86cd799439011",
      "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
      "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
      "currentTime": 1200,
      "progressPercentage": 33
    },
    {
      "userId": "507f1f77bcf86cd799439012",
      "contentId": "64d5f8a9b4f7a2c1e4f8b9c5",
      "courseId": "64d5f8a9b4f7a2c1e4f8b9c6",
      "currentTime": 1800,
      "progressPercentage": 50
    }
  ]' \
  "http://localhost:8000/api/v1/admin/continue-watching/bulk-update"
```

## 💻 Frontend Integration Examples

### Video Player Integration

```javascript
class VideoProgressTracker {
  constructor(videoElement, contentData, authToken) {
    this.videoElement = videoElement;
    this.contentData = contentData;
    this.authToken = authToken;
    this.updateInterval = null;
    this.lastUpdateTime = 0;
    
    this.setupEventListeners();
  }
  
  setupEventListeners() {
    // Update progress every 10 seconds
    this.videoElement.addEventListener('timeupdate', this.debounce(() => {
      this.updateProgress();
    }, 10000));
    
    // Update on pause
    this.videoElement.addEventListener('pause', () => {
      this.updateProgress();
    });
    
    // Update on ended
    this.videoElement.addEventListener('ended', () => {
      this.markAsCompleted();
    });
  }
  
  async updateProgress() {
    const currentTime = Math.floor(this.videoElement.currentTime);
    const duration = Math.floor(this.videoElement.duration);
    
    // Only update if significant progress made
    if (Math.abs(currentTime - this.lastUpdateTime) < 5) {
      return;
    }
    
    const progressData = {
      contentId: this.contentData.id,
      courseId: this.contentData.courseId,
      sectionId: this.contentData.sectionId,
      title: this.contentData.title,
      description: this.contentData.description,
      thumbnail: this.contentData.thumbnail,
      currentTime: currentTime,
      duration: duration,
      progressPercentage: (currentTime / duration) * 100,
      completed: currentTime >= duration * 0.95
    };
    
    try {
      const response = await fetch('/api/v1/continue-watching', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.authToken}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(progressData)
      });
      
      if (response.ok) {
        this.lastUpdateTime = currentTime;
        console.log('Progress updated successfully');
      }
    } catch (error) {
      console.error('Failed to update progress:', error);
    }
  }
  
  async markAsCompleted() {
    try {
      await fetch(`/api/v1/continue-watching/content/${this.contentData.id}/complete`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.authToken}`
        }
      });
      console.log('Content marked as completed');
    } catch (error) {
      console.error('Failed to mark as completed:', error);
    }
  }
  
  async getResumePosition() {
    try {
      const response = await fetch(`/api/v1/continue-watching/content/${this.contentData.id}`, {
        headers: {
          'Authorization': `Bearer ${this.authToken}`
        }
      });
      
      if (response.status === 200) {
        const progress = await response.json();
        return progress.currentTime;
      }
    } catch (error) {
      console.error('Failed to get resume position:', error);
    }
    
    return 0;
  }
  
  debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }
}

// Usage
const videoElement = document.getElementById('video-player');
const contentData = {
  id: '64d5f8a9b4f7a2c1e4f8b9c1',
  courseId: '64d5f8a9b4f7a2c1e4f8b9c2',
  sectionId: '64d5f8a9b4f7a2c1e4f8b9c3',
  title: 'Introduction to Python',
  description: 'Learn Python basics',
  thumbnail: '/thumbnails/python-intro.jpg'
};

const progressTracker = new VideoProgressTracker(videoElement, contentData, 'user_jwt_token');

// Resume from last position on page load
progressTracker.getResumePosition().then(position => {
  videoElement.currentTime = position;
});
```

### Continue Watching Carousel

```javascript
class ContinueWatchingCarousel {
  constructor(containerId, authToken) {
    this.container = document.getElementById(containerId);
    this.authToken = authToken;
    this.items = [];
    
    this.loadContinueWatching();
  }
  
  async loadContinueWatching() {
    try {
      const response = await fetch('/api/v1/continue-watching?limit=10', {
        headers: {
          'Authorization': `Bearer ${this.authToken}`
        }
      });
      
      if (response.ok) {
        this.items = await response.json();
        this.render();
      }
    } catch (error) {
      console.error('Failed to load continue watching:', error);
    }
  }
  
  render() {
    this.container.innerHTML = '';
    
    this.items.forEach(item => {
      if (item.progressPercentage < 95) { // Only show incomplete items
        const card = this.createCard(item);
        this.container.appendChild(card);
      }
    });
  }
  
  createCard(item) {
    const card = document.createElement('div');
    card.className = 'continue-watching-card';
    card.innerHTML = `
      <img src="${item.thumbnail}" alt="${item.title}" class="card-thumbnail">
      <div class="card-content">
        <h3 class="card-title">${item.title}</h3>
        <p class="card-description">${item.description}</p>
        <div class="progress-container">
          <div class="progress-bar">
            <div class="progress-fill" style="width: ${item.progressPercentage}%"></div>
          </div>
          <span class="progress-text">${Math.round(item.progressPercentage)}% watched</span>
        </div>
        <button class="resume-btn" data-content-id="${item.contentId}">
          Resume from ${this.formatTime(item.currentTime)}
        </button>
      </div>
    `;
    
    card.querySelector('.resume-btn').addEventListener('click', () => {
      this.resumeContent(item.contentId, item.currentTime);
    });
    
    return card;
  }
  
  formatTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);
    return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
  }
  
  resumeContent(contentId, currentTime) {
    // Navigate to content and seek to position
    window.location.href = `/watch/${contentId}?t=${currentTime}`;
  }
}

// Usage
const carousel = new ContinueWatchingCarousel('continue-watching-container', 'user_jwt_token');
```

### Device Analytics Dashboard

```javascript
class DeviceAnalytics {
  constructor(containerId, authToken) {
    this.container = document.getElementById(containerId);
    this.authToken = authToken;
    
    this.loadDeviceStats();
  }
  
  async loadDeviceStats() {
    try {
      const response = await fetch('/api/v1/continue-watching/device/stats', {
        headers: {
          'Authorization': `Bearer ${this.authToken}`
        }
      });
      
      if (response.ok) {
        const stats = await response.json();
        this.render(stats);
      }
    } catch (error) {
      console.error('Failed to load device stats:', error);
    }
  }
  
  render(stats) {
    this.container.innerHTML = `
      <div class="analytics-dashboard">
        <h2>Viewing Analytics</h2>
        
        <div class="stats-grid">
          <div class="stat-card">
            <h3>Device Types</h3>
            <div class="device-types">
              ${stats.deviceTypes.map(device => `
                <div class="device-item">
                  <span class="device-name">${device.deviceType}</span>
                  <span class="device-count">${device.count} sessions</span>
                  <div class="device-bar" style="width: ${(device.count / stats.deviceTypes.reduce((sum, d) => sum + d.count, 0)) * 100}%"></div>
                </div>
              `).join('')}
            </div>
          </div>
          
          <div class="stat-card">
            <h3>Platforms</h3>
            <div class="platforms">
              ${stats.platforms.map(platform => `
                <div class="platform-item">
                  <span class="platform-name">${platform.platform}</span>
                  <span class="platform-count">${platform.count}</span>
                </div>
              `).join('')}
            </div>
          </div>
          
          <div class="stat-card">
            <h3>Browsers</h3>
            <div class="browsers">
              ${stats.browsers.map(browser => `
                <div class="browser-item">
                  <span class="browser-name">${browser.browser}</span>
                  <span class="browser-count">${browser.count}</span>
                </div>
              `).join('')}
            </div>
          </div>
        </div>
      </div>
    `;
  }
}

// Usage
const analytics = new DeviceAnalytics('analytics-container', 'user_jwt_token');
```

## 🗃️ Database Schema

```javascript
// MongoDB Collection: continueWatching
{
  _id: ObjectId,
  userId: ObjectId,           // Reference to user
  courseId: ObjectId,         // Reference to course
  sectionId: ObjectId,        // Reference to section
  contentId: ObjectId,        // Reference to content
  title: String,              // Content title
  description: String,        // Content description
  thumbnail: String,          // Thumbnail URL
  currentTime: Number,        // Current position in seconds
  duration: Number,           // Total duration in seconds
  progressPercentage: Number, // Progress percentage (0-100)
  lastWatchedAt: Date,        // Last watched timestamp
  completed: Boolean,         // Whether content is completed
  isActive: Boolean,          // Soft delete flag
  
  // Device Information
  deviceInfo: {
    platform: String,         // Windows, macOS, Android, iOS, Linux
    browser: String,          // Chrome, Firefox, Safari, Edge, Opera
    deviceType: String,       // Mobile, Tablet, Desktop
    userAgent: String,        // Raw user agent string
    ipAddress: String,        // Client IP address
    screenResolution: String, // Screen resolution (optional)
    isMobile: Boolean,
    isTablet: Boolean,
    isDesktop: Boolean
  },
  
  // Metadata
  createdAt: Date,
  updatedAt: Date,
  createdBy: ObjectId,
  updatedBy: ObjectId
}
```

## 🔒 Error Handling

| Status Code | Description | Resolution |
|-------------|-------------|------------|
| 400 | Bad Request | Check request body and parameters |
| 401 | Unauthorized | Provide valid JWT token |
| 403 | Forbidden | User lacks required permissions |
| 404 | Not Found | Resource doesn't exist |
| 412 | Precondition Failed | ETag mismatch - resource modified |
| 500 | Internal Server Error | Server issue - check logs |

## 📊 Performance Tips

1. **Batch Updates**: Use bulk operations for multiple progress updates
2. **ETag Headers**: Include ETags for efficient caching and concurrency control
3. **Device Filtering**: Use device-specific endpoints for targeted queries
4. **Cleanup Strategy**: Regularly clean up old progress records
5. **Indexing**: Ensure proper indexes on userId, contentId, and lastWatchedAt

This Continue Watching API provides a robust, scalable solution for tracking user progress across devices with comprehensive analytics and admin tools.