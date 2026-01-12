"""
Call Handler - Main logic for managing incoming calls with priority classification
"""
import uuid
import json
import os
from datetime import datetime
from typing import Optional, Dict, List
from models import CallInfo, ConversationContext, CallSummary, EmotionAnalysis
from conversation_manager import ConversationManager
from emotion_detector import EmotionDetector
from cerebras_engine import CerebrasEngine
from config import Config, Priority, Urgency, Language


class CallHandler:
    """Main handler for managing incoming calls with full RAFAIL capabilities"""
    
    def __init__(self):
        self.conversation_manager = ConversationManager()
        self.emotion_detector = EmotionDetector()
        self.engine = CerebrasEngine()
        
        # Call states
        self.STATES = {
            "GREETING": "greeting",
            "INFORMATION_GATHERING": "gathering",
            "CONFIRMATION": "confirmation",
            "CLOSING": "closing",
            "ENDED": "ended"
        }
        
        # Security keywords to detect sensitive requests
        self.security_keywords = [
            "location", "address", "schedule", "calendar", "where",
            "payment", "pay", "money", "transfer", "account",
            "password", "pin", "otp", "code"
        ]
    
    def start_call(self, caller_number: Optional[str] = None) -> ConversationContext:
        """
        Initialize a new call
        
        Args:
            caller_number: Phone number of caller (if available)
        
        Returns:
            ConversationContext for the new call
        """
        call_id = str(uuid.uuid4())[:8]
        
        call_info = CallInfo(
            call_id=call_id,
            caller_number=caller_number,
            call_start_time=datetime.now()
        )
        
        context = ConversationContext(
            call_info=call_info,
            current_language=Config.USER_PREFERRED_LANGUAGE
        )
        
        return context
    
    def handle_greeting(self, context: ConversationContext) -> str:
        """
        Handle call greeting
        
        Args:
            context: Current conversation context
        
        Returns:
            Greeting message
        """
        greeting = self.conversation_manager.get_greeting(context.current_language)
        context.add_message("assistant", greeting)
        return greeting
    
    def handle_user_input(
        self,
        context: ConversationContext,
        user_input: str
    ) -> Dict[str, any]:
        """
        Process user input and generate appropriate response
        
        Args:
            context: Current conversation context
            user_input: User's message
        
        Returns:
            Dictionary with response and metadata
        """
        # Add user message to context
        context.add_message("user", user_input)
        
        # Detect language if first real input
        if len(context.conversation_history) <= 2:
            detected_lang = self.conversation_manager.detect_language(user_input)
            context.current_language = detected_lang
        
        # Check for security concerns
        security_issue = self._check_security(user_input)
        if security_issue:
            response = self._handle_security_response(context.current_language, security_issue)
            context.add_message("assistant", response)
            return {
                "response": response,
                "security_alert": True,
                "emotion": None,
                "should_continue": True
            }
        
        # Detect emotion
        conversation_context = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in context.conversation_history[-5:]
        ])
        
        emotion_analysis = self.emotion_detector.detect_emotion(user_input, conversation_context)
        context.add_emotion(emotion_analysis)
        
        # Check for spam/sales pattern
        if self._is_spam_or_sales(user_input):
            response = self._handle_spam_call(context.current_language)
            context.add_message("assistant", response)
            return {
                "response": response,
                "emotion": emotion_analysis,
                "call_type": "spam",
                "should_continue": False
            }
        
        # Extract information from user input
        self._extract_information(context, user_input)
        
        # Check if we have all required information
        missing_info = self._get_missing_information(context)
        
        if missing_info:
            # Ask for missing information
            response = self.conversation_manager.build_information_gathering_prompt(
                missing_info,
                context.current_language
            )
        else:
            # All information collected, confirm
            response = self.conversation_manager.confirm_message(
                context,
                context.current_language
            )
        
        # If emotion needs special handling
        if emotion_analysis.primary_emotion in ["angry", "sad", "stressed"]:
            # Add empathetic response
            empathy_template = self.emotion_detector.get_adaptive_response_template(
                emotion_analysis.primary_emotion
            )
            response = empathy_template + "\n\n" + response
        
        context.add_message("assistant", response)
        
        return {
            "response": response,
            "emotion": emotion_analysis,
            "missing_info": missing_info,
            "should_continue": True
        }
    
    def _extract_information(self, context: ConversationContext, user_input: str):
        """Extract and update information from user input"""
        info = context.collected_info
        
        # Use AI to extract structured information
        extraction_prompt = f"""Extract information from this caller message. Return JSON only.

Message: "{user_input}"

Extract these fields if present:
- caller_name: person's name
- purpose: reason for calling
- urgency: Normal/Important/Very Urgent
- callback_time: preferred time for callback
- contact_method: call/message/whatsapp

Return valid JSON only, with null for missing fields."""

        messages = [
            {"role": "system", "content": "You are an information extraction expert. Return only valid JSON."},
            {"role": "user", "content": extraction_prompt}
        ]
        
        response = self.engine.generate_response(messages, temperature=0.2, max_tokens=200)
        
        if response:
            try:
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    extracted = json.loads(json_match.group())
                    
                    # Update context with extracted info
                    for key, value in extracted.items():
                        if value and value != "null" and value != "None":
                            context.update_info(key, value)
            except:
                pass  # If extraction fails, continue without it
    
    def _get_missing_information(self, context: ConversationContext) -> List[str]:
        """Determine what information is still missing"""
        required_fields = ["caller_name", "purpose", "urgency"]
        missing = []
        
        for field in required_fields:
            if field not in context.collected_info or not context.collected_info[field]:
                missing.append(field)
        
        return missing
    
    def _check_security(self, user_input: str) -> Optional[str]:
        """Check if user input contains security-sensitive requests"""
        user_input_lower = user_input.lower()
        
        for keyword in self.security_keywords:
            if keyword in user_input_lower:
                if any(word in user_input_lower for word in ["where", "location", "address"]):
                    return "location"
                elif any(word in user_input_lower for word in ["schedule", "calendar", "meeting"]):
                    return "schedule"
                elif any(word in user_input_lower for word in ["payment", "money", "pay"]):
                    return "payment"
        
        return None
    
    def _handle_security_response(self, language: str, issue_type: str) -> str:
        """Generate security-conscious response"""
        responses = {
            Language.HINDI: "इस बारे में वो आपसे सीधे बात करना ज़्यादा बेहतर समझेंगे, मैं आपका संदेश पहुँचा दूँगी।",
            Language.ENGLISH: "They would prefer to discuss this directly with you. I will convey your message.",
            Language.HINGLISH: "इस बारे में वो directly आपसे बात करना prefer करेंगे। मैं आपका message दे दूँगी।"
        }
        
        return responses.get(language, responses[Language.HINDI])
    
    def _is_spam_or_sales(self, user_input: str) -> bool:
        """Detect if call is spam or sales"""
        spam_keywords = [
            "offer", "discount", "promotion", "sale", "free", "win",
            "credit card", "loan", "insurance", "investment",
            "ऑफर", "डिस्काउंट", "सेल", "फ्री", "लोन"
        ]
        
        user_input_lower = user_input.lower()
        spam_count = sum(1 for keyword in spam_keywords if keyword in user_input_lower)
        
        return spam_count >= 2
    
    def _handle_spam_call(self, language: str) -> str:
        """Generate polite rejection for spam/sales calls"""
        responses = {
            Language.HINDI: "अभी वो इस तरह की कॉल्स नहीं ले रहे हैं, धन्यवाद।",
            Language.ENGLISH: "They are not taking such calls at the moment, thank you.",
            Language.HINGLISH: "अभी वो ऐसी calls नहीं ले रहे हैं, thank you।"
        }
        
        return responses.get(language, responses[Language.HINDI])
    
    def end_call(self, context: ConversationContext) -> CallSummary:
        """
        End call and generate summary
        
        Args:
            context: Conversation context
        
        Returns:
            CallSummary object
        """
        # Calculate call duration
        context.call_info.call_end_time = datetime.now()
        duration = context.call_info.call_end_time - context.call_info.call_start_time
        context.call_info.duration_seconds = int(duration.total_seconds())
        
        # Get emotion summary
        emotion_summary = self.emotion_detector.get_emotion_summary(context.detected_emotions)
        
        # Classify priority if enabled
        priority = Priority.NORMAL
        if Config.AUTO_CLASSIFY_PRIORITY:
            purpose = context.collected_info.get("purpose", "General inquiry")
            urgency = context.collected_info.get("urgency", Urgency.NORMAL)
            priority = self.engine.classify_priority(purpose, urgency)
        
        # Build message
        message = context.collected_info.get("message", "")
        if not message and "purpose" in context.collected_info:
            message = context.collected_info["purpose"]
        
        # Determine confidence level
        confidence = self._calculate_confidence(context)
        
        # Generate closing message
        closing = self.conversation_manager.get_closing(context.current_language)
        context.add_message("assistant", closing)
        
        # Create summary
        summary = CallSummary(
            call_id=context.call_info.call_id,
            timestamp=context.call_info.call_start_time.strftime("%Y-%m-%d %H:%M:%S"),
            caller_name=context.collected_info.get("caller_name"),
            emotional_tone=emotion_summary,
            call_purpose=context.collected_info.get("purpose"),
            message=message,
            urgency_level=context.collected_info.get("urgency", Urgency.NORMAL),
            priority_classification=priority,
            callback_preference=context.collected_info.get("callback_time"),
            language_used=context.current_language.title(),
            confidence_level=confidence,
            duration=f"{context.call_info.duration_seconds}s"
        )
        
        # Save call log
        self._save_call_log(summary, context)
        
        return summary
    
    def _calculate_confidence(self, context: ConversationContext) -> str:
        """Calculate confidence level based on information completeness"""
        required_fields = ["caller_name", "purpose", "urgency"]
        collected_count = sum(
            1 for field in required_fields 
            if field in context.collected_info and context.collected_info[field]
        )
        
        if collected_count == len(required_fields):
            return "High"
        elif collected_count >= 2:
            return "Medium"
        else:
            return "Low"
    
    def _save_call_log(self, summary: CallSummary, context: ConversationContext):
        """Save call log to file"""
        log_file = os.path.join(
            Config.CALL_LOGS_DIR,
            f"call_{summary.call_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        log_data = {
            "summary": summary.dict(),
            "conversation_history": context.conversation_history,
            "emotions_detected": [
                {
                    "emotion": e.primary_emotion,
                    "confidence": e.confidence,
                    "strategy": e.response_strategy
                }
                for e in context.detected_emotions
            ]
        }
        
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, ensure_ascii=False, indent=2)
