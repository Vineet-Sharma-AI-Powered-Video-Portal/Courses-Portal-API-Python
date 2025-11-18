# Admin Functionality

## 🔧 Admin Implementation Details

### 1. Admin Dependency Check
The system uses `get_current_admin_user` / `require_roles(["admin"])` dependencies that confirm the requester carries the `admin` role (the legacy `is_admin` flag is kept in sync automatically):

```python
# From auth/dependencies.py
async def get_current_admin_user(
    current_user: dict = Depends(get_current_active_user)
):
    """Dependency to get current admin user"""
    if not has_required_roles(current_user, ["admin"], allow_admin_override=False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user
```

### 2. User Structure for Admin Access
For a user to have admin access, their document in the `users` collection should contain the `admin` role (the `is_admin` flag will be derived automatically for backward compatibility):

```javascript
{
  "_id": "507f1f77bcf86cd799439011",
  "email": "admin@example.com",
  "name": "Admin User",
  "is_active": true,
  "roles": ["admin"],
  "is_admin": true,  // Derived field for legacy checks
  "provider": "email"
}
```

### 3. Available Roles & Promotion Flow
| Role        | Description                                      | Typical Access                               |
|-------------|--------------------------------------------------|----------------------------------------------|
| `learner`   | Default role for anyone who signs in             | Personal progress endpoints                  |
| `moderator` | Future moderation workflows (content reviews)    | Learner access + moderation tooling (TBD)    |
| `instructor`| Course/content management features               | Learner access + instructor dashboards (TBD) |
| `admin`     | Full platform control / analytics                | Everything, including `/admin/*` APIs        |

Every user automatically receives the `learner` role the first time they authenticate (Google or any OpenID provider). To grant elevated access:

1. **List users and inspect roles**
   ```bash
   curl -H "Authorization: Bearer <admin_token>" \
     "http://localhost:8000/api/v1/admin/users?limit=50&skip=0"
   ```
2. **Promote to admin (replace entire role list)**
   ```bash
   curl -X PUT -H "Authorization: Bearer <admin_token>" \
        -H "Content-Type: application/json" \
        -d '{"roles":["admin"]}' \
        "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011/roles"
   ```
   This ensures the user now carries only the `admin` role (and the legacy `is_admin` flag becomes `true`).

3. **Add or remove a single role (incremental updates)**
   ```bash
   # Add instructor role in addition to existing roles
   curl -X POST -H "Authorization: Bearer <admin_token>" \
        "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011/roles/instructor"

   # Remove instructor role but keep others (at least learner remains)
   curl -X DELETE -H "Authorization: Bearer <admin_token>" \
        "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011/roles/instructor"
   ```

> **Tip:** If you previously toggled `is_admin` directly in MongoDB, make sure to also set `roles: ["admin"]` (or use the endpoints above) so new role-based helpers stay in sync.

## 🚀 Complete Admin Endpoints Usage

### 1. User & Role Management

**List users**
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/users?limit=50&skip=0"
```

**Fetch a single user**
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011"
```

**Replace roles**
```bash
curl -X PUT -H "Authorization: Bearer <admin_token>" \
     -H "Content-Type: application/json" \
     -d '{"roles":["admin"]}' \
     "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011/roles"
```

**Add / remove a single role**
```bash
curl -X POST -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011/roles/instructor"

curl -X DELETE -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/users/507f1f77bcf86cd799439011/roles/instructor"
```

### 2. Get All Continue Watching Items (Platform-wide)

**Endpoint:** `GET /admin/continue-watching`

```bash
# Get all continue watching items across all users
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching?limit=50&skip=0"
```

**Query Parameters:**
- `limit`: Number of items to return (1-1000, default: 100)
- `skip`: Number of items to skip for pagination

