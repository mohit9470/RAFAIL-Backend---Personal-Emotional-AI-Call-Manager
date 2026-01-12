"""
Data models for RAFAIL Call Manager
"""
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class CallInfo(BaseModel):
    """Model for storing call information"""
    call_id: str
    caller_name: Optional[str] = None
    caller_number: Optional[str] = None
    call_start_time: datetime = Field(default_factory=datetime.now)
    call_end_time: Optional[datetime] = None
    duration_seconds: Optional[int] = None


class Message(BaseModel):
    """Model for storing caller message"""
    content: str
    urgency_level: str = "Normal"
    callback_preference: Optional[str] = None
    preferred_time: Optional[str] = None
    contact_method: Optional[str] = None


class EmotionAnalysis(BaseModel):
    """Model for emotion detection results"""
    primary_emotion: str
    confidence: float
    indicators: List[str] = Field(default_factory=list)
    response_strategy: str


class CallSummary(BaseModel):
    """Model for complete call summary"""
    call_id: str
    timestamp: str
    caller_name: Optional[str]
    emotional_tone: str
    call_purpose: Optional[str]
    message: str
    urgency_level: str
    priority_classification: str
    callback_preference: Optional[str]
    language_used: str
    confidence_level: str
    duration: Optional[str]
    
    def to_formatted_string(self) -> str:
        """Convert summary to formatted string for display"""
        summary = f"""
📞 Call Summary
{'=' * 50}
• Call ID: {self.call_id}
• Timestamp: {self.timestamp}
• Caller Name: {self.caller_name or 'Not provided'}
• Emotional Tone: {self.emotional_tone}
• Call Purpose: {self.call_purpose or 'Not specified'}
• Message: {self.message}
• Urgency Level: {self.urgency_level}
• Priority: {self.priority_classification}
• Callback Preference: {self.callback_preference or 'Not specified'}
• Language Used: {self.language_used}
• Confidence Level: {self.confidence_level}
• Call Duration: {self.duration or 'N/A'}
{'=' * 50}
"""
        return summary


class ConversationContext(BaseModel):
    """Model for maintaining conversation context"""
    call_info: CallInfo
    conversation_history: List[dict] = Field(default_factory=list)
    detected_emotions: List[EmotionAnalysis] = Field(default_factory=list)
    collected_info: dict = Field(default_factory=dict)
    current_language: str = "hindi"
    
    def add_message(self, role: str, content: str):
        """Add message to conversation history"""
        self.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def add_emotion(self, emotion: EmotionAnalysis):
        """Add detected emotion to history"""
        self.detected_emotions.append(emotion)
    
    def update_info(self, key: str, value: any):
        """Update collected information"""
        self.collected_info[key] = value
