"""
Event-Driven Tool-Call Schema for RAFAIL
Production-grade event system for telephony integration
"""
from typing import Optional, Dict, List, Literal, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


# ============================================================================
# ENUMS - Type Safety for Event Parameters
# ============================================================================

class CallDirection(str, Enum):
    """Call direction types"""
    INCOMING = "incoming"
    OUTGOING = "outgoing"


class UserStatus(str, Enum):
    """User availability status"""
    BUSY = "busy"
    AVAILABLE = "available"
    DO_NOT_DISTURB = "do_not_disturb"


class LanguageCode(str, Enum):
    """Supported languages"""
    HINDI = "hi"
    ENGLISH = "en"
    HINGLISH = "hinglish"


class EmotionState(str, Enum):
    """Caller emotional states"""
    CALM = "calm"
    ANGRY = "angry"
    SAD = "sad"
    STRESSED = "stressed"
    URGENT = "urgent"
    NEUTRAL = "neutral"
    CONFUSED = "confused"
    HAPPY = "happy"


class PriorityLevel(str, Enum):
    """Call priority levels"""
    LOW = "low"
    NORMAL = "normal"
    IMPORTANT = "important"
    CRITICAL = "critical"


class UrgencyLevel(str, Enum):
    """Message urgency levels"""
    NORMAL = "normal"
    IMPORTANT = "important"
    VERY_URGENT = "very_urgent"


class CallbackPreference(str, Enum):
    """Caller's preferred callback method"""
    CALL = "call"
    MESSAGE = "message"
    WHATSAPP = "whatsapp"
    NONE = "none"


class HandoffReason(str, Enum):
    """Reasons for escalation/handoff"""
    EMERGENCY = "emergency"
    LEGAL = "legal"
    REPEATED_AGGRESSION = "repeated_aggression"
    USER_REQUEST = "user_request"


# ============================================================================
# GLOBAL CALL CONTEXT OBJECT
# ============================================================================

class CallContext(BaseModel):
    """
    Global call context object - exists for entire call lifecycle
    This is the nervous system between telephony, AI brain, and backend
    """
    call_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    caller_number: str  # Can be masked for privacy
    call_direction: CallDirection = CallDirection.INCOMING
    user_status: UserStatus = UserStatus.BUSY
    language_detected: LanguageCode = LanguageCode.HINDI
    emotion_state: EmotionState = EmotionState.NEUTRAL
    priority_level: PriorityLevel = PriorityLevel.NORMAL
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Runtime tracking
    duration_seconds: int = 0
    message_collected: bool = False
    handoff_triggered: bool = False


# ============================================================================
# EVENT SCHEMAS - Tool-Call Definitions
# ============================================================================

class CallStartedEvent(BaseModel):
    """
    Triggered when an incoming call is answered by RAFAIL
    
    RAFAIL Actions:
    - Initialize greeting
    - Start emotion detection
    - Lock privacy mode
    """
    name: Literal["call_started"] = "call_started"
    description: str = "Triggered when an incoming call is answered by RAFAIL"
    parameters: Dict[str, Any] = Field(default_factory=dict)
    
    call_id: str
    caller_number: str
    user_status: UserStatus = UserStatus.BUSY
    timestamp: datetime = Field(default_factory=datetime.now)
    
    def to_context(self) -> CallContext:
        """Convert to CallContext object"""
        return CallContext(
            call_id=self.call_id,
            caller_number=self.caller_number,
            user_status=self.user_status,
            timestamp=self.timestamp
        )


class SpeechToTextStreamEvent(BaseModel):
    """
    Live transcription input - continuous audio chunks
    
    RAFAIL Actions:
    - Continuously analyze emotion, intent, urgency
    - Adapt tone dynamically
    """
    name: Literal["speech_to_text_stream"] = "speech_to_text_stream"
    description: str = "Live audio transcription chunks"
    
    call_id: str
    text_chunk: str
    confidence: float = Field(ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=datetime.now)
    language_hint: Optional[LanguageCode] = None


