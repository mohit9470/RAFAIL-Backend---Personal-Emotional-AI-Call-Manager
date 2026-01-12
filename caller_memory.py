"""
Long-Term Caller Memory System for RAFAIL
Respectful, consent-aware relationship intelligence
Now using SQLite for efficient storage
"""
import hashlib
import json
import os
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
from enum import Enum
from memory_database import memory_db


# ============================================================================
# ENUMS - Memory Types
# ============================================================================

class RelationshipType(str, Enum):
    """Caller relationship classification"""
    WORK = "work"
    FAMILY = "family"
    FRIEND = "friend"
    SERVICE = "service"
    UNKNOWN = "unknown"


class FormalityLevel(str, Enum):
    """Communication formality preference"""
    FORMAL = "formal"
    SEMI_FORMAL = "semi-formal"
    CASUAL = "casual"


class StressFrequency(str, Enum):
    """How often caller is stressed"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ConflictRisk(str, Enum):
    """Risk of confrontational behavior"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ============================================================================
# A. CALLER IDENTITY MEMORY
# ============================================================================

class CallerIdentityMemory(BaseModel):
    """
    Basic caller identity - stored only for repeat callers
    
    Privacy: Phone number is hashed, never stored raw
    """
    caller_id: str  # Hashed phone number
    name: Optional[str] = None
    first_seen: datetime
    last_seen: datetime
    call_count: int = 1
    user_consent: bool = False  # Explicit user permission to remember
    
    def update_last_seen(self):
        """Update last seen timestamp and increment call count"""
        self.last_seen = datetime.now()
        self.call_count += 1


# ============================================================================
# B. RELATIONSHIP CONTEXT MEMORY
# ============================================================================

class RelationshipContextMemory(BaseModel):
    """
    Social context about caller - helps RAFAIL adjust tone
    
    Inferred from patterns, not stored from single calls
    """
    caller_id: str
    relationship_type: RelationshipType = RelationshipType.UNKNOWN
    usual_purpose: Optional[str] = None  # "project updates", "family check-in"
    preferred_language: str = "hi"  # "hi", "en", "hinglish"
    formality_level: FormalityLevel = FormalityLevel.FORMAL
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    
    last_updated: datetime = Field(default_factory=datetime.now)
    
    def should_use(self) -> bool:
        """Check if confidence is high enough to use"""
        return self.confidence_score >= 0.7


# ============================================================================
# C. EMOTIONAL PATTERN MEMORY
# ============================================================================

class EmotionalPatternMemory(BaseModel):
    """
    Tracks emotional patterns over time - NOT individual moments
    
    Used to pre-adjust RAFAIL's approach
    """
    caller_id: str
    common_emotion: str = "neutral"  # Most frequent emotion
    stress_frequency: StressFrequency = StressFrequency.LOW
    conflict_risk: ConflictRisk = ConflictRisk.LOW
    
    # Pattern indicators
    usually_urgent: bool = False
    usually_brief: bool = False
    usually_detailed: bool = False
    
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    sample_size: int = 1  # Number of calls contributing to pattern
    
    last_updated: datetime = Field(default_factory=datetime.now)
    
    def should_use(self) -> bool:
        """Check if pattern is reliable enough"""
        return self.confidence_score >= 0.7 and self.sample_size >= 3


# ============================================================================
# D. PREFERENCE MEMORY
# ============================================================================

class PreferenceMemory(BaseModel):
    """
    Caller preferences - inferred from repeated behavior
    
    HIGH VALUE: Direct personalization data
    """
    caller_id: str
    
    # Call preferences
    prefers_quick_calls: Optional[bool] = None
    prefers_detailed_explanation: Optional[bool] = None
    
    # Callback preferences
    prefers_callback_morning: Optional[bool] = None
    prefers_callback_evening: Optional[bool] = None
    prefers_callback_weekend: Optional[bool] = None
    
    # Communication style
    dislikes_repetition: Optional[bool] = None
    appreciates_confirmation: Optional[bool] = None
    prefers_whatsapp_over_call: Optional[bool] = None
    
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    last_updated: datetime = Field(default_factory=datetime.now)
    
    def should_use(self) -> bool:
        """Check if preferences are reliable"""
        return self.confidence_score >= 0.5


