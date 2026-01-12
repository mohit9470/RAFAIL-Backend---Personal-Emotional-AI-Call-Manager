# 🤖 RAFAIL Android App Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    ANDROID DEVICE                           │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           INCOMING CALL DETECTED                     │  │
│  │           (Android Telecom API)                      │  │
│  └─────────────────┬────────────────────────────────────┘  │
│                    │                                        │
│                    ▼                                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │        RAFAIL CALL INTERCEPTOR SERVICE               │  │
│  │        (Foreground Service)                          │  │
│  │                                                       │  │
│  │  • Captures: Caller Number, Call State              │  │
│  │  • Checks: User Status, Caller Memory               │  │
│  └─────────────────┬────────────────────────────────────┘  │
│                    │                                        │
│                    ▼                                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │     🎙️ USER CONSENT PROMPT (CRITICAL)                │  │
│  │                                                       │  │
│  │  Voice + UI:                                         │  │
│  │  "आपको [Name] से कॉल आ रही है।                      │  │
│  │   क्या आप अभी व्यस्त हैं?"                           │  │
│  │                                                       │  │
│  │  Options:                                            │  │
│  │  [मैं व्यस्त हूँ] [काट दो] [इग्नोर] [खुद बात करूँगा]  │  │
│  └─────────────────┬────────────────────────────────────┘  │
│                    │                                        │
│         ┌──────────┴──────────┐                            │
│         │                     │                            │
│    User Busy            User Available                     │
│         │                     │                            │
│         ▼                     ▼                            │
│  ┌─────────────┐      ┌─────────────┐                     │
│  │ RAFAIL      │      │ Let Ring /  │                     │
│  │ ANSWERS     │      │ User Answers│                     │
│  └──────┬──────┘      └─────────────┘                     │
│         │                                                  │
│         ▼                                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │        AUDIO CALL HANDLER                            │  │
│  │                                                       │  │
│  │  • Audio Capture (Microphone)                        │  │
│  │  • Noise Suppression (Android)                       │  │
│  │  • Speech-to-Text (Google/Android)                   │  │
│  │  • Text-to-Speech (Google/Android)                   │  │
│  └─────────────────┬────────────────────────────────────┘  │
│                    │                                        │
│                    │ WebSocket (Live)                      │
└────────────────────┼────────────────────────────────────────┘
                     │
                     │ HTTPS / WSS
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              PYTHON BACKEND (Your Server)                   │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           REST API (webhooks.py)                     │  │
│  │                                                       │  │
│  │  POST /api/call/start    → Initialize call          │  │
│  │  POST /api/call/message  → Send transcription       │  │
│  │  POST /api/call/end      → Finalize & get summary   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           WebSocket (Live Conversation)              │  │
│  │                                                       │  │
│  │  WS /ws/call/{call_id}                               │  │
│  │                                                       │  │
│  │  Android → Backend: {"text": "caller speech"}       │  │
│  │  Backend → Android: {"response": "RAFAIL reply"}    │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │        RAFAIL AI BRAIN                               │  │
│  │                                                       │  │
│  │  • Cerebras API (Ultra-fast reasoning)              │  │
│  │  • Emotion Detection                                 │  │
│  │  • Caller Memory                                     │  │
│  │  • Priority Classification                           │  │
│  │  • Voice Personality Modulation                      │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 Core Flow: Human-in-the-Loop

### **Step 1: Call Detection**
```kotlin
// Android: Detect incoming call
PhoneStateListener.onCallStateChanged(state, phoneNumber) {
    when (state) {
        TelephonyManager.CALL_STATE_RINGING -> {
            // Capture caller info
            val callerNumber = phoneNumber
            val callerName = getContactName(phoneNumber) ?: "Unknown"
            
            // Trigger user consent flow
            showUserConsentDialog(callerName, callerNumber)
        }
    }
}
```

### **Step 2: User Consent (CRITICAL)**
```kotlin
// Voice + UI Prompt
fun showUserConsentDialog(callerName: String, callerNumber: String) {
    // Speak prompt
    tts.speak(
        "आपको $callerName से कॉल आ रही है। क्या आप अभी व्यस्त हैं?",
        TextToSpeech.QUEUE_FLUSH,
        null,
        "consent_prompt"
    )
    
    // Show UI with 4 options
    // 1. मैं व्यस्त हूँ, तुम कॉल ले लो → answerCallAsAssistant()
    // 2. कॉल काट दो → declineCall()
    // 3. इग्नोर करो → ignoreCall()
    // 4. मैं खुद बात कर लूँगा → userWillAnswer()
}
```

