# RAFAIL REST API Reference
**Complete API Documentation for Android/Web Frontend**

Base URL: `http://YOUR_IP:8000/api/`

---

## 🔐 Authentication

### Register New User
```http
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword",
  "name": "John Doe",
  "phone": "+919876543210"
}
```

**Response (200):**
```json
{
  "success": true,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": "abc123def456",
    "email": "user@example.com",
    "name": "John Doe",
    "phone": "+919876543210"
  }
}
```

**Error (400):**
```json
{
  "success": false,
  "error": "Email already registered"
}
```

---

### User Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword"
}
```

**Response (200):**
```json
{
  "success": true,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": { /* same as register */ }
}
```

**Error (401):**
```json
{
  "success": false,
  "error": "Invalid credentials"
}
```

---

## 📞 Call Management

### Notify Incoming Call
```http
POST /api/call/incoming
Content-Type: application/json

{
  "caller_number": "+919876543210",
  "caller_name": "Amit Sharma",  // optional
  "timestamp": 1673500000
}
```

**Response (200):**
```json
{
  "success": true,
  "call_id": "call_abc123def456",
  "action": "answer",
  "message": "Call will be handled by assistant"
}
```

---

### Handle Call (User Decision)
```http
POST /api/call/handle
Authorization: Bearer {token}
Content-Type: application/json

{
  "call_id": "call_abc123def456",
  "action": "assistant_handle",  // or "user_handle", "decline"
  "user_token": "{jwt_token}"
}
```

**Response (200):**
```json
{
  "success": true,
  "call_id": "call_abc123def456",
  "status": "assistant_handling",
  "message": "RAFAIL is handling the call"
}
```

**Actions:**
- `assistant_handle` - Let RAFAIL answer
- `user_handle` - Transfer to user
- `decline` - Decline the call

---

### End Call & Save Summary
```http
POST /api/call/end
Authorization: Bearer {token}
Content-Type: application/json

{
  "call_id": "call_abc123def456",
  "duration": 120,  // seconds
  "user_token": "{jwt_token}"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Call ended and summary saved"
}
```

---

### Get All Call Summaries
```http
GET /api/call/summaries
Authorization: Bearer {token}
```

**Response (200):**
```json
{
  "success": true,
  "summaries": [
    {
      "id": "call_abc123def456",
      "caller_name": "Amit Sharma",
      "caller_number": "+919876543210",
      "emotion": "urgent",
      "message": "Meeting time changed to 5 PM",
      "urgency": "high",
      "timestamp": 1673500000,
      "duration": 120,
      "transcription": "Sir, meeting ka time 5 baje kar diya hai...",
      "handled_by": "assistant"
    }
  ]
}
```

**Emotion Types:**
- `calm` - Normal conversation
- `urgent` - Time-sensitive matter
- `angry` - Frustrated caller
- `sad` - Upset caller
- `neutral` - Unknown emotion

**Urgency Levels:**
- `low` - Can wait
- `medium` - Normal priority
- `high` - Time-sensitive

---

### Get Single Call Summary
```http
GET /api/call/summary/{call_id}
Authorization: Bearer {token}
```

**Response (200):**
```json
{
  "id": "call_abc123def456",
  "caller_name": "Amit Sharma",
  "caller_number": "+919876543210",
  "emotion": "urgent",
  "message": "Meeting time changed",
  "urgency": "high",
  "timestamp": 1673500000,
  "duration": 120,
  "transcription": "Full conversation text...",
  "handled_by": "assistant"
}
```

---

## ⚙️ User Settings

### Get User Settings
```http
GET /api/user/settings
Authorization: Bearer {token}
```

**Response (200):**
```json
{
  "voice_style": "warm",
  "voice_speed": 1.0,
  "language": "hi",
  "ask_before_answering": true,
  "auto_answer_when_busy": true,
  "memory_enabled": true,
  "status_mode": "available"
}
```

**Voice Styles:**
- `warm` - Friendly and welcoming
- `professional` - Formal and business-like
- `calm` - Soothing and relaxed
- `energetic` - Upbeat and enthusiastic

**Status Modes:**
- `available` - Ready to take calls
- `busy` - Prefers assistant to handle
- `dnd` - Do Not Disturb (decline all)

---

### Update User Settings
```http
PUT /api/user/settings
Authorization: Bearer {token}
Content-Type: application/json

{
  "voice_style": "professional",
  "voice_speed": 1.2,
  "language": "hi",
  "ask_before_answering": false,
  "auto_answer_when_busy": true,
  "memory_enabled": true,
  "status_mode": "busy"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Settings updated successfully"
}
```

---

### Update Status Only
```http
PUT /api/user/status
Authorization: Bearer {token}
Content-Type: application/json