**Example Response:**
```json
[
  {
    "_id": "64d5f8a9b4f7a2c1e4f8b9c4",
    "userId": "507f1f77bcf86cd799439011",
    "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
    "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
    "title": "Introduction to Python",
    "currentTime": 1250,
    "duration": 3600,
    "progressPercentage": 35,
    "completed": false,
    "lastWatchedAt": "2024-01-15T10:30:00Z",
    "deviceInfo": {
      "platform": "Windows",
      "browser": "Chrome",
      "deviceType": "Desktop"
    }
  }
]
```

### 3. Get Continue Watching by Course

**Endpoint:** `GET /admin/continue-watching/course/{course_id}`

```bash
# Get all progress for a specific course
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/course/64d5f8a9b4f7a2c1e4f8b9c2?limit=100"
```

**Use Case:** Course analytics - see how users are progressing through a specific course.

### 4. Get Recent Platform Activity

**Endpoint:** `GET /admin/continue-watching/activity/recent`

```bash
# Get recent watch activity across all users
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/activity/recent?hours=24&limit=100"
```

**Query Parameters:**
- `hours`: Hours to look back (1-168, default: 24)
- `limit`: Number of items to return (1-1000, default: 100)

**Use Case:** Real-time dashboard of platform activity.

### 5. Get Popular Devices Across Platform

**Endpoint:** `GET /admin/continue-watching/devices/popular`

```bash
# Get most popular devices and platforms
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/admin/continue-watching/devices/popular?limit=10"
```

**Example Response:**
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

**Use Case:** Device analytics for platform optimization.

### 6. Bulk Update Progress

**Endpoint:** `POST /admin/continue-watching/bulk-update`

```bash
# Bulk update progress for multiple users
curl -X POST -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '[
    {
      "userId": "507f1f77bcf86cd799439011",
      "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
      "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
      "sectionId": "64d5f8a9b4f7a2c1e4f8b9c3",
      "currentTime": 1200,
      "duration": 3600,
      "progressPercentage": 33,
      "completed": false
    },
    {
      "userId": "507f1f77bcf86cd799439012", 
      "contentId": "64d5f8a9b4f7a2c1e4f8b9c5",
      "courseId": "64d5f8a9b4f7a2c1e4f8b9c6",
      "sectionId": "64d5f8a9b4f7a2c1e4f8b9c7",
      "currentTime": 1800,
      "duration": 3600,
      "progressPercentage": 50,
      "completed": false
    }
  ]' \
  "http://localhost:8000/api/v1/admin/continue-watching/bulk-update"
```

**Response:**
```json
{
  "processed": 2,
  "updated": 2,
  "errors": []
}
```

**Use Case:** Data migration, batch corrections, or importing progress from other systems.

## 🔍 Admin-Enhanced Regular Endpoints

Admins can also access other users' data through regular endpoints by providing `user_id` parameter:

### 1. Get Any User's Continue Watching

```bash
# Admin can get any user's continue watching
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/continue-watching?user_id=507f1f77bcf86cd799439011"

# Regular users can only get their own data
curl -H "Authorization: Bearer <user_token>" \
  "http://localhost:8000/api/v1/continue-watching"  # Gets own data only
```

### 2. Get Any User's Watch Statistics

```bash
# Admin can get any user's statistics
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/continue-watching/stats?user_id=507f1f77bcf86cd799439011"

# Specific endpoint for user stats (admin only)
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8000/api/v1/users/507f1f77bcf86cd799439011/continue-watching/stats"
```

### 3. Create/Update Progress for Any User

```bash
# Admin can create progress for any user
curl -X POST -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "userId": "507f1f77bcf86cd799439011",
    "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
    "contentId": "64d5f8a9b4f7a2c1e4f8b9c1",
    "currentTime": 1500
  }' \
  "http://localhost:8000/api/v1/continue-watching?user_id=507f1f77bcf86cd799439011"

# Or use the dedicated admin endpoint
curl -X POST -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "courseId": "64d5f8a9b4f7a2c1e4f8b9c2",
    "contentId": "64d5f8a9b4f7a2c1e4f8b9c1", 
    "currentTime": 1500
  }' \
  "http://localhost:8000/api/v1/users/507f1f77bcf86cd799439011/continue-watching"
```

