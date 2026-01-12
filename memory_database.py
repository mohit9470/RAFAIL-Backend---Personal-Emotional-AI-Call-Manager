"""
SQLite Database Manager for RAFAIL Caller Memory
Replaces JSON file storage with efficient relational database
"""
import sqlite3
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from contextlib import contextmanager
import os


class MemoryDatabase:
    """
    SQLite database manager for caller memory
    
    Tables:
    - caller_identity: Basic caller info
    - relationship_context: Relationship patterns
    - emotional_patterns: Emotional behavior over time
    - caller_preferences: Inferred preferences
    - call_history: Individual call records
    """
    
    def __init__(self, db_path: str = "./rafail_memory.db"):
        self.db_path = db_path
        self.initialize_database()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return dict-like rows
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def initialize_database(self):
        """Create all tables and indexes"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # ============================================================
            # TABLE 1: Caller Identity
            # ============================================================
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS caller_identity (
                    caller_id TEXT PRIMARY KEY,
                    phone_number_hash TEXT UNIQUE NOT NULL,
                    name TEXT,
                    first_seen TIMESTAMP NOT NULL,
                    last_seen TIMESTAMP NOT NULL,
                    call_count INTEGER DEFAULT 1,
                    user_consent BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Index for fast lookups
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_phone_hash 
                ON caller_identity(phone_number_hash)
            """)
            
            # ============================================================
            # TABLE 2: Relationship Context
            # ============================================================
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS relationship_context (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    caller_id TEXT NOT NULL,
                    relationship_type TEXT DEFAULT 'unknown',
                    usual_purpose TEXT,
                    preferred_language TEXT DEFAULT 'hi',
                    formality_level TEXT DEFAULT 'formal',
                    confidence_score REAL DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (caller_id) REFERENCES caller_identity(caller_id)
                        ON DELETE CASCADE
                )
            """)
            
            # Ensure one relationship per caller
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_caller_relationship
                ON relationship_context(caller_id)
            """)
            
            # ============================================================
            # TABLE 3: Emotional Patterns
            # ============================================================
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS emotional_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    caller_id TEXT NOT NULL,
                    common_emotion TEXT DEFAULT 'neutral',
                    stress_frequency TEXT DEFAULT 'low',
                    conflict_risk TEXT DEFAULT 'low',
                    usually_urgent BOOLEAN DEFAULT 0,
                    usually_brief BOOLEAN DEFAULT 0,
                    usually_detailed BOOLEAN DEFAULT 0,
                    confidence_score REAL DEFAULT 0.0,
                    sample_size INTEGER DEFAULT 1,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (caller_id) REFERENCES caller_identity(caller_id)
                        ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_caller_emotions
                ON emotional_patterns(caller_id)
            """)
            
            # ============================================================
            # TABLE 4: Caller Preferences
            # ============================================================
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS caller_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    caller_id TEXT NOT NULL,
                    prefers_quick_calls BOOLEAN,
                    prefers_detailed_explanation BOOLEAN,
                    prefers_callback_morning BOOLEAN,
                    prefers_callback_evening BOOLEAN,
                    prefers_callback_weekend BOOLEAN,
                    dislikes_repetition BOOLEAN,
                    appreciates_confirmation BOOLEAN,
                    prefers_whatsapp_over_call BOOLEAN,
                    confidence_score REAL DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (caller_id) REFERENCES caller_identity(caller_id)
                        ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_caller_prefs
                ON caller_preferences(caller_id)
            """)
            
            # ============================================================
            # TABLE 5: Call History (for analytics)
            # ============================================================
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS call_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    call_id TEXT UNIQUE NOT NULL,
                    caller_id TEXT NOT NULL,
                    call_timestamp TIMESTAMP NOT NULL,
                    duration_seconds INTEGER,
                    emotion_detected TEXT,
                    urgency TEXT,
                    priority TEXT,
                    purpose TEXT,
                    message TEXT,
                    confidence_level TEXT,
                    FOREIGN KEY (caller_id) REFERENCES caller_identity(caller_id)
                        ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_timestamp
                ON call_history(call_timestamp DESC)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_caller_history
                ON call_history(caller_id, call_timestamp DESC)
            """)
            
            print("[Database] Initialized successfully")
    
    # ========================================================================
    # CALLER IDENTITY OPERATIONS
    # ========================================================================
    
    def create_caller(
        self,
        caller_id: str,
        phone_hash: str,
        name: Optional[str] = None,
        user_consent: bool = False
    ) -> bool:
        """Create new caller identity"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                now = datetime.now()
                
                cursor.execute("""
                    INSERT INTO caller_identity 
                    (caller_id, phone_number_hash, name, first_seen, last_seen, 
                     user_consent, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (caller_id, phone_hash, name, now, now, user_consent, now, now))
                
                return True
        except sqlite3.IntegrityError:
            # Caller already exists
            return False
    
    def get_caller(self, caller_id: str) -> Optional[Dict[str, Any]]:
        """Get caller identity"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM caller_identity WHERE caller_id = ?
            """, (caller_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_caller_by_phone_hash(self, phone_hash: str) -> Optional[Dict[str, Any]]:
        """Find caller by phone number hash"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM caller_identity WHERE phone_number_hash = ?
            """, (phone_hash,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_caller_last_seen(self, caller_id: str):
        """Update last seen timestamp and increment call count"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE caller_identity 
                SET last_seen = ?, 
                    call_count = call_count + 1,
                    updated_at = ?
                WHERE caller_id = ?
            """, (datetime.now(), datetime.now(), caller_id))
    
    # ========================================================================
    # RELATIONSHIP CONTEXT OPERATIONS
    # ========================================================================
    
    def upsert_relationship(
        self,
        caller_id: str,
        relationship_type: str,
        usual_purpose: Optional[str] = None,
        preferred_language: str = "hi",
        formality_level: str = "formal",
        confidence_score: float = 0.5
    ):
        """Insert or update relationship context"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO relationship_context 
                (caller_id, relationship_type, usual_purpose, preferred_language,
                 formality_level, confidence_score, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(caller_id) DO UPDATE SET
                    relationship_type = excluded.relationship_type,
                    usual_purpose = excluded.usual_purpose,
                    preferred_language = excluded.preferred_language,
                    formality_level = excluded.formality_level,
                    confidence_score = excluded.confidence_score,
                    last_updated = excluded.last_updated
            """, (caller_id, relationship_type, usual_purpose, preferred_language,
                  formality_level, confidence_score, datetime.now()))
    
    def get_relationship(self, caller_id: str) -> Optional[Dict[str, Any]]:
        """Get relationship context"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM relationship_context WHERE caller_id = ?
            """, (caller_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
    
    # ========================================================================
    # EMOTIONAL PATTERNS OPERATIONS
    # ========================================================================
    
    def upsert_emotional_pattern(
        self,
        caller_id: str,
        common_emotion: str = "neutral",
        stress_frequency: str = "low",
        conflict_risk: str = "low",
        usually_urgent: bool = False,
        usually_brief: bool = False,
        confidence_score: float = 0.5,
        sample_size: int = 1
    ):
        """Insert or update emotional patterns"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO emotional_patterns 
                (caller_id, common_emotion, stress_frequency, conflict_risk,
                 usually_urgent, usually_brief, confidence_score, sample_size,
                 last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(caller_id) DO UPDATE SET
                    common_emotion = excluded.common_emotion,
                    stress_frequency = excluded.stress_frequency,
                    conflict_risk = excluded.conflict_risk,
                    usually_urgent = excluded.usually_urgent,
                    usually_brief = excluded.usually_brief,
                    confidence_score = excluded.confidence_score,
                    sample_size = sample_size + 1,
                    last_updated = excluded.last_updated
            """, (caller_id, common_emotion, stress_frequency, conflict_risk,
                  usually_urgent, usually_brief, confidence_score, sample_size,
                  datetime.now()))
    
    def get_emotional_pattern(self, caller_id: str) -> Optional[Dict[str, Any]]:
        """Get emotional patterns"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM emotional_patterns WHERE caller_id = ?
            """, (caller_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
    
    # ========================================================================
    # PREFERENCES OPERATIONS
    # ========================================================================
    
    def upsert_preferences(
        self,
        caller_id: str,
        preferences: Dict[str, Optional[bool]],
        confidence_score: float = 0.5
    ):
        """Insert or update caller preferences"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Build dynamic SQL for preferences
            fields = [
                'prefers_quick_calls', 'prefers_detailed_explanation',
                'prefers_callback_morning', 'prefers_callback_evening',
                'prefers_callback_weekend', 'dislikes_repetition',
                'appreciates_confirmation', 'prefers_whatsapp_over_call'
            ]
            
            values = [preferences.get(field) for field in fields]
            values.extend([confidence_score, datetime.now(), caller_id])
            
            placeholders = ', '.join(['?'] * (len(fields) + 2))
            update_clause = ', '.join([f"{f} = excluded.{f}" for f in fields])
            
            cursor.execute(f"""
                INSERT INTO caller_preferences 
                (caller_id, {', '.join(fields)}, confidence_score, last_updated)
                VALUES (?, {placeholders})
                ON CONFLICT(caller_id) DO UPDATE SET
                    {update_clause},
                    confidence_score = excluded.confidence_score,
                    last_updated = excluded.last_updated
            """, [caller_id] + values)
    
    def get_preferences(self, caller_id: str) -> Optional[Dict[str, Any]]:
        """Get caller preferences"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM caller_preferences WHERE caller_id = ?
            """, (caller_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
    
    # ========================================================================
    # CALL HISTORY OPERATIONS
    # ========================================================================
    
    def add_call_record(
        self,
        call_id: str,
        caller_id: str,
        duration_seconds: Optional[int],
        emotion_detected: str,
        urgency: str,
        priority: str,
        purpose: Optional[str],
        message: str,
        confidence_level: str
    ):
        """Add call to history"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO call_history
                (call_id, caller_id, call_timestamp, duration_seconds,
                 emotion_detected, urgency, priority, purpose, message,
                 confidence_level)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (call_id, caller_id, datetime.now(), duration_seconds,
                  emotion_detected, urgency, priority, purpose, message,
                  confidence_level))
    
    def get_caller_history(
        self,
        caller_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get recent call history for a caller"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM call_history 
                WHERE caller_id = ?
                ORDER BY call_timestamp DESC
                LIMIT ?
            """, (caller_id, limit))
            
            return [dict(row) for row in cursor.fetchall()]
    
    # ========================================================================
    # MEMORY CLEANUP & MAINTENANCE
    # ========================================================================
    
    def cleanup_expired_memories(self, inactive_days: int = 90) -> int:
        """
        Delete memories for callers inactive for specified days
        
        Returns:
            Number of callers removed
        """
        expiry_date = datetime.now() - timedelta(days=inactive_days)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Find expired callers
            cursor.execute("""
                SELECT caller_id FROM caller_identity
                WHERE last_seen < ?
            """, (expiry_date,))
            
            expired_callers = [row['caller_id'] for row in cursor.fetchall()]
            
            if expired_callers:
                # Delete (cascade will remove related records)
                placeholders = ','.join(['?'] * len(expired_callers))
                cursor.execute(f"""
                    DELETE FROM caller_identity
                    WHERE caller_id IN ({placeholders})
                """, expired_callers)
            
            return len(expired_callers)
    
    def wipe_caller_data(self, caller_id: str) -> bool:
        """
        Completely remove all data for a specific caller
        User can request this anytime
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM caller_identity WHERE caller_id = ?
            """, (caller_id,))
            
            return cursor.rowcount > 0
    
    # ========================================================================
    # ANALYTICS & STATISTICS
    # ========================================================================
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get memory database statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Total callers
            cursor.execute("SELECT COUNT(*) as count FROM caller_identity")
            total_callers = cursor.fetchone()['count']
            
            # Total calls
            cursor.execute("SELECT COUNT(*) as count FROM call_history")
            total_calls = cursor.fetchone()['count']
            
            # Recent active callers (last 30 days)
            thirty_days_ago = datetime.now() - timedelta(days=30)
            cursor.execute("""
                SELECT COUNT(*) as count FROM caller_identity
                WHERE last_seen > ?
            """, (thirty_days_ago,))
            active_callers = cursor.fetchone()['count']
            
            # Calls by relationship type
            cursor.execute("""
                SELECT rc.relationship_type, COUNT(ch.id) as call_count
                FROM relationship_context rc
                LEFT JOIN call_history ch ON rc.caller_id = ch.caller_id
                GROUP BY rc.relationship_type
            """)
            calls_by_relationship = {
                row['relationship_type']: row['call_count']
                for row in cursor.fetchall()
            }
            
            return {
                'total_callers': total_callers,
                'total_calls': total_calls,
                'active_callers_30d': active_callers,
                'calls_by_relationship': calls_by_relationship
            }
    
    def get_complete_memory(self, caller_id: str) -> Optional[Dict[str, Any]]:
        """
        Get complete memory profile for a caller
        Combines all tables
        """
        identity = self.get_caller(caller_id)
        if not identity:
            return None
        
        return {
            'identity': identity,
            'relationship': self.get_relationship(caller_id),
            'emotional_pattern': self.get_emotional_pattern(caller_id),
            'preferences': self.get_preferences(caller_id),
            'recent_calls': self.get_caller_history(caller_id, limit=5)
        }


# ============================================================================
# GLOBAL DATABASE INSTANCE
# ============================================================================

memory_db = MemoryDatabase()
