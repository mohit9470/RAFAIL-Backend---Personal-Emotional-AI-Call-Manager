// ============================================================================
// RAFAIL Android App - Core Service Structures
// Language: Kotlin
// ============================================================================

// ============================================================================
// 1. CALL INTERCEPTOR SERVICE (Foreground Service)
// ============================================================================

package com.rafail.services

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.IBinder
import android.telephony.PhoneStateListener
import android.telephony.TelephonyCallback
import android.telephony.TelephonyManager
import androidx.core.app.NotificationCompat

class CallInterceptorService : Service() {
    
    private lateinit var telephonyManager: TelephonyManager
    private lateinit var callStateManager: CallStateManager
    private lateinit var userConsentManager: UserConsentManager
    
    override fun onCreate() {
        super.onCreate()
        
        // Initialize managers
        callStateManager = CallStateManager(this)
        userConsentManager = UserConsentManager(this)
        
        // Start as foreground service
        startForeground(NOTIFICATION_ID, createNotification())
        
        // Register call state listener
        registerCallStateListener()
    }
    
    private fun registerCallStateListener() {
        telephonyManager = getSystemService(TELEPHONY_SERVICE) as TelephonyManager
        
        val phoneStateListener = object : PhoneStateListener() {
            override fun onCallStateChanged(state: Int, phoneNumber: String?) {
                when (state) {
                    TelephonyManager.CALL_STATE_RINGING -> {
                        // Incoming call detected
                        handleIncomingCall(phoneNumber ?: "Unknown")
                    }
                    TelephonyManager.CALL_STATE_OFFHOOK -> {
                        // Call answered
                        callStateManager.transitionTo(CallState.ConversationActive)
                    }
                    TelephonyManager.CALL_STATE_IDLE -> {
                        // Call ended
                        callStateManager.transitionTo(CallState.CallEnded)
                    }
                }
            }
        }
        
        telephonyManager.listen(phoneStateListener, PhoneStateListener.LISTEN_CALL_STATE)
    }
    
    private fun handleIncomingCall(phoneNumber: String) {
        // Update state
        callStateManager.transitionTo(CallState.Ringing(phoneNumber))
        
        // Get caller name from contacts
        val callerName = ContactHelper.getContactName(this, phoneNumber)
        
        // Prompt user for consent
        userConsentManager.promptUserConsent(
            callerName = callerName ?: phoneNumber,
            callerNumber = phoneNumber
        )
    }
    
    private fun createNotification(): Notification {
        val channel = NotificationChannel(
            CHANNEL_ID,
            "RAFAIL Service",
            NotificationManager.IMPORTANCE_LOW
        )
        
        val notificationManager = getSystemService(NotificationManager::class.java)
        notificationManager.createNotificationChannel(channel)
        
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("RAFAIL Active")
            .setContentText("Ready to handle calls")
            .setSmallIcon(R.drawable.ic_rafail_logo)
            .build()
    }
    
    override fun onBind(intent: Intent?): IBinder? = null
    
    companion object {
        private const val NOTIFICATION_ID = 1001
        private const val CHANNEL_ID = "rafail_service_channel"
    }
}


// ============================================================================
// 2. USER CONSENT MANAGER (Human-in-the-Loop)
// ============================================================================

package com.rafail.call

import android.content.Context
import android.content.Intent
import android.speech.tts.TextToSpeech
import com.rafail.ui.ConsentDialogActivity
import java.util.*

class UserConsentManager(private val context: Context) {
    
    private lateinit var tts: TextToSpeech
    
    init {
        initializeTextToSpeech()
    }
    