### **Step 3: Action Mapping**
```kotlin
sealed class UserDecision {
    object Busy : UserDecision()          // RAFAIL answers
    object Decline : UserDecision()       // Cut the call
    object Ignore : UserDecision()        // Let it ring
    object UserWillAnswer : UserDecision() // User takes over
}

fun handleUserDecision(decision: UserDecision, callId: String) {
    when (decision) {
        is UserDecision.Busy -> {
            answerCallAsAssistant(callId)
            startConversationSession(callId)
        }
        is UserDecision.Decline -> {
            endCall(callId)
            notifyBackend("call_declined", callId)
        }
        is UserDecision.Ignore -> {
            // Do nothing - let Android handle it
        }
        is UserDecision.UserWillAnswer -> {
            disengageAssistant()
            // User answers normally
        }
    }
}
```

### **Step 4: Assistant Handles Call**
```kotlin
fun answerCallAsAssistant(callId: String) {
    // 1. Answer the call using Android Telecom API
    answerCall()
    
    // 2. Initialize audio streams
    setupAudioRouting()
    startMicrophoneCapture()
    
    // 3. Connect to Python backend via WebSocket
    websocketClient.connect("wss://your-server.com/ws/call/$callId")
    
    // 4. Send greeting
    val greeting = backendApi.getGreeting(callerNumber)
    speakResponse(greeting)
    
    // 5. Start listening loop
    startConversationLoop(callId)
}
```

## 📱 Android App Structure

```
app/
├── src/main/java/com/rafail/
│   ├── MainActivity.kt                    # App entry point
│   │
│   ├── services/
│   │   ├── CallInterceptorService.kt      # Foreground service (always-on)
│   │   ├── AudioCaptureService.kt         # Audio I/O handling
│   │   └── BackendConnectionService.kt    # WebSocket + REST client
│   │
│   ├── call/
│   │   ├── CallStateManager.kt            # Call state tracking
│   │   ├── UserConsentManager.kt          # Human-in-the-loop flow
│   │   ├── CallAnsweringManager.kt        # Telecom API wrapper
│   │   └── ConversationSessionManager.kt  # Manages active conversation
│   │
│   ├── audio/
│   │   ├── AudioProcessor.kt              # Noise suppression
│   │   ├── SpeechRecognizer.kt            # STT (Google Cloud Speech)
│   │   └── TextToSpeechEngine.kt          # TTS (Google Cloud TTS)
│   │
│   ├── network/
│   │   ├── RAFAILApiClient.kt             # REST API client
│   │   ├── WebSocketClient.kt             # WebSocket connection
│   │   └── models/
│   │       ├── CallStartRequest.kt
│   │       ├── MessageRequest.kt
│   │       ├── CallSummaryResponse.kt
│   │       └── LiveMessageEvent.kt
│   │
│   ├── ui/
│   │   ├── ConsentDialogActivity.kt       # User consent UI
│   │   ├── CallInProgressActivity.kt      # Shows active call
│   │   └── SummaryActivity.kt             # Shows call summary
│   │
│   ├── permissions/
│   │   └── PermissionManager.kt           # Handle all permissions
│   │
│   └── utils/
│       ├── ContactHelper.kt               # Get caller name
│       ├── NotificationHelper.kt          # Show notifications
│       └── Logger.kt                      # Logging utility
│
└── src/main/res/
    ├── layout/
    │   ├── activity_main.xml
    │   ├── dialog_consent.xml
    │   └── activity_call_in_progress.xml
    └── values/
        └── strings.xml
```

## 🔐 Permissions Flow

### **Required Permissions**
```xml
<!-- AndroidManifest.xml -->
<manifest>
    <!-- Call Detection & Handling -->
    <uses-permission android:name="android.permission.READ_PHONE_STATE" />
    <uses-permission android:name="android.permission.ANSWER_PHONE_CALLS" />
    <uses-permission android:name="android.permission.READ_CALL_LOG" />
    <uses-permission android:name="android.permission.READ_CONTACTS" />
    
    <!-- Audio -->
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />
    
    <!-- Service -->
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />
    
    <!-- Network -->
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    
    <!-- Bluetooth (for headsets) -->
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />
</manifest>
```

