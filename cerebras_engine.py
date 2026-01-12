"""
Cerebras API Integration for RAFAIL
Ultra-fast reasoning engine using official Cerebras Cloud SDK
"""
import os
import json
import re
from typing import List, Dict, Optional
from cerebras.cloud.sdk import Cerebras
from config import Config


class CerebrasEngine:
    """Cerebras API integration for ultra-fast reasoning using official SDK"""
    
    def __init__(self):
        self.api_key = Config.CEREBRAS_API_KEY
        self.model = Config.CEREBRAS_MODEL
        
        # Initialize Cerebras client with official SDK
        self.client = Cerebras(
            api_key=self.api_key
        )
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500,
        stream: bool = False
    ) -> Optional[str]:
        """
        Generate response using Cerebras Cloud SDK
        
        Args:
            messages: List of conversation messages
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response
        
        Returns:
            Generated response text
        """
        try:
            chat_completion = self.client.chat.completions.create(
                messages=messages,
                model=self.model,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            # Extract content from response
            if hasattr(chat_completion, 'choices') and len(chat_completion.choices) > 0:
                return chat_completion.choices[0].message.content
            else:
                print("Error: No response from Cerebras API")
                return None
                
        except Exception as e:
            print(f"Cerebras API error: {str(e)}")
            return None
    
    def analyze_emotion(self, user_input: str, context: str = "") -> Dict:
        """
        Analyze emotion from user input
        
        Args:
            user_input: The caller's message
            context: Additional context about the conversation
        
        Returns:
            Dictionary with emotion analysis
        """
        system_prompt = """You are an emotion detection expert. Analyze the caller's message and detect their emotional state.
        
Classify into one of these emotions: angry, sad, stressed, happy, urgent, confused, silent, neutral

Provide your analysis in this exact JSON format:
{
    "emotion": "emotion_name",
    "confidence": 0.85,
    "indicators": ["indicator1", "indicator2"],
    "response_strategy": "strategy description"
}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context: {context}\n\nCaller message: {user_input}\n\nAnalyze the emotion:"}
        ]
        
        response = self.generate_response(messages, temperature=0.3, max_tokens=300)
        
        if response:
            try:
                # Try to extract JSON from the response
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    # Fallback to neutral
                    return {
                        "emotion": "neutral",
                        "confidence": 0.5,
                        "indicators": ["Unable to parse response"],
                        "response_strategy": "Proceed with calm and professional tone"
                    }
            except json.JSONDecodeError:
                return {
                    "emotion": "neutral",
                    "confidence": 0.5,
                    "indicators": ["JSON parse error"],
                    "response_strategy": "Proceed with calm and professional tone"
                }
        
        return {
            "emotion": "neutral",
            "confidence": 0.5,
            "indicators": ["No response from API"],
            "response_strategy": "Proceed with calm and professional tone"
        }
    
    def classify_priority(self, call_purpose: str, urgency: str, caller_relationship: str = "unknown") -> str:
        """
        Classify call priority based on purpose and urgency
        
        Args:
            call_purpose: The purpose of the call
            urgency: Urgency level (Normal/Important/Very Urgent)
            caller_relationship: Relationship to user (family/work/unknown)
        
        Returns:
            Priority classification string
        """
        system_prompt = """You are a priority classification expert. Classify the call into one of these priorities:
        
- 🔴 Critical (family emergencies, urgent work deadlines, health issues)
- 🟠 Important (work matters, scheduled meetings, important updates)
- 🟢 Normal (general inquiries, casual updates, routine matters)
- ⚪ Low priority (spam, promotions, sales calls)

Respond with ONLY the priority emoji and text (e.g., "🔴 Critical")"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Call Purpose: {call_purpose}\nUrgency: {urgency}\nRelationship: {caller_relationship}\n\nClassify priority:"}
        ]
        
        response = self.generate_response(messages, temperature=0.2, max_tokens=50)
        
        if response:
            response = response.strip()
            if "🔴" in response or "Critical" in response:
                return "🔴 Critical"
            elif "🟠" in response or "Important" in response:
                return "🟠 Important"
            elif "⚪" in response or "Low" in response:
                return "⚪ Low priority"
            else:
                return "🟢 Normal"
        
        return "🟢 Normal"  # Default fallback