    private fun initializeTextToSpeech() {
        tts = TextToSpeech(context) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts.language = Locale("hi", "IN") // Hindi
            }
        }
    }
    
    fun promptUserConsent(callerName: String, callerNumber: String) {
        // Speak the prompt
        val prompt = "आपको $callerName से कॉल आ रही है। क्या आप अभी व्यस्त हैं?"
        tts.speak(prompt, TextToSpeech.QUEUE_FLUSH, null, "consent_prompt")
        
        // Show UI dialog
        val intent = Intent(context, ConsentDialogActivity::class.java).apply {
            putExtra("caller_name", callerName)
            putExtra("caller_number", callerNumber)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(intent)
    }
    
    fun handleUserDecision(
        decision: UserDecision,
        callId: String,
        callerNumber: String
    ) {
        when (decision) {
            is UserDecision.Busy -> {
                // User is busy - RAFAIL will handle the call
                CallAnsweringManager.answerCallAsAssistant(
                    context,
                    callId,
                    callerNumber
                )
            }
            is UserDecision.Decline -> {
                // Decline the call
                CallAnsweringManager.declineCall(context, callId)
            }
            is UserDecision.Ignore -> {
                // Do nothing - let it ring
                // Android will handle normally
            }
            is UserDecision.UserWillAnswer -> {
                // User wants to answer personally
                // RAFAIL disengages
                disengageAssistant(callId)
            }
        }
    }
    
    private fun disengageAssistant(callId: String) {
        // Stop any active audio processing
        AudioCaptureService.stop(context)
        
        // Notify backend that user took over
        BackendConnectionService.notifyUserTookOver(callId)
    }
}

// User decision sealed class
sealed class UserDecision {
    object Busy : UserDecision()
    object Decline : UserDecision()
    object Ignore : UserDecision()
    object UserWillAnswer : UserDecision()
}


// ============================================================================
// 3. CALL ANSWERING MANAGER (Telecom API Wrapper)
// ============================================================================

package com.rafail.call

import android.content.Context
import android.telecom.TelecomManager
import android.telephony.TelephonyManager

object CallAnsweringManager {
    
    fun answerCallAsAssistant(context: Context, callId: String, callerNumber: String) {
        try {
            // Answer the call using TelecomManager
            val telecomManager = context.getSystemService(Context.TELECOM_SERVICE) as TelecomManager
            
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.P) {
                telecomManager.acceptRingingCall()
            } else {
                // Fallback for older Android versions
                answerCallLegacy(context)
            }
            
            // Initialize conversation session
            ConversationSessionManager.startSession(context, callId, callerNumber)
            
        } catch (e: SecurityException) {
            Log.e("CallAnswering", "Permission denied: ${e.message}")
        }
    }
    
    private fun answerCallLegacy(context: Context) {
        // Use reflection for older Android versions
        try {
            val telephonyManager = context.getSystemService(Context.TELEPHONY_SERVICE) as TelephonyManager
            val method = telephonyManager.javaClass.getDeclaredMethod("answerRingingCall")
            method.isAccessible = true
            method.invoke(telephonyManager)
        } catch (e: Exception) {
            Log.e("CallAnswering", "Failed to answer call: ${e.message}")
        }
    }
    
    fun declineCall(context: Context, callId: String) {
        try {
            val telecomManager = context.getSystemService(Context.TELECOM_SERVICE) as TelecomManager
            
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.P) {
                telecomManager.endCall()
            }
            
            // Notify backend
            BackendConnectionService.notifyCallDeclined(callId)
            
        } catch (e: SecurityException) {
            Log.e("CallAnswering", "Permission denied: ${e.message}")
        }
    }
}


// ============================================================================
// 4. CONVERSATION SESSION MANAGER
// ============================================================================

package com.rafail.call

import android.content.Context
import com.rafail.audio.AudioProcessor
import com.rafail.network.WebSocketClient
import kotlinx.coroutines.*

class ConversationSessionManager(private val context: Context) {
    
    private var currentSession: ConversationSession? = null
    private val scope = CoroutineScope(Dispatchers.IO)
    
    fun startSession(callId: String, callerNumber: String) {
        // Initialize audio processor
        val audioProcessor = AudioProcessor(context)
        
        // Connect to backend WebSocket
        val websocketClient = WebSocketClient()
        
        scope.launch {
            try {
                // Connect WebSocket
                websocketClient.connect("wss://your-server.com/ws/call/$callId")
                
                // Get greeting from backend
                val greeting = BackendApi.getGreeting(callId, callerNumber)
                
                // Speak greeting
                audioProcessor.speakResponse(greeting.text, greeting.ttsConfig)
                
                // Start conversation loop
                startConversationLoop(audioProcessor, websocketClient, callId)
                
            } catch (e: Exception) {
                Log.e("ConversationSession", "Error: ${e.message}")
                handleError(e)
            }
        }
        
        currentSession = ConversationSession(callId, audioProcessor, websocketClient)
    }
    
