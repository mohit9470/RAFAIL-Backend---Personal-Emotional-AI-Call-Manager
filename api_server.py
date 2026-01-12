"""
RAFAIL REST API Server
Complete backend API for Android/Web frontend integration
"""
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from functools import wraps
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import sqlite3
import os

from memory_database import memory_db
from caller_memory import memory_manager, RelationshipType
from voice_personality import voice_modulator, EmotionState
from event_handlers import rafail_event_handler
from events import CallStartedEvent, CallEndedEvent, event_dispatcher, UserStatus
from config import Config
from ai_provider_engine import ai_engine

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for frontend
app.config['JSON_AS_ASCII'] = False
app.config['SECRET_KEY'] = secrets.token_hex(32)

# ============================================================================
# USER DATABASE
# ============================================================================

class UserDatabase:
    """Simple user management database"""
    
    def __init__(self, db_path: str = "./rafail_users.db"):
        self.db_path = db_path
        self.initialize_database()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def initialize_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # User settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_settings (
                user_id TEXT PRIMARY KEY,
                voice_style TEXT DEFAULT 'warm',
                voice_speed REAL DEFAULT 1.0,
                language TEXT DEFAULT 'hi',
                ask_before_answering BOOLEAN DEFAULT 1,
                auto_answer_when_busy BOOLEAN DEFAULT 1,
                memory_enabled BOOLEAN DEFAULT 1,
                status_mode TEXT DEFAULT 'available',
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Call summaries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS call_summaries (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                caller_name TEXT,
                caller_number TEXT NOT NULL,
                emotion TEXT DEFAULT 'calm',
                message TEXT,
                urgency TEXT DEFAULT 'medium',
                timestamp INTEGER NOT NULL,
                duration INTEGER DEFAULT 0,
                transcription TEXT,
                handled_by TEXT DEFAULT 'assistant',
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_calls ON call_summaries(user_id, timestamp DESC)")
        
        conn.commit()
        conn.close()

user_db = UserDatabase()

# ============================================================================
# JWT AUTHENTICATION
# ============================================================================

def generate_token(user_id: str) -> str:
    """Generate JWT token for user"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(days=30)
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def verify_token(token: str) -> Optional[str]:
    """Verify JWT token and return user_id"""
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload['user_id']
    except:
        return None

def require_auth(f):
    """Decorator for protected routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({"success": False, "error": "Missing authorization"}), 401
        
        token = auth_header.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({"success": False, "error": "Invalid token"}), 401
        
        # Add user_id to kwargs
        kwargs['user_id'] = user_id
        return f(*args, **kwargs)
    
    return decorated

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    """Get user by ID"""
    conn = user_db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """
    Register new user
    POST /api/auth/register
    """
    try:
        data = request.get_json()
        
        email = data.get('email')
        password = data.get('password')
        name = data.get('name')
        phone = data.get('phone')
        
        if not all([email, password, name, phone]):
            return jsonify({
                "success": False,
                "error": "Missing required fields"
            }), 400
        
        # Generate user ID
        user_id = secrets.token_hex(16)
        password_hash = hash_password(password)
        
        # Insert user
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO users (id, email, password_hash, name, phone)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, email, password_hash, name, phone))
            
            # Create default settings
            cursor.execute("""
                INSERT INTO user_settings (user_id)
                VALUES (?)
            """, (user_id,))
            
            conn.commit()
            
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({
                "success": False,
                "error": "Email already registered"
            }), 400
        
        conn.close()
        
        # Generate token
        token = generate_token(user_id)
        
        return jsonify({
            "success": True,
            "token": token,
            "user": {
                "id": user_id,
                "email": email,
                "name": name,
                "phone": phone
            }
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """
    User login
    POST /api/auth/login
    """
    try:
        data = request.get_json()
        
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({
                "success": False,
                "error": "Missing credentials"
            }), 400
        
        password_hash = hash_password(password)
        
        # Verify credentials
        conn = user_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM users
            WHERE email = ? AND password_hash = ?
        """, (email, password_hash))
        
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            return jsonify({
                "success": False,
                "error": "Invalid credentials"
            }), 401
        
        user = dict(user)
        token = generate_token(user['id'])
        
        return jsonify({
            "success": True,
            "token": token,
            "user": {
                "id": user['id'],
                "email": user['email'],
                "name": user['name'],
                "phone": user['phone']
            }
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# CALL MANAGEMENT ENDPOINTS
# ============================================================================

@app.route('/api/call/incoming', methods=['POST'])
def call_incoming():
    """
    Handle incoming call notification
    POST /api/call/incoming
    """
    try:
        data = request.get_json()
        
        caller_number = data.get('caller_number')
        caller_name = data.get('caller_name')
        timestamp = data.get('timestamp', int(datetime.now().timestamp()))
        
        if not caller_number:
            return jsonify({
                "success": False,
                "error": "Missing caller_number"
            }), 400
        
        # Generate call ID
        call_id = f"call_{secrets.token_hex(8)}"
        
        # Check if user wants to answer
        # For now, default to assistant handling
        action = "answer"
        
        return jsonify({
            "success": True,
            "call_id": call_id,
            "action": action,
            "message": "Call will be handled by assistant"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/call/handle', methods=['POST'])
@require_auth
def call_handle(user_id: str):
    """
    Handle call action (assistant/user/decline)
    POST /api/call/handle
    """
    try:
        data = request.get_json()
        
        call_id = data.get('call_id')
        action = data.get('action')  # assistant_handle, user_handle, decline
        
        if not call_id or not action:
            return jsonify({
                "success": False,
                "error": "Missing required fields"
            }), 400
        
        # Dispatch call started event
        if action == "assistant_handle":
            event = CallStartedEvent(
                call_id=call_id,
                caller_number=data.get('caller_number', 'unknown'),
                user_status=UserStatus.BUSY
            )
            event_dispatcher.dispatch(event)
            status = "assistant_handling"
            message = "RAFAIL is handling the call"
        
        elif action == "user_handle":
            status = "user_handling"
            message = "Call transferred to user"
        
        else:  # decline
            status = "declined"
            message = "Call declined"
        
        return jsonify({
            "success": True,
            "call_id": call_id,
            "status": status,
            "message": message
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/call/end', methods=['POST'])
@require_auth
def call_end(user_id: str):
    """
    End call and save summary
    POST /api/call/end
    """
    try:
        data = request.get_json()
        
        call_id = data.get('call_id')
        duration = data.get('duration', 0)
        
        if not call_id:
            return jsonify({
                "success": False,
                "error": "Missing call_id"
            }), 400
        
        # Dispatch call ended event
        event = CallEndedEvent(
            call_id=call_id,
            duration_seconds=duration
        )
        result = event_dispatcher.dispatch(event)
        
        # Get call summary from context
        context = rafail_event_handler.active_contexts.get(call_id)
        
        if context and context.call_summary:
            summary = context.call_summary
            
            # Save to database
            conn = user_db.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO call_summaries
                (id, user_id, caller_name, caller_number, emotion, message,
                 urgency, timestamp, duration, transcription, handled_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                call_id, user_id,
                summary.get('caller_name', 'Unknown'),
                summary.get('caller_number', ''),
                summary.get('emotion', 'calm'),
                summary.get('message', ''),
                summary.get('urgency', 'medium'),
                int(datetime.now().timestamp()),
                duration,
                summary.get('transcription', ''),
                'assistant'
            ))
            
            conn.commit()
            conn.close()
        
        return jsonify({
            "success": True,
            "message": "Call ended and summary saved"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/call/summaries', methods=['GET'])
@require_auth
def get_call_summaries(user_id: str):
    """
    Get all call summaries for user
    GET /api/call/summaries
    """
    try:
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM call_summaries
            WHERE user_id = ?
            ORDER BY timestamp DESC
            LIMIT 100
        """, (user_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        summaries = []
        for row in rows:
            summaries.append({
                "id": row['id'],
                "caller_name": row['caller_name'],
                "caller_number": row['caller_number'],
                "emotion": row['emotion'],
                "message": row['message'],
                "urgency": row['urgency'],
                "timestamp": row['timestamp'],
                "duration": row['duration'],
                "transcription": row['transcription'],
                "handled_by": row['handled_by']
            })
        
        return jsonify({
            "success": True,
            "summaries": summaries
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/call/summary/<call_id>', methods=['GET'])
@require_auth
def get_call_summary(user_id: str, call_id: str):
    """
    Get specific call summary
    GET /api/call/summary/<call_id>
    """
    try:
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM call_summaries
            WHERE id = ? AND user_id = ?
        """, (call_id, user_id))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return jsonify({
                "success": False,
                "error": "Call not found"
            }), 404
        
        return jsonify({
            "id": row['id'],
            "caller_name": row['caller_name'],
            "caller_number": row['caller_number'],
            "emotion": row['emotion'],
            "message": row['message'],
            "urgency": row['urgency'],
            "timestamp": row['timestamp'],
            "duration": row['duration'],
            "transcription": row['transcription'],
            "handled_by": row['handled_by']
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# USER SETTINGS ENDPOINTS
# ============================================================================

@app.route('/api/user/settings', methods=['GET'])
@require_auth
def get_user_settings(user_id: str):
    """
    Get user settings
    GET /api/user/settings
    """
    try:
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM user_settings WHERE user_id = ?
        """, (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return jsonify({
                "success": False,
                "error": "Settings not found"
            }), 404
        
        return jsonify({
            "voice_style": row['voice_style'],
            "voice_speed": row['voice_speed'],
            "language": row['language'],
            "ask_before_answering": bool(row['ask_before_answering']),
            "auto_answer_when_busy": bool(row['auto_answer_when_busy']),
            "memory_enabled": bool(row['memory_enabled']),
            "status_mode": row['status_mode']
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/user/settings', methods=['PUT'])
@require_auth
def update_user_settings(user_id: str):
    """
    Update user settings
    PUT /api/user/settings
    """
    try:
        data = request.get_json()
        
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE user_settings
            SET voice_style = ?,
                voice_speed = ?,
                language = ?,
                ask_before_answering = ?,
                auto_answer_when_busy = ?,
                memory_enabled = ?,
                status_mode = ?
            WHERE user_id = ?
        """, (
            data.get('voice_style', 'warm'),
            data.get('voice_speed', 1.0),
            data.get('language', 'hi'),
            data.get('ask_before_answering', True),
            data.get('auto_answer_when_busy', True),
            data.get('memory_enabled', True),
            data.get('status_mode', 'available'),
            user_id
        ))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": "Settings updated successfully"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/user/status', methods=['PUT'])
@require_auth
def update_user_status(user_id: str):
    """
    Update user status
    PUT /api/user/status
    """
    try:
        data = request.get_json()
        status = data.get('status', 'available')
        
        if status not in ['available', 'busy', 'dnd']:
            return jsonify({
                "success": False,
                "error": "Invalid status"
            }), 400
        
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE user_settings
            SET status_mode = ?
            WHERE user_id = ?
        """, (status, user_id))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": f"Status updated to {status}"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# VOICE & ASSISTANT ENDPOINTS
# ============================================================================

@app.route('/api/assistant/voices', methods=['GET'])
def get_voices():
    """
    Get available voice styles
    GET /api/assistant/voices
    """
    voices = [
        {
            "id": "warm",
            "name": "Warm & Friendly",
            "description": "मिलनसार और दोस्ताना आवाज़",
            "language": "hi"
        },
        {
            "id": "professional",
            "name": "Professional",
            "description": "व्यावसायिक और औपचारिक आवाज़",
            "language": "hi"
        },
        {
            "id": "calm",
            "name": "Calm & Soothing",
            "description": "शांत और आरामदायक आवाज़",
            "language": "hi"
        },
        {
            "id": "energetic",
            "name": "Energetic",
            "description": "ऊर्जावान और उत्साही आवाज़",
            "language": "hi"
        }
    ]
    
    return jsonify({"voices": voices})

@app.route('/api/assistant/voice/test', methods=['POST'])
def test_voice():
    """
    Test voice with sample text
    POST /api/assistant/voice/test
    """
    try:
        data = request.get_json()
        voice_id = data.get('voice_id', 'warm')
        text = data.get('text', 'नमस्ते, मैं RAFail बोल रही हूँ।')
        
        # Here you would actually generate TTS
        # For now, just return success
        
        return jsonify({
            "success": True,
            "message": f"Voice test for {voice_id} completed"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# AI CONFIGURATION ENDPOINTS
# ============================================================================

@app.route('/api/ai/configure', methods=['POST'])
@require_auth
def configure_ai(user_id: str):
    """
    Configure AI provider and API key
    POST /api/ai/configure
    
    Request body:
    {
        "provider": "OpenAI" | "Gemini" | "Cerebras" | "OpenRouter" | "Custom",
        "api_key": "your-api-key",
        "model": "model-name" (optional),
        "custom_url": "https://api.example.com/v1/" (optional, for Custom provider)
    }
    """
    try:
        data = request.get_json()
        
        provider = data.get('provider')
        api_key = data.get('api_key')
        model = data.get('model', '')
        custom_url = data.get('custom_url', '')
        
        if not provider or not api_key:
            return jsonify({
                "success": False,
                "error": "Missing provider or api_key"
            }), 400
        
        # Configure the AI engine
        result = ai_engine.configure(
            provider=provider,
            api_key=api_key,
            model=model if model else None,
            custom_url=custom_url if custom_url else None
        )
        
        return jsonify({
            "success": True,
            "message": result['message'],
            "provider": result['provider'],
            "model": result['model']
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ai/config', methods=['GET'])
@require_auth
def get_ai_config(user_id: str):
    """
    Get current AI configuration
    GET /api/ai/config
    """
    try:
        config = ai_engine.get_current_config()
        
        # Don't return API key for security
        return jsonify({
            "success": True,
            "provider": config['provider'],
            "model": config['model'],
            "is_configured": config['is_configured']
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ai/test', methods=['POST'])
@require_auth
def test_ai(user_id: str):
    """
    Test AI configuration with a sample message
    POST /api/ai/test
    
    Request body:
    {
        "message": "Test message"
    }
    """
    try:
        if not ai_engine.is_configured():
            return jsonify({
                "success": False,
                "error": "AI engine not configured. Call /api/ai/configure first."
            }), 400
        
        data = request.get_json()
        test_message = data.get('message', 'Hello, are you working?')
        
        messages = [
            {"role": "system", "content": "You are RAFAIL, a helpful assistant."},
            {"role": "user", "content": test_message}
        ]
        
        response = ai_engine.generate_response(messages)
        
        if response:
            return jsonify({
                "success": True,
                "response": response,
                "provider": ai_engine.current_provider,
                "model": ai_engine.current_model
            })
        else:
            return jsonify({
                "success": False,
                "error": "Failed to get response from AI"
            }), 500
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# MEMORY MANAGEMENT ENDPOINTS
# ============================================================================

@app.route('/api/memory/relationships', methods=['GET'])
@require_auth
def get_relationships(user_id: str):
    """
    Get all saved relationships
    GET /api/memory/relationships
    """
    try:
        # Get all caller identities from memory database
        with memory_db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT ci.phone_number_hash, ci.name,
                       rc.relationship_type, rc.usual_purpose
                FROM caller_identity ci
                LEFT JOIN relationship_context rc ON ci.caller_id = rc.caller_id
                WHERE ci.user_consent = 1
                ORDER BY ci.last_seen DESC
            """)
            
            rows = cursor.fetchall()
        
        relationships = []
        for row in rows:
            relationships.append({
                "phone": row['phone_number_hash'][:16] + "...",  # Truncated for privacy
                "name": row['name'] or "Unknown",
                "relation": row['relationship_type'] or "unknown",
                "notes": row['usual_purpose'] or ""
            })
        
        return jsonify({
            "relationships": relationships
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/memory/relationship', methods=['POST'])
@require_auth
def add_relationship(user_id: str):
    """
    Add/update relationship
    POST /api/memory/relationship
    """
    try:
        data = request.get_json()
        
        phone = data.get('phone')
        name = data.get('name')
        relation = data.get('relation', 'unknown')
        notes = data.get('notes', '')
        
        if not phone:
            return jsonify({
                "success": False,
                "error": "Missing phone number"
            }), 400
        
        # Update memory
        memory_manager.update_relationship(
            phone_number=phone,
            relationship_type=RelationshipType(relation),
            usual_purpose=notes,
            confidence=0.9
        )
        
        return jsonify({
            "success": True,
            "message": "Relationship saved"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/memory/clear', methods=['DELETE'])
@require_auth
def clear_memory(user_id: str):
    """
    Clear all memory
    DELETE /api/memory/clear
    """
    try:
        # This is a sensitive operation - in production, add confirmation
        
        with memory_db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM caller_identity")
            cursor.execute("DELETE FROM relationship_context")
            cursor.execute("DELETE FROM emotional_patterns")
            cursor.execute("DELETE FROM caller_preferences")
            cursor.execute("DELETE FROM call_history")
        
        return jsonify({
            "success": True,
            "message": "All memory cleared"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# ANALYTICS ENDPOINTS
# ============================================================================

@app.route('/api/analytics/stats', methods=['GET'])
@require_auth
def get_analytics(user_id: str):
    """
    Get analytics statistics
    GET /api/analytics/stats
    """
    try:
        conn = user_db.get_connection()
        cursor = conn.cursor()
        
        # Total calls
        cursor.execute("""
            SELECT COUNT(*) as count FROM call_summaries WHERE user_id = ?
        """, (user_id,))
        total_calls = cursor.fetchone()['count']
        
        # Calls by assistant
        cursor.execute("""
            SELECT COUNT(*) as count FROM call_summaries
            WHERE user_id = ? AND handled_by = 'assistant'
        """, (user_id,))
        assistant_calls = cursor.fetchone()['count']
        
        # Average duration
        cursor.execute("""
            SELECT AVG(duration) as avg FROM call_summaries WHERE user_id = ?
        """, (user_id,))
        avg_duration = cursor.fetchone()['avg'] or 0
        
        # Most common emotion
        cursor.execute("""
            SELECT emotion, COUNT(*) as count FROM call_summaries
            WHERE user_id = ?
            GROUP BY emotion
            ORDER BY count DESC
            LIMIT 1
        """, (user_id,))
        emotion_row = cursor.fetchone()
        most_common_emotion = emotion_row['emotion'] if emotion_row else 'calm'
        
        # Calls by urgency
        cursor.execute("""
            SELECT urgency, COUNT(*) as count FROM call_summaries
            WHERE user_id = ?
            GROUP BY urgency
        """, (user_id,))
        
        urgency_rows = cursor.fetchall()
        calls_by_urgency = {
            "low": 0,
            "medium": 0,
            "high": 0
        }
        for row in urgency_rows:
            calls_by_urgency[row['urgency']] = row['count']
        
        conn.close()
        
        return jsonify({
            "total_calls": total_calls,
            "calls_handled_by_assistant": assistant_calls,
            "average_call_duration": int(avg_duration),
            "most_common_emotion": most_common_emotion,
            "calls_by_urgency": calls_by_urgency
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================================================
# TELEPHONY WEBHOOK ENDPOINTS
# ============================================================================

# Import webhook dependencies
from telephony_adapter import TelephonyAdapterFactory
from event_handlers import rafail_event_handler
from events import (
    CallStartedEvent, SpeechToTextStreamEvent, CallEndedEvent,
    HandoffRequiredEvent, event_dispatcher, HandoffReason, PriorityLevel
)

# Initialize telephony adapter
TELEPHONY_CONFIG = {
    "provider": os.getenv("TELEPHONY_PROVIDER", "twilio"),  # or "exotel" or "airtel_iq"
    "twilio": {
        "account_sid": os.getenv("TWILIO_ACCOUNT_SID", "ACxxxxx"),
        "auth_token": os.getenv("TWILIO_AUTH_TOKEN", "your_auth_token"),
        "phone_number": os.getenv("TWILIO_PHONE_NUMBER", "+1234567890")
    },
    "exotel": {
        "api_key": os.getenv("EXOTEL_API_KEY", "your_api_key"),
        "api_token": os.getenv("EXOTEL_API_TOKEN", "your_api_token"),
        "sid": os.getenv("EXOTEL_SID", "your_sid"),
        "exophone": os.getenv("EXOTEL_EXOPHONE", "+911234567890")
    },
    "airtel_iq": {
        "app_id": os.getenv("AIRTEL_APP_ID", "your_app_id"),
        "app_secret": os.getenv("AIRTEL_APP_SECRET", "your_app_secret"),
        "virtual_number": os.getenv("AIRTEL_VIRTUAL_NUMBER", "+911234567890")
    }
}

provider = TELEPHONY_CONFIG["provider"]
adapter = TelephonyAdapterFactory.create(
    provider,
    TELEPHONY_CONFIG[provider]
)
adapter.initialize()

@app.route('/voice/incoming', methods=['POST'])
def incoming_call():
    """
    Handle incoming call webhook from any provider
    This is the entry point when a call comes in
    """
    try:
        # Get call data from request
        if request.is_json:
            call_data = request.get_json()
        else:
            call_data = request.form.to_dict()
        
        print(f"[Webhook] Incoming call: {call_data}")
        
        # Route to appropriate adapter
        response = adapter.handle_incoming_call(call_data)
        
        # Return provider-specific response
        if provider == "twilio":
            return Response(response.get("twiml"), mimetype='text/xml')
        elif provider == "exotel":
            return Response(response.get("passthru"), mimetype='text/xml')
        else:
            return jsonify(response)
    
    except Exception as e:
        print(f"[Webhook] Error handling incoming call: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/voice/speech', methods=['POST'])
def speech_input():
    """
    Handle live speech transcription from telephony provider
    Receives continuous text chunks during call
    """
    try:
        data = request.get_json() or request.form.to_dict()
        
        call_id = data.get('call_id') or data.get('CallSid')
        speech_text = data.get('SpeechResult') or data.get('text')
        confidence = float(data.get('Confidence', 0.8))
        
        if not call_id or not speech_text:
            return jsonify({"error": "Missing required fields"}), 400
        
        # Create speech stream event
        event = SpeechToTextStreamEvent(
            call_id=call_id,
            text_chunk=speech_text,
            confidence=confidence
        )
        
        # Dispatch to RAFAIL
        result = event_dispatcher.dispatch(event)
        
        # Get RAFAIL's response
        context = rafail_event_handler.active_contexts.get(call_id)
        if context and context.conversation_history:
            last_message = context.conversation_history[-1]
            if last_message['role'] == 'assistant':
                response_text = last_message['content']
                
                # Send TTS back to caller
                voice_config = {}  # Would get from emotion state
                adapter.send_tts(call_id, response_text, voice_config)
        
        return jsonify({
            "status": "processed",
            "call_id": call_id
        })
    
    except Exception as e:
        print(f"[Webhook] Error handling speech: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/voice/ended', methods=['POST'])
def call_ended():
    """
    Handle call termination webhook
    Triggered when caller hangs up or call times out
    """
    try:
        data = request.get_json() or request.form.to_dict()
        
        call_id = data.get('call_id') or data.get('CallSid')
        duration = int(data.get('CallDuration', 0))
        
        # Create call ended event
        event = CallEndedEvent(
            call_id=call_id,
            duration_seconds=duration
        )
        
        # Dispatch to RAFAIL
        result = event_dispatcher.dispatch(event)
        
        return jsonify({
            "status": "completed",
            "call_id": call_id,
            "duration": duration
        })
    
    except Exception as e:
        print(f"[Webhook] Error handling call end: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/voice/handoff', methods=['POST'])
def emergency_handoff():
    """
    Handle emergency handoff request
    Used when RAFAIL detects critical situation requiring human intervention
    """
    try:
        data = request.get_json() or request.form.to_dict()
        
        call_id = data.get('call_id')
        reason = data.get('reason', 'emergency')
        context = data.get('context', '')
        
        # Create handoff event
        event = HandoffRequiredEvent(
            call_id=call_id,
            reason=HandoffReason(reason),
            urgency=PriorityLevel.CRITICAL,
            context=context
        )
        
        # Dispatch to RAFAIL
        result = event_dispatcher.dispatch(event)
        
        # Transfer call to user's number
        user_number = os.getenv("USER_PHONE_NUMBER", "+91XXXXXXXXXX")  # Would come from config
        adapter.transfer_call(call_id, user_number)
        
        return jsonify({
            "status": "transferred",
            "call_id": call_id,
            "destination": user_number
        })
    
    except Exception as e:
        print(f"[Webhook] Error handling handoff: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/voice/status', methods=['POST'])
def call_status():
    """
    Handle call status updates from provider
    Useful for tracking call progress
    """
    try:
        data = request.get_json() or request.form.to_dict()
        
        call_id = data.get('CallSid')
        status = data.get('CallStatus')
        
        print(f"[Webhook] Call status update: {call_id} - {status}")
        
        return jsonify({"status": "received"})
    
    except Exception as e:
        print(f"[Webhook] Error handling status: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/test/call', methods=['POST'])
def test_call():
    """
    Test endpoint for simulating calls during development
    Remove in production!
    """
    try:
        test_data = request.get_json() or {}
        
        # Simulate incoming call
        call_data = {
            "CallSid": f"TEST_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "From": test_data.get("from", "+919876543210"),
            "To": test_data.get("to", "+911234567890"),
            "CallStatus": "ringing"
        }
        
        response = adapter.handle_incoming_call(call_data)
        
        return jsonify({
            "test": True,
            "call_data": call_data,
            "response": response
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "RAFAIL REST API",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    })

# Also add the webhook health check
@app.route('/health', methods=['GET'])
def webhook_health_check():
    """Health check endpoint for telephony webhooks"""
    return jsonify({
        "status": "healthy",
        "service": "RAFAIL Telephony Webhooks",
        "provider": provider,
        "timestamp": datetime.now().isoformat()
    })

# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║               RAFAIL REST API Server                         ║
║          Complete Backend for Android/Web Frontend           ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    print("\n📡 API Endpoints:")
    print("\n🔐 Authentication:")
    print("  POST   /api/auth/register")
    print("  POST   /api/auth/login")
    
    print("\n📞 Call Management:")
    print("  POST   /api/call/incoming")
    print("  POST   /api/call/handle")
    print("  POST   /api/call/end")
    print("  GET    /api/call/summaries")
    print("  GET    /api/call/summary/<id>")
    
    print("\n📞 Telephony Webhooks:")
    print("  POST   /voice/incoming")
    print("  POST   /voice/speech")
    print("  POST   /voice/ended")
    print("  POST   /voice/handoff")
    print("  POST   /voice/status")
    print("  POST   /test/call")
    
    print("\n⚙️  User Settings:")
    print("  GET    /api/user/settings")
    print("  PUT    /api/user/settings")
    print("  PUT    /api/user/status")
    
    print("\n🎤 Voice & Assistant:")
    print("  GET    /api/assistant/voices")
    print("  POST   /api/assistant/voice/test")
    
    print("\n🤖 AI Configuration:")
    print("  POST   /api/ai/configure")
    print("  GET    /api/ai/config")
    print("  POST   /api/ai/test")
    
    print("\n🧠 Memory Management:")
    print("  GET    /api/memory/relationships")
    print("  POST   /api/memory/relationship")
    print("  DELETE /api/memory/clear")
    
    print("\n📊 Analytics:")
    print("  GET    /api/analytics/stats")
    
    print("\n💚 Health Check:")
    print("  GET    /api/health")
    print("  GET    /health")
    
    print("\n" + "="*62)
    port = int(os.getenv('PORT', 8000))
    print(f"🚀 Starting server on http://0.0.0.0:{port}")
    print("="*62 + "\n")
    
    app.run(host='0.0.0.0', port=port, debug=False)
