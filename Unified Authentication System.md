# 🔐 Unified Authentication System

This system provides a seamless authentication experience where users can:
- **Sign up with Google OAuth** 
- **Sign up with local username/password**
- **Use the same email for both methods** - pointing to the same user identity
- **Add password to social accounts** for flexible login options

## 🎯 Key Features

### Unified User Identity
- **Single User Record**: Each email address corresponds to one user identity
- **Flexible Authentication**: Users can login with either method
- **Seamless Migration**: Social users can add passwords later
- **Consistent Experience**: Same user data regardless of login method

### Authentication Methods

1. **Local Authentication** (`/auth/local/*`)
   - Username/password registration and login
   - Password reset functionality
   - Profile management

2. **Social Authentication** (`/auth/{provider}/*`)
   - Google OAuth integration
   - Automatic user creation/update
   - Same user identity as local auth

3. **Hybrid Authentication** (`/auth/hybrid/*`)
   - Set passwords for social users
   - Convert social accounts to local
   - Unified login for both user types

## 🚀 Quick Start

### 1. User Registration Flows

#### Option A: Social Registration (Google)
```bash
# 1. User clicks "Sign in with Google"
GET /api/v1/auth/google/login

# 2. Google OAuth callback creates user
GET /api/v1/auth/google/callback?code=...&state=...

# 3. User gets JWT tokens and is logged in
```

#### Option B: Local Registration
```bash
# 1. User registers with email/username/password
POST /api/v1/auth/local/register
{
  "email": "user@example.com",
  "username": "johndoe", 
  "password": "securepass123",
  "name": "John Doe"
}

# 2. User gets JWT tokens and is logged in
```

### 2. Unified Login Options

#### For Local Users:
```bash
POST /api/v1/auth/local/login
{
  "username": "johndoe",  # or "user@example.com"
  "password": "securepass123"
}
```

#### For Social Users (after setting password):
```bash
POST /api/v1/auth/local/login
{
  "username": "user@example.com",  # Use email as username
  "password": "theirpassword"
}
```

#### For Any User with Password:
```bash
POST /api/v1/auth/hybrid/login
{
  "username": "user@example.com",  # email or username
  "password": "theirpassword"
}
```

### 3. Adding Password to Social Accounts

#### Check if user can set password:
```bash
GET /api/v1/auth/hybrid/can-set-password/user@gmail.com
```

#### Set password (keep social provider):
```bash
POST /api/v1/auth/hybrid/set-password
{
  "email": "user@gmail.com",
  "password": "newpassword123"
}
```

#### Convert to local account:
```bash
POST /api/v1/auth/hybrid/convert-to-local
{
  "email": "user@gmail.com", 
  "password": "newpassword123"
}
```

## 📊 User Identity Flow

```mermaid
flowchart TD
    A[User Attempts Login] --> B{Check Email in Database}
    
    B --> C[Email Found?]
    C -->|No| D[Create New User<br/>Based on Auth Method]
    C -->|Yes| E[Get Existing User]
    
    E --> F{Auth Method}
    F -->|Local| G[Verify Password]
    F -->|Social| H{Has Password Set?}
    
    H -->|Yes| I[Verify Password]
    H -->|No| J[Redirect to Social Provider]
    
    G --> K[Login Success]
    I --> K
    J --> K
    D --> K
    
    K --> L[Same User Identity<br/>Access to All User Data]
```

## 🔄 Authentication Scenarios

```mermaid
stateDiagram-v2
    [*] --> Unauthenticated
    
    Unauthenticated --> LocalRegistration: Register with email/password
    Unauthenticated --> SocialRegistration: Sign in with Google
    Unauthenticated --> HybridLogin: Login with email/password
    
    LocalRegistration --> AuthenticatedLocal: Success
    SocialRegistration --> AuthenticatedSocial: Success
    HybridLogin --> AuthenticatedHybrid: Success
    
    AuthenticatedSocial --> AddPassword: Set password
    AddPassword --> AuthenticatedHybrid: Password added
    
    AuthenticatedHybrid --> ConvertToLocal: Convert account
    ConvertToLocal --> AuthenticatedLocal: Converted
    
    note right of AuthenticatedHybrid
        Can login with either
        social or password
    end note
    
    AuthenticatedLocal --> [*]: Logout
    AuthenticatedSocial --> [*]: Logout
    AuthenticatedHybrid --> [*]: Logout
```