# ============================================================================
# UNIFIED CALLER MEMORY
# ============================================================================

class CallerMemory(BaseModel):
    """
    Complete memory profile for a caller
    Combines all 4 memory types
    """
    identity: CallerIdentityMemory
    relationship: Optional[RelationshipContextMemory] = None
    emotional_pattern: Optional[EmotionalPatternMemory] = None
    preferences: Optional[PreferenceMemory] = None
    
    created_at: datetime = Field(default_factory=datetime.now)
    last_accessed: datetime = Field(default_factory=datetime.now)
    
    def is_expired(self, inactive_days: int = 90) -> bool:
        """Check if memory should be expired due to inactivity"""
        expiry_date = self.last_accessed + timedelta(days=inactive_days)
        return datetime.now() > expiry_date
    
    def mark_accessed(self):
        """Update last accessed timestamp"""
        self.last_accessed = datetime.now()
        self.identity.update_last_seen()


# ============================================================================
# MEMORY MANAGER
# ============================================================================

class MemoryManager:
    """
    Central memory management system for RAFAIL
    Now uses SQLite database for persistent storage
    
    Philosophy: Respectful, consent-aware, assistant-grade intelligence
    """
    
    def __init__(self):
        self.db = memory_db  # Use global database instance
        self.memory_cache: Dict[str, CallerMemory] = {}
    
    def hash_phone_number(self, phone_number: str) -> str:
        """
        Hash phone number for privacy
        
        Args:
            phone_number: Raw phone number
        
        Returns:
            Hashed caller ID
        """
        # Use SHA-256 for one-way hashing
        return hashlib.sha256(phone_number.encode()).hexdigest()
    
    def get_memory(self, phone_number: str) -> Optional[CallerMemory]:
        """
        Retrieve caller memory from database
        
        Args:
            phone_number: Caller's phone number
        
        Returns:
            CallerMemory if exists, None otherwise
        """
        caller_id = self.hash_phone_number(phone_number)
        
        # Check cache first
        if caller_id in self.memory_cache:
            memory = self.memory_cache[caller_id]
            memory.mark_accessed()
            return memory
        
        # Load from database
        db_data = self.db.get_complete_memory(caller_id)
        if not db_data or not db_data['identity']:
            return None
        
        # Reconstruct CallerMemory from database
        identity = CallerIdentityMemory(
            caller_id=db_data['identity']['caller_id'],
            name=db_data['identity']['name'],
            first_seen=datetime.fromisoformat(db_data['identity']['first_seen']),
            last_seen=datetime.fromisoformat(db_data['identity']['last_seen']),
            call_count=db_data['identity']['call_count'],
            user_consent=bool(db_data['identity']['user_consent'])
        )
        
        memory = CallerMemory(identity=identity)
        
        # Add relationship if exists
        if db_data['relationship']:
            rel = db_data['relationship']
            memory.relationship = RelationshipContextMemory(
                caller_id=caller_id,
                relationship_type=RelationshipType(rel['relationship_type']),
                usual_purpose=rel['usual_purpose'],
                preferred_language=rel['preferred_language'],
                formality_level=FormalityLevel(rel['formality_level']),
                confidence_score=rel['confidence_score'],
                last_updated=datetime.fromisoformat(rel['last_updated'])
            )
        
        # Add emotional pattern if exists
        if db_data['emotional_pattern']:
            emo = db_data['emotional_pattern']
            memory.emotional_pattern = EmotionalPatternMemory(
                caller_id=caller_id,
                common_emotion=emo['common_emotion'],
                stress_frequency=StressFrequency(emo['stress_frequency']),
                conflict_risk=ConflictRisk(emo['conflict_risk']),
                usually_urgent=bool(emo['usually_urgent']),
                usually_brief=bool(emo['usually_brief']),
                usually_detailed=bool(emo.get('usually_detailed', 0)),
                confidence_score=emo['confidence_score'],
                sample_size=emo['sample_size'],
                last_updated=datetime.fromisoformat(emo['last_updated'])
            )
        
        # Add preferences if exists
        if db_data['preferences']:
            pref = db_data['preferences']
            memory.preferences = PreferenceMemory(
                caller_id=caller_id,
                prefers_quick_calls=self._bool_or_none(pref.get('prefers_quick_calls')),
                prefers_detailed_explanation=self._bool_or_none(pref.get('prefers_detailed_explanation')),
                prefers_callback_morning=self._bool_or_none(pref.get('prefers_callback_morning')),
                prefers_callback_evening=self._bool_or_none(pref.get('prefers_callback_evening')),
                prefers_callback_weekend=self._bool_or_none(pref.get('prefers_callback_weekend')),
                dislikes_repetition=self._bool_or_none(pref.get('dislikes_repetition')),
                appreciates_confirmation=self._bool_or_none(pref.get('appreciates_confirmation')),
                prefers_whatsapp_over_call=self._bool_or_none(pref.get('prefers_whatsapp_over_call')),
                confidence_score=pref['confidence_score'],
                last_updated=datetime.fromisoformat(pref['last_updated'])
            )
        
        # Update cache
        self.memory_cache[caller_id] = memory
        
        # Update last accessed in database
        self.db.update_caller_last_seen(caller_id)
        
        return memory
    
    def _bool_or_none(self, value: Any) -> Optional[bool]:
        """Convert database value to Optional[bool]"""
        if value is None:
            return None
        return bool(value)
    
    def create_memory(
        self,
        phone_number: str,
        name: Optional[str] = None,
        user_consent: bool = False
    ) -> CallerMemory:
        """
        Create new caller memory in database
        
        Args:
            phone_number: Caller's phone number
            name: Caller's name (optional)
            user_consent: Whether user gave explicit consent
        
        Returns:
            New CallerMemory instance
        """
        caller_id = self.hash_phone_number(phone_number)
        phone_hash = self.hash_phone_number(phone_number)
        
        # Create in database
        success = self.db.create_caller(
            caller_id=caller_id,
            phone_hash=phone_hash,
            name=name,
            user_consent=user_consent
        )
        
        if not success:
            # Caller already exists, get existing memory
            return self.get_memory(phone_number)
        
        # Create memory object
        identity = CallerIdentityMemory(
            caller_id=caller_id,
            name=name,
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            user_consent=user_consent
        )
        
        memory = CallerMemory(identity=identity)
        self.memory_cache[caller_id] = memory
        
        return memory
    
    def update_relationship(
        self,
        phone_number: str,
        relationship_type: RelationshipType,
        usual_purpose: Optional[str] = None,
        confidence: float = 0.5
    ):
        """Update relationship context memory in database"""
        memory = self.get_memory(phone_number)
        if not memory:
            memory = self.create_memory(phone_number)
        
        caller_id = self.hash_phone_number(phone_number)
        
        # Update database
        self.db.upsert_relationship(
            caller_id=caller_id,
            relationship_type=relationship_type.value,
            usual_purpose=usual_purpose,
            confidence_score=confidence
        )
        
        # Update cache
        if not memory.relationship:
            memory.relationship = RelationshipContextMemory(caller_id=caller_id)
        
        memory.relationship.relationship_type = relationship_type
        if usual_purpose:
            memory.relationship.usual_purpose = usual_purpose
        memory.relationship.confidence_score = confidence
        memory.relationship.last_updated = datetime.now()
    
    def update_emotional_pattern(
        self,
        phone_number: str,
        common_emotion: str,
        stress_frequency: StressFrequency = StressFrequency.LOW,
        usually_urgent: bool = False
    ):
        """Update emotional pattern memory in database"""
        memory = self.get_memory(phone_number)
        if not memory:
            memory = self.create_memory(phone_number)
        
        caller_id = self.hash_phone_number(phone_number)
        
        # Get current sample size
        current_sample = 1
        if memory.emotional_pattern:
            current_sample = memory.emotional_pattern.sample_size + 1
        
        # Calculate confidence based on samples
        confidence = min(1.0, current_sample * 0.2)
        
        # Update database
        self.db.upsert_emotional_pattern(
            caller_id=caller_id,
            common_emotion=common_emotion,
            stress_frequency=stress_frequency.value,
            usually_urgent=usually_urgent,
            confidence_score=confidence,
            sample_size=current_sample
        )
        
        # Update cache
        if not memory.emotional_pattern:
            memory.emotional_pattern = EmotionalPatternMemory(caller_id=caller_id)
        
        memory.emotional_pattern.common_emotion = common_emotion
        memory.emotional_pattern.stress_frequency = stress_frequency
        memory.emotional_pattern.usually_urgent = usually_urgent
        memory.emotional_pattern.sample_size = current_sample
        memory.emotional_pattern.confidence_score = confidence
    
    def update_preferences(
        self,
        phone_number: str,
        preferences: Dict[str, bool]
    ):
        """Update caller preferences in database"""
        memory = self.get_memory(phone_number)
        if not memory:
            memory = self.create_memory(phone_number)
        
        caller_id = self.hash_phone_number(phone_number)
        
        # Get current confidence
        current_confidence = 0.5
        if memory.preferences:
            current_confidence = min(1.0, memory.preferences.confidence_score + 0.15)
        
        # Update database
        self.db.upsert_preferences(
            caller_id=caller_id,
            preferences=preferences,
            confidence_score=current_confidence
        )
        
        # Update cache
        if not memory.preferences:
            memory.preferences = PreferenceMemory(caller_id=caller_id)
        
        for key, value in preferences.items():
            if hasattr(memory.preferences, key):
                setattr(memory.preferences, key, value)
        
        memory.preferences.confidence_score = current_confidence
    
    def add_call_to_history(
        self,
        phone_number: str,
        call_id: str,
        duration_seconds: Optional[int],
        emotion_detected: str,
        urgency: str,
        priority: str,
        purpose: Optional[str],
        message: str,
        confidence_level: str
    ):
        """Add call to history database"""
        caller_id = self.hash_phone_number(phone_number)
        
        self.db.add_call_record(
            call_id=call_id,
            caller_id=caller_id,
            duration_seconds=duration_seconds,
            emotion_detected=emotion_detected,
            urgency=urgency,
            priority=priority,
            purpose=purpose,
            message=message,
            confidence_level=confidence_level
        )
    
    def cleanup_expired_memories(self, inactive_days: int = 90):
        """
        Remove expired memories from database
        
        Auto-decay after specified days of inactivity
        """
        expired_count = self.db.cleanup_expired_memories(inactive_days)
        
        # Clear cache for expired callers
        if expired_count > 0:
            self.memory_cache.clear()
        
        print(f"[Memory] Cleaned up {expired_count} expired memories")
    
    def wipe_caller_memory(self, phone_number: str) -> bool:
        """
        Delete all memory for a specific caller from database
        
        User can request this anytime
        """
        caller_id = self.hash_phone_number(phone_number)
        
        # Remove from database
        success = self.db.wipe_caller_data(caller_id)
        
        # Remove from cache
        if caller_id in self.memory_cache:
            del self.memory_cache[caller_id]
        
        return success
    
    def get_memory_summary(self, phone_number: str) -> Dict[str, Any]:
        """
        Get summary of caller memory for user review
        
        Returns sanitized summary without raw data
        """
        memory = self.get_memory(phone_number)
        if not memory:
            return {"status": "no_memory"}
        
        summary = {
            "call_count": memory.identity.call_count,
            "first_seen": memory.identity.first_seen.isoformat(),
            "last_seen": memory.identity.last_seen.isoformat(),
            "name": memory.identity.name
        }
        
        if memory.relationship and memory.relationship.should_use():
            summary["relationship"] = memory.relationship.relationship_type.value
            summary["usual_purpose"] = memory.relationship.usual_purpose
        
        if memory.emotional_pattern and memory.emotional_pattern.should_use():
            summary["typical_emotion"] = memory.emotional_pattern.common_emotion
            summary["usually_urgent"] = memory.emotional_pattern.usually_urgent
        
        if memory.preferences and memory.preferences.should_use():
            summary["preferences"] = {
                k: v for k, v in memory.preferences.dict().items()
                if v is not None and k not in ["caller_id", "confidence_score", "last_updated"]
            }
        
        return summary
    
    def get_database_statistics(self) -> Dict[str, Any]:
        """Get memory database statistics"""
        return self.db.get_statistics()


# ============================================================================
# GLOBAL MEMORY MANAGER INSTANCE
# ============================================================================

memory_manager = MemoryManager()