### **Permission Request Flow**
```kotlin
class PermissionManager(private val activity: Activity) {
    
    private val requiredPermissions = arrayOf(
        Manifest.permission.READ_PHONE_STATE,
        Manifest.permission.ANSWER_PHONE_CALLS,
        Manifest.permission.RECORD_AUDIO,
        Manifest.permission.READ_CONTACTS
    )
    
    fun requestAllPermissions() {
        // Explain each permission to user
        showPermissionExplanationDialog {
            ActivityCompat.requestPermissions(
                activity,
                requiredPermissions,
                PERMISSION_REQUEST_CODE
            )
        }
    }
    
    private fun showPermissionExplanationDialog(onAccept: () -> Unit) {
        AlertDialog.Builder(activity)
            .setTitle("Permissions Required")
            .setMessage("""
                RAFAIL needs these permissions to work:
                
                📞 Phone: Detect incoming calls
                🎤 Microphone: Listen to caller
                👤 Contacts: Show caller names
                
                Your privacy is protected. All data stays secure.
            """.trimIndent())
            .setPositiveButton("Allow") { _, _ -> onAccept() }
            .setNegativeButton("Cancel", null)
            .show()
    }
}
```

## 🔄 Call State Machine

```kotlin
sealed class CallState {
    object Idle : CallState()
    data class Ringing(val callerNumber: String) : CallState()
    object AwaitingUserConsent : CallState()
    object AssistantAnswering : CallState()
    object ConversationActive : CallState()
    object ConversationEnding : CallState()
    object CallEnded : CallState()
    object UserAnswered : CallState()
}

class CallStateManager {
    private var currentState: CallState = CallState.Idle
    
    fun transitionTo(newState: CallState) {
        val validTransition = when (currentState to newState) {
            CallState.Idle to CallState.Ringing -> true
            CallState.Ringing to CallState.AwaitingUserConsent -> true
            CallState.AwaitingUserConsent to CallState.AssistantAnswering -> true
            CallState.AwaitingUserConsent to CallState.UserAnswered -> true
            CallState.AssistantAnswering to CallState.ConversationActive -> true
            CallState.ConversationActive to CallState.ConversationEnding -> true
            CallState.ConversationEnding to CallState.CallEnded -> true
            else -> false
        }
        
        if (validTransition) {
            currentState = newState
            onStateChanged(newState)
        } else {
            Log.e("CallState", "Invalid transition: $currentState -> $newState")
        }
    }
}
```

## 📡 Android ↔ Python API Contract

### **REST API Endpoints**

#### **1. Start Call Session**
```kotlin
// Android Request
POST /api/call/start
{
    "call_id": "uuid",
    "caller_number": "+919876543210",
    "caller_name": "Amit Sharma",
    "timestamp": "2026-01-12T00:30:00Z",
    "user_status": "busy"
}

// Python Response
{
    "status": "initialized",
    "call_id": "uuid",
    "greeting": "नमस्ते अमित जी, मैं RAFail बोल रही हूँ...",
    "language": "hi",
    "websocket_url": "wss://server.com/ws/call/uuid"
}
```

#### **2. Send Message (Transcribed Speech)**
```kotlin
// Android Request
POST /api/call/message
{
    "call_id": "uuid",
    "text": "मुझे उनसे urgent बात करनी है",
    "confidence": 0.92,
    "timestamp": "2026-01-12T00:30:15Z"
}

// Python Response
{
    "status": "processed",
    "response": "मैं समझ गई। क्या आप अपना नाम बता सकते हैं?",
    "emotion_detected": "urgent",
    "requires_confirmation": false
}
```

#### **3. End Call & Get Summary**
```kotlin
// Android Request
POST /api/call/end
{
    "call_id": "uuid",
    "duration_seconds": 45,
    "ended_by": "caller"
}

// Python Response
{
    "status": "completed",
    "summary": {
        "caller_name": "Amit Sharma",
        "emotional_tone": "Urgent",
        "purpose": "Meeting update",
        "message": "Meeting time changed to 5 PM",
        "urgency": "Important",
        "priority": "🟠 Important",
        "callback_preference": "WhatsApp",
        "confidence_level": "High"
    }
}
```

### **WebSocket Protocol**

```kotlin
// Connection
WS /ws/call/{call_id}
Authorization: Bearer {auth_token}

// Android → Backend (Live Speech)
{
    "type": "speech",
    "text": "caller transcribed speech chunk",
    "confidence": 0.89,
    "is_final": false
}

// Backend → Android (Live Response)
{
    "type": "response",
    "text": "RAFAIL's response text",
    "emotion": "calm",
    "tts_config": {
        "pitch": -1.0,
        "speed": 0.92,
        "pause_ms": 400
    }
}

// Backend → Android (Emotion Update)
{
    "type": "emotion_update",
    "emotion": "angry",
    "confidence": 0.87,
    "strategy": "de-escalate"
}

// Backend → Android (Request Confirmation)
{
    "type": "confirm_request",
    "text": "मैं कन्फ़र्म कर रही हूँ — आपका नाम अमित शर्मा है?",
    "requires_yes_no": true
}
```