## 🔧 API Endpoints

### Local Authentication
- `POST /auth/local/register` - Create new local user
- `POST /auth/local/login` - Login with username/email + password  
- `POST /auth/local/change-password` - Change password
- `POST /auth/local/forgot-password` - Request password reset
- `POST /auth/local/reset-password` - Reset password with token

### Hybrid Authentication
- `POST /auth/hybrid/login` - Unified login for all users with passwords
- `POST /auth/hybrid/set-password` - Add password to social account
- `POST /auth/hybrid/convert-to-local` - Convert social to local account
- `GET /auth/hybrid/can-set-password/{email}` - Check password setup capability

### Social Authentication
- `GET /auth/{provider}/login` - Initiate social auth
- `GET /auth/{provider}/callback` - Social auth callback

### Common Endpoints
- `POST /auth/refresh` - Refresh access token
- `GET /auth/me` - Get current user info
- `GET /auth/providers` - List available auth methods

## 💾 Database Schema

```mermaid
erDiagram
    USERS {
        string _id PK
        string email UK "Primary identifier"
        string username "For local users"
        string password_hash "BCrypt hashed"
        string provider "local|google"
        string provider_id "Social provider ID"
        string name
        array roles
        boolean is_active
        boolean email_verified
        datetime created_at
        datetime updated_at
        datetime last_login
    }
    
    USERS ||--o{ SESSIONS : has
    USERS ||--o{ PASSWORD_RESETS : requests
    
    SESSIONS {
        string _id PK
        string user_id FK
        string access_token
        string refresh_token
        datetime expires_at
        datetime created_at
    }
    
    PASSWORD_RESETS {
        string _id PK
        string user_id FK
        string token
        datetime expires_at
        boolean used
        datetime created_at
    }
```

## 🛡️ Security Features

- **Password Hashing**: BCrypt for secure password storage
- **JWT Tokens**: Stateless authentication with expiration
- **Input Validation**: Comprehensive request validation
- **Email Uniqueness**: One user identity per email address
- **Token Refresh**: Secure token refresh mechanism
- **Password Strength**: Minimum 8-character requirement

## 🔄 Migration Scenarios

### Scenario 1: Social User Adds Password
```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API
    participant DB as Database
    
    U->>F: Clicks "Add Password"
    F->>A: GET /auth/hybrid/can-set-password/user@email.com
    A->>DB: Check user exists & no password
    DB->>A: User found, no password
    A->>F: Can set password: true
    
    U->>F: Enters new password
    F->>A: POST /auth/hybrid/set-password
    A->>DB: Hash password & update user
    DB->>A: User updated
    A->>F: Password set successfully
    
    Note over U,F: User can now login with email/password
```

### Scenario 2: Unified Login Flow
```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API
    participant DB as Database
    
    U->>F: Enters email & password
    F->>A: POST /auth/hybrid/login
    A->>DB: Find user by email
    DB->>A: User found (social with password)
    A->>A: Verify password hash
    A->>DB: Update last_login
    A->>F: Return JWT tokens + user data
    F->>U: Login successful
```

## 📝 Usage Examples

### Frontend Integration

```javascript
// Check available auth methods
const response = await fetch('/api/v1/auth/providers');
const { providers } = await response.json();

// Unified login function
async function loginUser(email, password) {
  const response = await fetch('/api/v1/auth/hybrid/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: email, password })
  });
  
  if (response.ok) {
    const { access_token, refresh_token, user } = await response.json();
    // Store tokens and update UI
    return user;
  } else {
    throw new Error('Login failed');
  }
}

// Add password to social account
async function addPasswordToSocialAccount(email, password) {
  const response = await fetch('/api/v1/auth/hybrid/set-password', {
    method: 'POST', 
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });
  
  return await response.json();
}
```

## 🚀 Implementation Steps

### 1. Update Dependencies
```bash
pip install -r requirements.txt
```

### 2. Required Files
- `auth/models.py` - Updated user models
- `auth/service.py` - Enhanced auth service with hybrid methods
- `routers/auth.py` - Complete authentication endpoints

### 3. Environment Variables
```env
AUTH_ENABLED=true
JWT_SECRET_KEY=your-super-secret-key
GOOGLE_OAUTH_CLIENT_ID=your-google-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-google-client-secret
```

This unified authentication system provides maximum flexibility while maintaining a single source of truth for user identity, ensuring a seamless experience across different authentication methods.