class EmotionUpdateEvent(BaseModel):
    """
    Triggered when emotion changes mid-call
    
    RAFAIL Actions:
    - Change pitch, speed, empathy level
    - Switch scripts if needed
    """
    name: Literal["emotion_update"] = "emotion_update"
    description: str = "Updates caller emotional state"
    
    call_id: str
    emotion_state: EmotionState
    previous_emotion: Optional[EmotionState] = None
    confidence: float = Field(ge=0.0, le=1.0)
    indicators: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)


class CollectCallerInfoEvent(BaseModel):
    """
    When RAFAIL captures structured caller information
    """
    name: Literal["collect_caller_info"] = "collect_caller_info"
    description: str = "Captured caller details"
    
    call_id: str
    caller_name: Optional[str] = None
    message: str
    urgency: UrgencyLevel = UrgencyLevel.NORMAL
    callback_preference: CallbackPreference = CallbackPreference.NONE
    callback_time: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class CallSummaryGeneratedEvent(BaseModel):
    """
    Final payload sent to user after call ends
    This is the complete structured summary
    """
    name: Literal["call_summary_generated"] = "call_summary_generated"
    description: str = "Final structured summary after call ends"
    
    call_id: str
    summary: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Summary(BaseModel):
        """Nested summary structure"""
        caller_name: Optional[str]
        emotional_tone: str
        purpose: Optional[str]
        message: str
        urgency: str
        callback_time: Optional[str]
        language: str
        priority_level: str
        confidence_level: str
        duration_seconds: int


class CallEndedEvent(BaseModel):
    """
    Triggered when call disconnects
    """
    name: Literal["call_ended"] = "call_ended"
    description: str = "Triggered when call disconnects"
    
    call_id: str
    duration_seconds: int
    reason: Optional[str] = None  # normal_disconnect, timeout, error, etc.
    timestamp: datetime = Field(default_factory=datetime.now)


class HandoffRequiredEvent(BaseModel):
    """
    FAIL-SAFE: Escalation required
    
    Used ONLY if:
    - Legal threat
    - Emergency
    - Caller refuses AI mediation
    """
    name: Literal["handoff_required"] = "handoff_required"
    description: str = "Escalation required - transfer to human"
    
    call_id: str
    reason: HandoffReason
    urgency: PriorityLevel = PriorityLevel.CRITICAL
    context: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


# ============================================================================
# EVENT DISPATCHER
# ============================================================================

class EventDispatcher:
    """
    Central event dispatcher for RAFAIL
    Handles all tool-call events and routing
    """
    
    def __init__(self):
        self.event_handlers: Dict[str, List[callable]] = {}
        self.active_calls: Dict[str, CallContext] = {}
    
    def register_handler(self, event_name: str, handler: callable):
        """Register event handler"""
        if event_name not in self.event_handlers:
            self.event_handlers[event_name] = []
        self.event_handlers[event_name].append(handler)
    
    def dispatch(self, event: BaseModel) -> Dict[str, Any]:
        """
        Dispatch event to registered handlers
        
        Returns:
            Response dictionary with status and data
        """
        event_name = event.name
        
        if event_name not in self.event_handlers:
            return {
                "status": "no_handler",
                "event": event_name,
                "message": f"No handler registered for {event_name}"
            }
        
        responses = []
        for handler in self.event_handlers[event_name]:
            try:
                response = handler(event)
                responses.append(response)
            except Exception as e:
                responses.append({
                    "status": "error",
                    "error": str(e)
                })
        
        return {
            "status": "dispatched",
            "event": event_name,
            "responses": responses
        }
    
    def update_call_context(self, call_id: str, updates: Dict[str, Any]):
        """Update call context with new information"""
        if call_id in self.active_calls:
            context = self.active_calls[call_id]
            for key, value in updates.items():
                if hasattr(context, key):
                    setattr(context, key, value)
    
    def get_call_context(self, call_id: str) -> Optional[CallContext]:
        """Get current call context"""
        return self.active_calls.get(call_id)
    
    def start_call(self, event: CallStartedEvent) -> CallContext:
        """Initialize new call context"""
        context = event.to_context()
        self.active_calls[event.call_id] = context
        return context
    
    def end_call(self, call_id: str):
        """Remove call context after call ends"""
        if call_id in self.active_calls:
            del self.active_calls[call_id]


# ============================================================================
# GLOBAL DISPATCHER INSTANCE
# ============================================================================

# Singleton instance
event_dispatcher = EventDispatcher()