## 🎤 Audio Processing Pipeline (Android)

```kotlin
class AudioProcessor {
    private val audioRecord: AudioRecord
    private val noiseSuppressor: NoiseSuppressor
    private val echoCanceler: AcousticEchoCanceler
    private val speechRecognizer: SpeechRecognizer
    
    fun startProcessing() {
        // 1. Capture audio from microphone
        audioRecord.startRecording()
        
        // 2. Apply noise suppression
        noiseSuppressor.enable()
        echoCanceler.enable()
        
        // 3. Process in chunks
        while (isProcessing) {
            val audioData = captureAudioChunk()
            val cleanedAudio = applyNoiseReduction(audioData)
            
            // 4. Send to Speech-to-Text
            val transcription = speechRecognizer.recognize(cleanedAudio)
            
            // 5. Send to backend
            websocket.send(MessageEvent(
                text = transcription.text,
                confidence = transcription.confidence
            ))
        }
    }
    
    fun speakResponse(text: String, ttsConfig: TTSConfig) {
        textToSpeech.speak(
            text,
            TextToSpeech.QUEUE_ADD,
            bundleOf(
                TextToSpeech.Engine.KEY_PARAM_PITCH to ttsConfig.pitch,
                TextToSpeech.Engine.KEY_PARAM_SPEED to ttsConfig.speed
            ),
            "rafail_response"
        )
    }
}
```

## 🔒 Safety & Privacy

### **What Android Stores**
- ✅ Call logs (encrypted)
- ✅ User preferences
- ✅ App settings
- ❌ NO audio recordings
- ❌ NO transcriptions (only sent to backend)
- ❌ NO caller personal data

### **Data Flow**
```
Microphone → Noise Reduction → STT → Backend (via HTTPS)
Backend Response → TTS → Speaker
Summary → Encrypted Storage (Android) → User Notification
```

### **User Control**
- Can disable assistant anytime
- Can wipe all data
- Can review all call summaries
- Can block specific callers

## 📊 Flowchart: Complete Call Cycle

```
[Incoming Call Detected]
         ↓
[Read Caller Info from Contacts]
         ↓
[Show Notification + Voice Prompt]
    "आपको [Name] से कॉल आ रही है"
         ↓
    ┌────┴────┐
    │ User    │
    │ Choice? │
    └────┬────┘
         │
    ┌────┴─────────┬──────────┬─────────┐
    │              │          │         │
[Busy]      [Decline]   [Ignore]  [User Takes]
    │              │          │         │
    ▼              ▼          ▼         ▼
[Answer Call] [End Call]  [Do    [Disengage]
    │                      Nothing]
    ▼
[Start Audio I/O]
    ↓
[Connect WebSocket]
    ↓
[Send Greeting via TTS]
    ↓
[Listen to Caller]
    ↓
[STT → Backend]
    ↓
[Backend → Response]
    ↓
[TTS → Speak]
    ↓
[Loop until call ends]
    ↓
[Get Summary from Backend]
    ↓
[Show to User]
    ↓
[Store Encrypted Summary]
    ↓
[Send Notification]
```

## 🚀 Deployment Checklist

### **Backend (Python)**
- [ ] Deploy on server with HTTPS
- [ ] Configure WebSocket endpoint
- [ ] Set up Cerebras API key
- [ ] Test all REST endpoints
- [ ] Enable CORS for Android app

### **Android App**
- [ ] Request all permissions on first run
- [ ] Test call interception
- [ ] Test user consent flow
- [ ] Test audio I/O with real calls
- [ ] Test WebSocket connection
- [ ] Test TTS/STT in Hindi
- [ ] Test with different Android versions
- [ ] Test with Bluetooth headsets
- [ ] Optimize battery usage
- [ ] Add crash reporting

### **Testing Scenarios**
1. **Happy Path**: User busy → Assistant answers → Normal conversation → Summary
2. **Decline**: User declines → Call cut immediately
3. **Ignore**: User ignores → Phone rings normally
4. **User Takes**: User wants to answer → Assistant disengages
5. **Noisy Environment**: Background noise → Noise suppression works
6. **Emotional Caller**: Angry caller → RAFAIL de-escalates
7. **Network Issues**: Backend unreachable → Graceful fallback
8. **Permission Denied**: User denies permission → App explains why needed

---

**This architecture ensures**:
✅ Human-in-the-loop (no auto-answer)
✅ Privacy-first (data encrypted, not stored locally)
✅ Reliable (foreground service, proper error handling)
✅ Efficient (minimal battery drain)
✅ Scalable (WebSocket for live, REST for summaries)