    private suspend fun startConversationLoop(
        audioProcessor: AudioProcessor,
        websocket: WebSocketClient,
        callId: String
    ) {
        // Start listening
        audioProcessor.startListening { transcription ->
            // Send to backend via WebSocket
            websocket.sendMessage(LiveMessageEvent(
                type = "speech",
                text = transcription.text,
                confidence = transcription.confidence,
                isFinal = transcription.isFinal
            ))
        }
        
        // Listen for backend responses
        websocket.onMessageReceived { message ->
            when (message.type) {
                "response" -> {
                    // Speak RAFAIL's response
                    audioProcessor.speakResponse(message.text, message.ttsConfig)
                }
                "emotion_update" -> {
                    // Adjust voice personality based on emotion
                    audioProcessor.updateEmotionStrategy(message.emotion)
                }
                "confirm_request" -> {
                    // RAFAIL wants to confirm something
                    audioProcessor.speakResponse(message.text, message.ttsConfig)
                }
            }
        }
    }
    
    fun endSession(callId: String) {
        scope.launch {
            currentSession?.let { session ->
                // Stop audio processing
                session.audioProcessor.stop()
                
                // Close WebSocket
                session.websocketClient.disconnect()
                
                // Get summary from backend
                val summary = BackendApi.getCallSummary(callId)
                
                // Show summary to user
                showSummaryToUser(summary)
                
                currentSession = null
            }
        }
    }
    
    private fun showSummaryToUser(summary: CallSummaryResponse) {
        val intent = Intent(context, SummaryActivity::class.java).apply {
            putExtra("summary", summary)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(intent)
    }
    
    private fun handleError(error: Exception) {
        // Fallback: If backend fails, gracefully exit
        Toast.makeText(
            context,
            "RAFAIL encountered an error. Please answer the call yourself.",
            Toast.LENGTH_LONG
        ).show()
    }
    
    companion object {
        fun startSession(context: Context, callId: String, callerNumber: String) {
            ConversationSessionManager(context).startSession(callId, callerNumber)
        }
    }
}

data class ConversationSession(
    val callId: String,
    val audioProcessor: AudioProcessor,
    val websocketClient: WebSocketClient
)


// ============================================================================
// 5. AUDIO PROCESSOR (Noise Suppression + STT/TTS)
// ============================================================================

package com.rafail.audio

import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.NoiseSuppressor
import android.speech.tts.TextToSpeech
import com.google.cloud.speech.v1.*
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow

class AudioProcessor(private val context: Context) {
    
    private var audioRecord: AudioRecord? = null
    private var noiseSuppressor: NoiseSuppressor? = null
    private var echoCanceler: AcousticEchoCanceler? = null
    private var tts: TextToSpeech? = null
    
    private val sampleRate = 16000
    private val channelConfig = AudioFormat.CHANNEL_IN_MONO
    private val audioFormat = AudioFormat.ENCODING_PCM_16BIT
    
    init {
        initializeAudioCapture()
        initializeTextToSpeech()
    }
    
    private fun initializeAudioCapture() {
        val bufferSize = AudioRecord.getMinBufferSize(sampleRate, channelConfig, audioFormat)
        
        audioRecord = AudioRecord(
            MediaRecorder.AudioSource.VOICE_COMMUNICATION,
            sampleRate,
            channelConfig,
            audioFormat,
            bufferSize
        )
        
        // Enable noise suppression
        if (NoiseSuppressor.isAvailable()) {
            noiseSuppressor = NoiseSuppressor.create(audioRecord!!.audioSessionId)
            noiseSuppressor?.enabled = true
        }
        
        // Enable echo cancellation
        if (AcousticEchoCanceler.isAvailable()) {
            echoCanceler = AcousticEchoCanceler.create(audioRecord!!.audioSessionId)
            echoCanceler?.enabled = true
        }
    }
    