{
  "status": "busy"  // "available", "busy", "dnd"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Status updated to busy"
}
```

---

## 🎤 Voice & Assistant

### Get Available Voices
```http
GET /api/assistant/voices
```

**Response (200):**
```json
{
  "voices": [
    {
      "id": "warm",
      "name": "Warm & Friendly",
      "description": "मिलनसार और दोस्ताना आवाज़",
      "language": "hi"
    },
    {
      "id": "professional",
      "name": "Professional",
      "description": "व्यावसायिक और औपचारिक आवाज़",
      "language": "hi"
    },
    {
      "id": "calm",
      "name": "Calm & Soothing",
      "description": "शांत और आरामदायक आवाज़",
      "language": "hi"
    },
    {
      "id": "energetic",
      "name": "Energetic",
      "description": "ऊर्जावान और उत्साही आवाज़",
      "language": "hi"
    }
  ]
}
```

---

### Test Voice
```http
POST /api/assistant/voice/test
Content-Type: application/json

{
  "voice_id": "warm",
  "text": "नमस्ते, मैं RAFail बोल रही हूँ।"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Voice test for warm completed"
}
```

---

## 🧠 Memory Management

### Get All Relationships
```http
GET /api/memory/relationships
Authorization: Bearer {token}
```

**Response (200):**
```json
{
  "relationships": [
    {
      "phone": "abc123def456...",
      "name": "Amit Sharma",
      "relation": "work",
      "notes": "Project manager, usually calls about deadlines"
    },
    {
      "phone": "xyz789abc012...",
      "name": "Mom",
      "relation": "family",
      "notes": "Daily evening calls"
    }
  ]
}
```

**Relation Types:**
- `work` - Professional contact
- `family` - Family member
- `friend` - Personal friend
- `service` - Service provider (bank, delivery, etc.)
- `unknown` - Unknown caller

---

### Add/Update Relationship
```http
POST /api/memory/relationship
Authorization: Bearer {token}
Content-Type: application/json

{
  "phone": "+919876543210",
  "name": "Amit Sharma",
  "relation": "work",
  "notes": "Project manager, usually calls about deadlines"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Relationship saved"
}
```

---

### Clear All Memory
```http
DELETE /api/memory/clear
Authorization: Bearer {token}
```

**Response (200):**
```json
{
  "success": true,
  "message": "All memory cleared"
}
```

**⚠️ Warning:** This permanently deletes all caller memories!

---

## 📊 Analytics

### Get Statistics
```http
GET /api/analytics/stats
Authorization: Bearer {token}
```

**Response (200):**
```json
{
  "total_calls": 45,
  "calls_handled_by_assistant": 38,
  "average_call_duration": 95,
  "most_common_emotion": "calm",
  "calls_by_urgency": {
    "low": 15,
    "medium": 22,
    "high": 8
  }
}
```

---

## 💚 Health Check

### Check API Status
```http
GET /api/health
```

**Response (200):**
```json
{
  "status": "healthy",
  "service": "RAFAIL REST API",
  "version": "1.0.0",
  "timestamp": "2026-01-12T10:30:00.000Z"
}
```

---

## 🔒 Authentication Headers

All protected endpoints require JWT token:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Token Expiry:** 30 days

**Error Response (401):**
```json
{
  "success": false,
  "error": "Invalid token"
}
```

---

## 📝 Error Responses

### Standard Error Format
```json
{
  "success": false,
  "error": "Error message description"
}
```

### HTTP Status Codes
- `200` - Success
- `400` - Bad Request (missing fields, validation error)
- `401` - Unauthorized (invalid/missing token)
- `404` - Not Found (resource doesn't exist)
- `500` - Internal Server Error

---

## 🧪 Testing with cURL

### Register User
```bash
curl -X POST http://192.168.1.100:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test123",
    "name": "Test User",
    "phone": "+919876543210"
  }'
```

### Get Call Summaries
```bash
curl http://192.168.1.100:8000/api/call/summaries \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### Update Status
```bash
curl -X PUT http://192.168.1.100:8000/api/user/status \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"status": "busy"}'
```

---

## 📱 Android Integration

### 1. Initialize API Client

```kotlin
// In RAFAILApplication.kt
ApiClient.initialize("http://192.168.1.100:8000/api/")
```

### 2. Store JWT Token

```kotlin
// After login/register
val token = response.token
sharedPreferences.edit()
    .putString("auth_token", token)
    .apply()
```

### 3. Make Authenticated Requests

```kotlin
// Add token to all requests
val token = sharedPreferences.getString("auth_token", "")
val request = originalRequest.newBuilder()
    .header("Authorization", "Bearer $token")
    .build()
```

---

## 🔄 WebSocket (Coming Soon)

Real-time call updates via WebSocket:

```
WS ws://YOUR_IP:8000/ws/call/{call_id}
```

**Message Types:**
- `speech` - Transcribed speech from caller
- `response` - Assistant's response
- `emotion` - Emotion update
- `status` - Call status change

---

## 📞 Support

For API issues:
1. Check `/api/health` endpoint
2. Verify JWT token is valid
3. Check request body format
4. Review backend logs

---

**Last Updated:** January 12, 2026  
**API Version:** 1.0.0  
**Backend:** Python Flask + SQLite
