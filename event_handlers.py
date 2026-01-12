"""
Event Handlers for RAFAIL Call Events
Processes all tool-call events and coordinates RAFAIL's responses
"""
from typing import Dict, Any, Optional
from datetime import datetime
from events import (
    CallStartedEvent, SpeechToTextStreamEvent, EmotionUpdateEvent,
    CollectCallerInfoEvent, CallSummaryGeneratedEvent, CallEndedEvent,
    HandoffRequiredEvent, event_dispatcher, CallContext, EmotionState
)
from voice_personality import voice_modulator, voice_safety, tts_prompts
from call_handler import CallHandler
from emotion_detector import EmotionDetector
from models import ConversationContext, CallInfo


# ============================================================================
# EVENT HANDLER CLASS
# ============================================================================

class RAFAILEventHandler:
    """
    Central event handler for all RAFAIL call events
    Coordinates between telephony, AI brain, and user notifications
    """
    
    def __init__(self):
        self.call_handler = CallHandler()
        self.emotion_detector = EmotionDetector()
        self.active_contexts: Dict[str, ConversationContext] = {}
        
        # Register all event handlers
        self._register_handlers()
    
    def _register_handlers(self):
        """Register all event handlers with dispatcher"""
        event_dispatcher.register_handler("call_started", self.handle_call_started)
        event_dispatcher.register_handler("speech_to_text_stream", self.handle_speech_stream)
        event_dispatcher.register_handler("emotion_update", self.handle_emotion_update)
        event_dispatcher.register_handler("collect_caller_info", self.handle_collect_info)
        event_dispatcher.register_handler("call_summary_generated", self.handle_call_summary)
        event_dispatcher.register_handler("call_ended", self.handle_call_ended)
        event_dispatcher.register_handler("handoff_required", self.handle_handoff)
    
    # ========================================================================
    # HANDLER: call_started
    # ========================================================================
    
    def handle_call_started(self, event: CallStartedEvent) -> Dict[str, Any]:
        """
        Handle call initiation
        
        Actions:
        - Initialize greeting
        - Start emotion detection
        - Lock privacy mode
        """
        print(f"[EVENT] Call Started: {event.call_id}")
        
        # Create call context
        call_context = event_dispatcher.start_call(event)
        
        # Initialize RAFAIL conversation context
        conversation_context = self.call_handler.start_call(event.caller_number)
        self.active_contexts[event.call_id] = conversation_context
        
        # Generate greeting based on initial state
        greeting = self.call_handler.handle_greeting(conversation_context)
        
        # Get TTS config for neutral greeting
        tts_config = voice_modulator.get_tts_config(EmotionState.NEUTRAL)
        
        # Validate greeting text
        is_valid, error = voice_safety.validate_text(greeting)
        if not is_valid:
            print(f"[WARNING] Greeting validation failed: {error}")
        
        # Add natural pauses
        greeting_with_pauses = voice_safety.add_natural_pauses(greeting, EmotionState.NEUTRAL)
        
        return {
            "status": "success",
            "call_id": event.call_id,
            "greeting": greeting,
            "greeting_with_ssml": greeting_with_pauses,
            "tts_config": tts_config,
            "privacy_mode": "locked",
            "emotion_detection": "active"
        }
    
    # ========================================================================
    # HANDLER: speech_to_text_stream
    # ========================================================================
    
    def handle_speech_stream(self, event: SpeechToTextStreamEvent) -> Dict[str, Any]:
        """
        Handle live transcription stream
        
        Actions:
        - Continuously analyze emotion, intent, urgency
        - Adapt tone dynamically
        - Buffer text until complete sentence
        """
        print(f"[EVENT] Speech Stream: {event.call_id} - '{event.text_chunk[:50]}...'")
        
        context = self.active_contexts.get(event.call_id)
        if not context:
            return {"status": "error", "message": "No active context"}
        
        # Detect language if not already set
        if event.language_hint:
            context.current_language = event.language_hint.value
        
        # Analyze emotion from speech chunk
        emotion_analysis = self.emotion_detector.detect_emotion(
            event.text_chunk,
            conversation_context=str(context.conversation_history[-3:])
        )
        
        # Update call context emotion if changed significantly
        call_context = event_dispatcher.get_call_context(event.call_id)
        if call_context:
            new_emotion = EmotionState(emotion_analysis.primary_emotion)
            if new_emotion != call_context.emotion_state:
                # Trigger emotion update event
                emotion_event = EmotionUpdateEvent(
                    call_id=event.call_id,
                    emotion_state=new_emotion,
                    previous_emotion=call_context.emotion_state,
                    confidence=emotion_analysis.confidence,
                    indicators=emotion_analysis.indicators
                )
                event_dispatcher.dispatch(emotion_event)
        
        return {
            "status": "processed",
            "call_id": event.call_id,
            "emotion_detected": emotion_analysis.primary_emotion,
            "confidence": emotion_analysis.confidence,
            "language": context.current_language
        }
    
    # ========================================================================
    # HANDLER: emotion_update
    # ========================================================================
    
    def handle_emotion_update(self, event: EmotionUpdateEvent) -> Dict[str, Any]:
        """
        Handle emotion state change
        
        Actions:
        - Change pitch, speed, empathy level
        - Switch scripts if needed
        - Adjust conversation strategy
        """
        print(f"[EVENT] Emotion Update: {event.call_id} - {event.previous_emotion} → {event.emotion_state}")
        
        # Update call context
        event_dispatcher.update_call_context(event.call_id, {
            "emotion_state": event.emotion_state
        })
        
        # Get new TTS config for updated emotion
        tts_config = voice_modulator.get_tts_config(event.emotion_state)
        
        # Get adaptive response template
        response_template = self.emotion_detector.get_adaptive_response_template(
            event.emotion_state.value
        )
        
        # Get tone adjustments
        tone_adjustment = self.emotion_detector.get_tone_adjustment(
            event.emotion_state.value
        )
        
        # Check if escalation needed
        should_escalate = self.emotion_detector.should_escalate(
            event.emotion_state.value,
            event.confidence
        )
        
        return {
            "status": "updated",
            "call_id": event.call_id,
            "new_emotion": event.emotion_state.value,
            "tts_config": tts_config,
            "response_template": response_template,
            "tone_adjustment": tone_adjustment,
            "escalation_required": should_escalate
        }
    
    # ========================================================================
    # HANDLER: collect_caller_info
    # ========================================================================
    
    def handle_collect_info(self, event: CollectCallerInfoEvent) -> Dict[str, Any]:
        """
        Handle caller information collection
        
        Stores structured data and prepares for summary
        """
        print(f"[EVENT] Collect Info: {event.call_id} - Caller: {event.caller_name}")
        
        context = self.active_contexts.get(event.call_id)
        if context:
            # Update collected info
            if event.caller_name:
                context.update_info("caller_name", event.caller_name)
            context.update_info("message", event.message)
            context.update_info("urgency", event.urgency.value)
            context.update_info("callback_preference", event.callback_preference.value)
            if event.callback_time:
                context.update_info("callback_time", event.callback_time)
        
        # Update call context
        event_dispatcher.update_call_context(event.call_id, {
            "message_collected": True
        })
        
        return {
            "status": "collected",
            "call_id": event.call_id,
            "data_completeness": len([k for k, v in context.collected_info.items() if v]) if context else 0
        }
    
    # ========================================================================
    # HANDLER: call_summary_generated
    # ========================================================================
    
    def handle_call_summary(self, event: CallSummaryGeneratedEvent) -> Dict[str, Any]:
        """
        Handle final call summary generation
        
        This is sent to the user as notification
        """
        print(f"[EVENT] Call Summary Generated: {event.call_id}")
        
        # Here you would:
        # 1. Send push notification to user
        # 2. Save to database
        # 3. Send email/SMS if configured
        # 4. Update dashboard
        
        return {
            "status": "delivered",
            "call_id": event.call_id,
            "summary": event.summary,
            "notification_sent": True
        }
    
    # ========================================================================
    # HANDLER: call_ended
    # ========================================================================
    
    def handle_call_ended(self, event: CallEndedEvent) -> Dict[str, Any]:
        """
        Handle call termination
        
        Cleanup and finalization
        """
        print(f"[EVENT] Call Ended: {event.call_id} - Duration: {event.duration_seconds}s")
        
        context = self.active_contexts.get(event.call_id)
        
        if context:
            # Generate final summary
            summary = self.call_handler.end_call(context)
            
            # Dispatch summary event
            summary_event = CallSummaryGeneratedEvent(
                call_id=event.call_id,
                summary=summary.dict()
            )
            event_dispatcher.dispatch(summary_event)
            
            # Cleanup
            del self.active_contexts[event.call_id]
        
        # Remove from dispatcher
        event_dispatcher.end_call(event.call_id)
        
        return {
            "status": "completed",
            "call_id": event.call_id,
            "duration": event.duration_seconds
        }
    
    # ========================================================================
    # HANDLER: handoff_required
    # ========================================================================
    
    def handle_handoff(self, event: HandoffRequiredEvent) -> Dict[str, Any]:
        """
        Handle escalation/handoff to human
        
        CRITICAL: Only used for emergencies, legal threats, or user request
        """
        print(f"[ALERT] Handoff Required: {event.call_id} - Reason: {event.reason.value}")
        
        # Update call context
        event_dispatcher.update_call_context(event.call_id, {
            "handoff_triggered": True,
            "priority_level": event.urgency
        })
        
        # Here you would:
        # 1. Alert user immediately (SMS/call)
        # 2. Transfer call to user if available
        # 3. Record reason for audit
        # 4. Log emergency details
        
        return {
            "status": "escalated",
            "call_id": event.call_id,
            "reason": event.reason.value,
            "urgency": event.urgency.value,
            "user_notified": True,
            "context": event.context
        }


# ============================================================================
# GLOBAL HANDLER INSTANCE
# ============================================================================

rafail_event_handler = RAFAILEventHandler()
