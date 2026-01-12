"""
Memory-Aware Greeting System for RAFAIL
Personalized greetings based on caller history
"""
from typing import Optional, Dict, Any
from caller_memory import (
    memory_manager, CallerMemory, RelationshipType,
    FormalityLevel, StressFrequency
)
from config import Config, Language


class MemoryAwareGreeting:
    """
    Generates personalized greetings based on caller memory
    
    Zero creep. Full class.
    """
    
    def __init__(self):
        self.config = Config
    
    def get_greeting(
        self,
        phone_number: str,
        detected_language: str = "hi"
    ) -> Dict[str, Any]:
        """
        Generate memory-aware greeting
        
        Args:
            phone_number: Caller's phone number
            detected_language: Detected or default language
        
        Returns:
            Dictionary with greeting text and personalization metadata
        """
        # Retrieve caller memory
        memory = memory_manager.get_memory(phone_number)
        
        if not memory or memory.identity.call_count == 1:
            # First time caller - standard greeting
            return self._standard_greeting(detected_language)
        
        # Repeat caller - personalize based on memory
        return self._personalized_greeting(memory, detected_language)
    
    def _standard_greeting(self, language: str) -> Dict[str, Any]:
        """Standard greeting for first-time or unknown callers"""
        greetings = {
            "hi": f"नमस्ते, मैं RAFail बोल रही हूँ। अभी {self.config.USER_TITLE} थोड़े व्यस्त हैं, लेकिन मैं उनकी तरफ़ से आपकी पूरी मदद कर सकती हूँ। कृपया बताइए, मैं आपकी कैसे सहायता करूँ?",
            "en": f"Hello, this is RAFail speaking. {self.config.USER_TITLE} is a bit busy right now, but I can fully assist you on their behalf. Please tell me, how can I help you?",
            "hinglish": f"Hello, मैं RAFail बोल रही हूँ। अभी {self.config.USER_TITLE} busy हैं, but मैं आपकी पूरी help कर सकती हूँ। Please बताइए, कैसे assist करूँ?"
        }
        
        return {
            "greeting": greetings.get(language, greetings["hi"]),
            "personalized": False,
            "caller_recognized": False
        }
    
    def _personalized_greeting(
        self,
        memory: CallerMemory,
        language: str
    ) -> Dict[str, Any]:
        """
        Generate personalized greeting based on memory
        
        NEVER explicitly mentions memory - stays classy
        """
        greeting = ""
        personalization_used = []
        
        # Base greeting with name if available
        caller_name = memory.identity.name
        
        # Check emotional pattern - adjust for urgent callers
        if (memory.emotional_pattern and 
            memory.emotional_pattern.should_use() and
            memory.emotional_pattern.usually_urgent):
            
            greeting = self._urgent_caller_greeting(caller_name, language)
            personalization_used.append("urgent_pattern")
        
        # Check relationship - family gets warmer greeting
        elif (memory.relationship and
              memory.relationship.should_use() and
              memory.relationship.relationship_type == RelationshipType.FAMILY):
            
            greeting = self._family_greeting(caller_name, language)
            personalization_used.append("family_relationship")
        
        # Check preferences - quick callers get brief greeting
        elif (memory.preferences and
              memory.preferences.should_use() and
              memory.preferences.prefers_quick_calls):
            
            greeting = self._brief_greeting(caller_name, language)
            personalization_used.append("quick_preference")
        
        # Default personalized (recognizes but standard)
        else:
            greeting = self._recognized_greeting(caller_name, language)
            personalization_used.append("name_only")
        
        return {
            "greeting": greeting,
            "personalized": True,
            "caller_recognized": True,
            "caller_name": caller_name,
            "personalization_used": personalization_used
        }
    
    def _urgent_caller_greeting(
        self,
        name: Optional[str],
        language: str
    ) -> str:
        """Greeting for callers who usually have urgent matters"""
        if language == "hi":
            if name:
                return f"नमस्ते {name} जी, मैं RAFail बोल रही हूँ। आप बताइए, मैं जल्दी से नोट कर लेती हूँ।"
            else:
                return f"नमस्ते, मैं RAFail बोल रही हूँ। अभी {self.config.USER_TITLE} व्यस्त हैं। आप बताइए, मैं जल्दी से नोट कर लूँगी।"
        
        elif language == "en":
            if name:
                return f"Hello {name}, this is RAFail. Please go ahead, I'll note everything down quickly."
            else:
                return f"Hello, this is RAFail. {self.config.USER_TITLE} is busy. Please go ahead, I'll note it down."
        
        else:  # hinglish
            if name:
                return f"Hello {name} ji, मैं RAFail बोल रही हूँ। आप बताइए, मैं quickly note कर लूँगी।"
            else:
                return f"Hello, मैं RAFail हूँ। {self.config.USER_TITLE} busy हैं। आप बताइए, मैं note कर लूँगी।"
    
    def _family_greeting(
        self,
        name: Optional[str],
        language: str
    ) -> str:
        """Warmer greeting for family members"""
        if language == "hi":
            if name:
                return f"नमस्ते {name} जी, मैं RAFail बोल रही हूँ। आशा है आप ठीक होंगे। अभी {self.config.USER_TITLE} थोड़े व्यस्त हैं, मैं आपकी मदद कर सकती हूँ।"
            else:
                return f"नमस्ते, मैं RAFail बोल रही हूँ। आशा है आप ठीक होंगे। अभी {self.config.USER_TITLE} व्यस्त हैं, कृपया बताइए।"
        
        elif language == "en":
            if name:
                return f"Hello {name}, this is RAFail. Hope you're doing well. {self.config.USER_TITLE} is a bit busy, but I'm here to help."
            else:
                return f"Hello, this is RAFail. Hope you're well. {self.config.USER_TITLE} is busy right now. Please tell me how I can help."
        
        else:  # hinglish
            if name:
                return f"Hello {name} ji, मैं RAFail हूँ। Hope आप ठीक हैं। अभी {self.config.USER_TITLE} busy हैं, मैं help कर सकती हूँ।"
            else:
                return f"Hello, मैं RAFail हूँ। Hope सब ठीक है। {self.config.USER_TITLE} busy हैं, कैसे help करूँ?"
    
    def _brief_greeting(
        self,
        name: Optional[str],
        language: str
    ) -> str:
        """Brief greeting for callers who prefer quick calls"""
        if language == "hi":
            if name:
                return f"नमस्ते {name} जी, RAFail बोल रही हूँ। बताइए।"
            else:
                return f"नमस्ते, RAFail बोल रही हूँ। {self.config.USER_TITLE} व्यस्त हैं। बताइए।"
        
        elif language == "en":
            if name:
                return f"Hello {name}, RAFail here. Please go ahead."
            else:
                return f"Hello, RAFail speaking. {self.config.USER_TITLE} is busy. How can I help?"
        
        else:  # hinglish
            if name:
                return f"Hello {name} ji, RAFail here। बताइए।"
            else:
                return f"Hello, RAFail speaking। {self.config.USER_TITLE} busy हैं। कैसे help करूँ?"
    
    def _recognized_greeting(
        self,
        name: Optional[str],
        language: str
    ) -> str:
        """Standard greeting but with name recognition"""
        if language == "hi":
            if name:
                return f"नमस्ते {name} जी, मैं RAFail बोल रही हूँ। अभी {self.config.USER_TITLE} थोड़े व्यस्त हैं। मैं आपकी कैसे सहायता करूँ?"
            else:
                return f"नमस्ते, मैं RAFail बोल रही हूँ। अभी {self.config.USER_TITLE} व्यस्त हैं। कैसे मदद करूँ?"
        
        elif language == "en":
            if name:
                return f"Hello {name}, this is RAFail. {self.config.USER_TITLE} is busy at the moment. How can I help you?"
            else:
                return f"Hello, this is RAFail. {self.config.USER_TITLE} is busy. How may I assist you?"
        
        else:  # hinglish
            if name:
                return f"Hello {name} ji, मैं RAFail हूँ। {self.config.USER_TITLE} abhi busy हैं। कैसे help करूँ?"
            else:
                return f"Hello, मैं RAFail हूँ। {self.config.USER_TITLE} busy हैं। कैसे assist करूँ?"
    
    def get_confirmation_phrase(
        self,
        phone_number: str,
        language: str = "hi"
    ) -> str:
        """
        Get confirmation phrase based on caller memory
        
        If caller dislikes repetition, use softer confirmation
        """
        memory = memory_manager.get_memory(phone_number)
        
        # Check if caller dislikes repetition
        if (memory and memory.preferences and 
            memory.preferences.should_use() and
            memory.preferences.dislikes_repetition):
            
            # Softer confirmation
            if language == "hi":
                return "ठीक है, मैं नोट कर रही हूँ।"
            elif language == "en":
                return "Alright, I've noted that down."
            else:
                return "ठीक है, noted।"
        
        # Standard confirmation with repetition
        if language == "hi":
            return "मैं एक बार कन्फ़र्म कर लेती हूँ —"
        elif language == "en":
            return "Let me confirm that —"
        else:
            return "मैं confirm कर लेती हूँ —"
    
    def should_use_detailed_explanation(self, phone_number: str) -> bool:
        """Check if caller prefers detailed explanations"""
        memory = memory_manager.get_memory(phone_number)
        
        if (memory and memory.preferences and 
            memory.preferences.should_use()):
            return memory.preferences.prefers_detailed_explanation or False
        
        return False  # Default to brief


# ============================================================================
# GLOBAL GREETING GENERATOR INSTANCE
# ============================================================================

greeting_generator = MemoryAwareGreeting()
