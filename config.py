"""
RAFAIL - Personal Emotional AI Call Manager
Core configuration and settings
"""
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Configuration class for RAFAIL system"""
    
    # Cerebras API Settings
    CEREBRAS_API_KEY: str = os.getenv("CEREBRAS_API_KEY", "")
    CEREBRAS_MODEL: str = os.getenv("CEREBRAS_MODEL", "llama-3.3-70b")
    
    # User Settings
    USER_NAME: str = os.getenv("USER_NAME", "User")
    USER_TITLE: str = os.getenv("USER_TITLE", "Sir")  # How RAFAIL refers to user (Sir/Boss/etc)
    USER_PREFERRED_LANGUAGE: str = os.getenv("USER_PREFERRED_LANGUAGE", "hindi")
    
    # Call Settings
    MAX_CALL_DURATION_MINUTES: int = int(os.getenv("MAX_CALL_DURATION_MINUTES", "30"))
    AUTO_CLASSIFY_PRIORITY: bool = os.getenv("AUTO_CLASSIFY_PRIORITY", "true").lower() == "true"
    
    # System Settings
    CALL_LOGS_DIR: str = os.path.join(os.getcwd(), "call_logs")
    
    @classmethod
    def validate(cls) -> bool:
        """Validate critical configuration"""
        if not cls.CEREBRAS_API_KEY:
            raise ValueError("CEREBRAS_API_KEY is not set. Please configure it in .env file")
        return True
    
    @classmethod
    def initialize(cls):
        """Initialize configuration and create necessary directories"""
        cls.validate()
        
        # Create call logs directory if it doesn't exist
        if not os.path.exists(cls.CALL_LOGS_DIR):
            os.makedirs(cls.CALL_LOGS_DIR)


# Priority levels
class Priority:
    CRITICAL = "🔴 Critical"
    IMPORTANT = "🟠 Important"
    NORMAL = "🟢 Normal"
    LOW = "⚪ Low priority"


# Emotion types
class Emotion:
    ANGRY = "angry"
    SAD = "sad"
    STRESSED = "stressed"
    HAPPY = "happy"
    URGENT = "urgent"
    CONFUSED = "confused"
    SILENT = "silent"
    NEUTRAL = "neutral"


# Urgency levels
class Urgency:
    NORMAL = "Normal"
    IMPORTANT = "Important"
    VERY_URGENT = "Very Urgent"


# Language options
class Language:
    HINDI = "hindi"
    ENGLISH = "english"
    HINGLISH = "hinglish"
