"""
Migration Script: JSON to SQLite
Converts existing JSON caller memory files to SQLite database
"""
import os
import json
from datetime import datetime
from memory_database import memory_db
from caller_memory import (
    RelationshipType, FormalityLevel, StressFrequency, ConflictRisk
)


def migrate_json_to_sqlite(json_dir: str = "./caller_memory"):
    """
    Migrate all JSON memory files to SQLite database
    
    Args:
        json_dir: Directory containing JSON memory files
    """
    if not os.path.exists(json_dir):
        print(f"[Migration] Directory {json_dir} does not exist. Nothing to migrate.")
        return
    
    migrated_count = 0
    error_count = 0
    
    print(f"[Migration] Starting migration from {json_dir}")
    print("=" * 60)
    
    for filename in os.listdir(json_dir):
        if not filename.endswith('.json'):
            continue
        
        filepath = os.path.join(json_dir, filename)
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract caller_id from identity
            caller_id = data['identity']['caller_id']
            identity = data['identity']
            
            print(f"\n[Migration] Processing: {identity.get('name', 'Unknown')} ({caller_id[:8]}...)")
            
            # 1. Create caller identity
            memory_db.create_caller(
                caller_id=caller_id,
                phone_hash=caller_id,  # Already hashed in JSON
                name=identity.get('name'),
                user_consent=identity.get('user_consent', False)
            )
            
            # Update call count and timestamps
            first_seen = datetime.fromisoformat(identity['first_seen'])
            last_seen = datetime.fromisoformat(identity['last_seen'])
            
            with memory_db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE caller_identity
                    SET first_seen = ?,
                        last_seen = ?,
                        call_count = ?
                    WHERE caller_id = ?
                """, (first_seen, last_seen, identity.get('call_count', 1), caller_id))
            
            print(f"  ✓ Migrated identity (calls: {identity.get('call_count', 1)})")
            
            # 2. Migrate relationship context if exists
            if data.get('relationship'):
                rel = data['relationship']
                memory_db.upsert_relationship(
                    caller_id=caller_id,
                    relationship_type=rel['relationship_type'],
                    usual_purpose=rel.get('usual_purpose'),
                    preferred_language=rel.get('preferred_language', 'hi'),
                    formality_level=rel.get('formality_level', 'formal'),
                    confidence_score=rel.get('confidence_score', 0.5)
                )
                print(f"  ✓ Migrated relationship ({rel['relationship_type']})")
            
            # 3. Migrate emotional patterns if exists
            if data.get('emotional_pattern'):
                emo = data['emotional_pattern']
                memory_db.upsert_emotional_pattern(
                    caller_id=caller_id,
                    common_emotion=emo.get('common_emotion', 'neutral'),
                    stress_frequency=emo.get('stress_frequency', 'low'),
                    conflict_risk=emo.get('conflict_risk', 'low'),
                    usually_urgent=emo.get('usually_urgent', False),
                    usually_brief=emo.get('usually_brief', False),
                    confidence_score=emo.get('confidence_score', 0.5),
                    sample_size=emo.get('sample_size', 1)
                )
                print(f"  ✓ Migrated emotional patterns")
            
            # 4. Migrate preferences if exists
            if data.get('preferences'):
                pref = data['preferences']
                
                # Extract preference values
                preferences = {
                    'prefers_quick_calls': pref.get('prefers_quick_calls'),
                    'prefers_detailed_explanation': pref.get('prefers_detailed_explanation'),
                    'prefers_callback_morning': pref.get('prefers_callback_morning'),
                    'prefers_callback_evening': pref.get('prefers_callback_evening'),
                    'prefers_callback_weekend': pref.get('prefers_callback_weekend'),
                    'dislikes_repetition': pref.get('dislikes_repetition'),
                    'appreciates_confirmation': pref.get('appreciates_confirmation'),
                    'prefers_whatsapp_over_call': pref.get('prefers_whatsapp_over_call')
                }
                
                memory_db.upsert_preferences(
                    caller_id=caller_id,
                    preferences=preferences,
                    confidence_score=pref.get('confidence_score', 0.5)
                )
                print(f"  ✓ Migrated preferences")
            
            migrated_count += 1
            print(f"  ✅ Successfully migrated")
            
        except Exception as e:
            error_count += 1
            print(f"  ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print(f"[Migration] Complete!")
    print(f"  ✓ Successfully migrated: {migrated_count}")
    if error_count > 0:
        print(f"  ✗ Errors: {error_count}")
    print("=" * 60)
    
    # Show statistics
    stats = memory_db.get_statistics()
    print(f"\n[Database Statistics]")
    print(f"  Total callers: {stats['total_callers']}")
    print(f"  Total calls: {stats['total_calls']}")
    print(f"  Active (30d): {stats['active_callers_30d']}")


def backup_json_files(json_dir: str = "./caller_memory", backup_dir: str = "./caller_memory_backup"):
    """
    Backup JSON files before migration
    
    Args:
        json_dir: Source directory
        backup_dir: Backup destination
    """
    if not os.path.exists(json_dir):
        return
    
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
    
    import shutil
    
    file_count = 0
    for filename in os.listdir(json_dir):
        if filename.endswith('.json'):
            src = os.path.join(json_dir, filename)
            dst = os.path.join(backup_dir, filename)
            shutil.copy2(src, dst)
            file_count += 1
    
    print(f"[Backup] Backed up {file_count} JSON files to {backup_dir}")


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        RAFAIL Memory Migration: JSON → SQLite                ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Step 1: Backup existing JSON files
    print("\n[Step 1] Backing up JSON files...")
    backup_json_files()
    
    # Step 2: Migrate to SQLite
    print("\n[Step 2] Migrating to SQLite...")
    migrate_json_to_sqlite()
    
    print("\n✅ Migration complete! You can now safely delete JSON files if desired.")
    print("   Backup is saved in ./caller_memory_backup/")