    private fun initializeTextToSpeech() {
        tts = TextToSpeech(context) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts?.language = java.util.Locale("hi", "IN")
            }
        }
    }
    
    fun startListening(onTranscription: (Transcription) -> Unit) {
        audioRecord?.startRecording()
        
        // Continuously capture audio and transcribe
        val audioFlow: Flow<ByteArray> = flow {
            val buffer = ByteArray(1024)
            while (audioRecord?.recordingState == AudioRecord.RECORDSTATE_RECORDING) {
                val read = audioRecord?.read(buffer, 0, buffer.size) ?: 0
                if (read > 0) {
                    emit(buffer.copyOf(read))
                }
            }
        }
        
        // Send to Speech-to-Text
        speechToText(audioFlow, onTranscription)
    }
    
    private fun speechToText(audioFlow: Flow<ByteArray>, callback: (Transcription) -> Unit) {
        // Use Google Cloud Speech-to-Text
        // Or Android SpeechRecognizer
        
        // Placeholder implementation
        val recognizer = SpeechRecognizer.createSpeechRecognizer(context)
        recognizer.setRecognitionListener(object : RecognitionListener {
            override fun onResults(results: Bundle?) {
                val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                matches?.firstOrNull()?.let { text ->
                    callback(Transcription(text, 0.9f, true))
                }
            }
            // ... other callbacks
        })
    }
    
    fun speakResponse(text: String, config: TTSConfig) {
        tts?.setPitch(config.pitch)
        tts?.setSpeechRate(config.speed)
        tts?.speak(text, TextToSpeech.QUEUE_ADD, null, "rafail_response")
    }
    
    fun stop() {
        audioRecord?.stop()
        audioRecord?.release()
        noiseSuppressor?.release()
        echoCanceler?.release()
        tts?.shutdown()
    }
    
    fun updateEmotionStrategy(emotion: String) {
        // Adjust voice parameters based on emotion
        when (emotion) {
            "angry" -> {
                tts?.setPitch(0.9f)
                tts?.setSpeechRate(0.85f)
            }
            "sad" -> {
                tts?.setPitch(0.85f)
                tts?.setSpeechRate(0.80f)
            }
            "urgent" -> {
                tts?.setSpeechRate(1.05f)
            }
            else -> {
                tts?.setPitch(1.0f)
                tts?.setSpeechRate(0.92f)
            }
        }
    }
}

data class Transcription(
    val text: String,
    val confidence: Float,
    val isFinal: Boolean
)

data class TTSConfig(
    val pitch: Float = 1.0f,
    val speed: Float = 0.92f,
    val pauseMs: Int = 400
)


// ============================================================================
// 6. API CLIENT (REST + WebSocket)
// ============================================================================

package com.rafail.network

import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.*

interface RAFAILApiClient {
    
    @POST("/api/call/start")
    suspend fun startCall(@Body request: CallStartRequest): CallStartResponse
    
    @POST("/api/call/message")
    suspend fun sendMessage(@Body request: MessageRequest): MessageResponse
    
    @POST("/api/call/end")
    suspend fun endCall(@Body request: CallEndRequest): CallSummaryResponse
    
    companion object {
        fun create(baseUrl: String): RAFAILApiClient {
            return Retrofit.Builder()
                .baseUrl(baseUrl)
                .addConverterFactory(GsonConverterFactory.create())
                .build()
                .create(RAFAILApiClient::class.java)
        }
    }
}

// Request/Response Models
data class CallStartRequest(
    val callId: String,
    val callerNumber: String,
    val callerName: String?,
    val timestamp: String,
    val userStatus: String = "busy"
)

data class CallStartResponse(
    val status: String,
    val callId: String,
    val greeting: String,
    val language: String,
    val websocketUrl: String
)

data class MessageRequest(
    val callId: String,
    val text: String,
    val confidence: Float,
    val timestamp: String
)

data class MessageResponse(
    val status: String,
    val response: String,
    val emotionDetected: String,
    val requiresConfirmation: Boolean
)

data class CallEndRequest(
    val callId: String,
    val durationSeconds: Int,
    val endedBy: String
)

data class CallSummaryResponse(
    val status: String,
    val summary: CallSummary
)

data class CallSummary(
    val callerName: String?,
    val emotionalTone: String,
    val purpose: String?,
    val message: String,
    val urgency: String,
    val priority: String,
    val callbackPreference: String?,
    val confidenceLevel: String
)