## 💻 Frontend Admin Dashboard Examples

### 1. Admin Dashboard Component

```javascript
class AdminContinueWatchingDashboard {
  constructor(containerId, authToken) {
    this.container = document.getElementById(containerId);
    this.authToken = authToken;
    
    this.loadAdminData();
  }
  
  async loadAdminData() {
    try {
      const [allProgress, popularDevices, recentActivity] = await Promise.all([
        this.fetchAllProgress(),
        this.fetchPopularDevices(), 
        this.fetchRecentActivity()
      ]);
      
      this.renderDashboard(allProgress, popularDevices, recentActivity);
    } catch (error) {
      console.error('Failed to load admin data:', error);
    }
  }
  
  async fetchAllProgress() {
    const response = await fetch('/api/v1/admin/continue-watching?limit=100', {
      headers: { 'Authorization': `Bearer ${this.authToken}` }
    });
    return response.json();
  }
  
  async fetchPopularDevices() {
    const response = await fetch('/api/v1/admin/continue-watching/devices/popular?limit=10', {
      headers: { 'Authorization': `Bearer ${this.authToken}` }
    });
    return response.json();
  }
  
  async fetchRecentActivity() {
    const response = await fetch('/api/v1/admin/continue-watching/activity/recent?hours=24&limit=50', {
      headers: { 'Authorization': `Bearer ${this.authToken}` }
    });
    return response.json();
  }
  
  renderDashboard(progress, devices, activity) {
    this.container.innerHTML = `
      <div class="admin-dashboard">
        <h1>Continue Watching Admin Dashboard</h1>
        
        <div class="stats-overview">
          <div class="stat-card">
            <h3>Total Active Sessions</h3>
            <div class="stat-value">${progress.length}</div>
          </div>
          <div class="stat-card">
            <h3>Unique Devices</h3>
            <div class="stat-value">${devices.length}</div>
          </div>
          <div class="stat-card">
            <h3>Recent Activity (24h)</h3>
            <div class="stat-value">${activity.length}</div>
          </div>
        </div>
        
        <div class="dashboard-grid">
          <div class="section">
            <h2>Popular Devices</h2>
            <div class="devices-list">
              ${devices.map(device => `
                <div class="device-item">
                  <strong>${device.deviceType} - ${device.platform}</strong>
                  <span>${device.browser}</span>
                  <div class="device-stats">
                    <small>Users: ${device.userCount} | Sessions: ${device.totalSessions}</small>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>
          
          <div class="section">
            <h2>Recent Activity</h2>
            <div class="activity-list">
              ${activity.slice(0, 10).map(item => `
                <div class="activity-item">
                  <div class="activity-content">
                    <strong>${item.title}</strong>
                    <span>User: ${item.userId.substring(0, 8)}...</span>
                  </div>
                  <div class="activity-meta">
                    <span>${Math.round(item.progressPercentage)}%</span>
                    <small>${new Date(item.lastWatchedAt).toLocaleTimeString()}</small>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>
        </div>
        
        <div class="section">
          <h2>All Progress Sessions</h2>
          <div class="progress-table">
            <table>
              <thead>
                <tr>
                  <th>User</th>
                  <th>Content</th>
                  <th>Progress</th>
                  <th>Device</th>
                  <th>Last Watched</th>
                </tr>
              </thead>
              <tbody>
                ${progress.map(item => `
                  <tr>
                    <td>${item.userId.substring(0, 8)}...</td>
                    <td>${item.title}</td>
                    <td>
                      <div class="progress-bar">
                        <div class="progress-fill" style="width: ${item.progressPercentage}%"></div>
                      </div>
                      <span>${Math.round(item.progressPercentage)}%</span>
                    </td>
                    <td>${item.deviceInfo.deviceType} (${item.deviceInfo.platform})</td>
                    <td>${new Date(item.lastWatchedAt).toLocaleString()}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }
}

// Usage
const adminDashboard = new AdminContinueWatchingDashboard('admin-dashboard', 'admin_jwt_token');
```

### 2. User Management Component

```javascript
class UserProgressManager {
  constructor(containerId, authToken) {
    this.container = document.getElementById(containerId);
    this.authToken = authToken;
    
    this.loadUserProgress();
  }
  
  async loadUserProgress(userId = null) {
    try {
      const url = userId 
        ? `/api/v1/continue-watching?user_id=${userId}`
        : '/api/v1/admin/continue-watching?limit=200';
      
      const response = await fetch(url, {
        headers: { 'Authorization': `Bearer ${this.authToken}` }
      });
      
      const progress = await response.json();
      this.renderUserProgress(progress, userId);
    } catch (error) {
      console.error('Failed to load user progress:', error);
    }
  }
  
  renderUserProgress(progress, userId) {
    this.container.innerHTML = `
      <div class="user-progress-manager">
        <h2>${userId ? `Progress for User: ${userId}` : 'All User Progress'}</h2>
        
        <div class="user-search">
          <input type="text" id="user-search-input" placeholder="Enter User ID to filter...">
          <button onclick="searchUser()">Search</button>
          <button onclick="clearSearch()">Show All</button>
        </div>
        
        <div class="progress-stats">
          <div>Total Sessions: ${progress.length}</div>
          <div>Completed: ${progress.filter(p => p.completed).length}</div>
          <div>In Progress: ${progress.filter(p => !p.completed).length}</div>
        </div>
        
        <div class="progress-list">
          ${progress.map(item => `
            <div class="progress-item">
              <div class="progress-info">
                <h4>${item.title}</h4>
                <p>User: ${item.userId} | Course: ${item.courseId.substring(0, 8)}...</p>
                <div class="progress-bar">
                  <div class="progress-fill" style="width: ${item.progressPercentage}%"></div>
                </div>
                <span>${Math.round(item.progressPercentage)}% (${this.formatTime(item.currentTime)} / ${this.formatTime(item.duration)})</span>
              </div>
              <div class="progress-actions">
                <button onclick="markAsCompleted('${item.contentId}', '${item.userId}')">
                  Mark Complete
                </button>
                <button onclick="resetProgress('${item.contentId}', '${item.userId}')">
                  Reset
                </button>
                <button onclick="viewDetails('${item._id}')">
                  Details
                </button>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }
  
  formatTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);
    return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
  }
  
  async markAsCompleted(contentId, userId) {
    try {
      await fetch(`/api/v1/users/${userId}/continue-watching/content/${contentId}/complete`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${this.authToken}` }
      });
      this.loadUserProgress(userId);
    } catch (error) {
      console.error('Failed to mark as completed:', error);
    }
  }
  
  async resetProgress(contentId, userId) {
    try {
      await fetch(`/api/v1/continue-watching/content/${contentId}/reset?user_id=${userId}`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${this.authToken}` }
      });
      this.loadUserProgress(userId);
    } catch (error) {
      console.error('Failed to reset progress:', error);
    }
  }
}

// Usage
const userManager = new UserProgressManager('user-manager', 'admin_jwt_token');
```

## 🛡️ Security Features

1. **Role-Based Access**: Learner endpoints require the `learner` role, while `/admin/*` endpoints enforce the `admin` role (the `is_admin` flag mirrors this automatically)
2. **Input Validation**: All user IDs and parameters are validated
3. **Error Handling**: Proper error messages without exposing sensitive information
4. **Rate Limiting**: Can be integrated with FastAPI rate limiting middleware

## 📊 Use Cases for Admin Features

1. **Platform Analytics**: Understand user behavior and engagement
2. **Troubleshooting**: Help users with progress issues
3. **Data Migration**: Import/export progress data
4. **Course Analytics**: See which courses/content are most engaging
5. **Device Optimization**: Optimize platform for popular devices
6. **User Support**: Assist users with cross-device sync issues

The admin functionality is **fully implemented and production-ready** with comprehensive access controls, analytics capabilities, and management tools!