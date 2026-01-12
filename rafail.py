"""
RAFAIL - Personal Emotional AI Call Manager
Main Application Entry Point
"""
import sys
import os
from typing import Optional

# Fix encoding for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass  # If reconfigure fails, continue anyway

from call_handler import CallHandler
from config import Config
from models import ConversationContext


class RAFAIL:
    """
    RAFAIL - Personal Emotional AI Call Manager
    Main application class for handling calls with emotional intelligence
    """
    
    def __init__(self):
        """Initialize RAFAIL system"""
        print("🤖 Initializing RAFAIL - Personal Emotional AI Call Manager...")
        
        try:
            Config.initialize()
            print(f"✓ Configuration loaded")
            print(f"✓ User: {Config.USER_NAME}")
            print(f"✓ Preferred Language: {Config.USER_PREFERRED_LANGUAGE}")
            print(f"✓ Call logs directory: {Config.CALL_LOGS_DIR}")
            
            self.call_handler = CallHandler()
            self.current_context: Optional[ConversationContext] = None
            
            print("✓ RAFAIL is ready to handle calls!\n")
            
        except ValueError as e:
            print(f"❌ Configuration error: {e}")
            print("\nPlease create a .env file with your Cerebras API key:")
            print("  CEREBRAS_API_KEY=your_api_key_here")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Initialization error: {e}")
            sys.exit(1)
    
    def start_new_call(self, caller_number: Optional[str] = None):
        """
        Start handling a new incoming call
        
        Args:
            caller_number: Phone number of caller (optional)
        """
        print("\n" + "="*60)
        print("📞 INCOMING CALL")
        print("="*60)
        
        # Initialize new call context
        self.current_context = self.call_handler.start_call(caller_number)
        
        # Send greeting
        greeting = self.call_handler.handle_greeting(self.current_context)
        print(f"\n🤖 RAFAIL: {greeting}\n")
    
    def handle_caller_message(self, message: str):
        """
        Process message from caller
        
        Args:
            message: The caller's message
        """
        if not self.current_context:
            print("❌ No active call. Please start a new call first.")
            return
        
        print(f"📱 Caller: {message}")
        
        # Process the message
        result = self.call_handler.handle_user_input(self.current_context, message)
        
        # Display emotion detection if available
        if result.get("emotion"):
            emotion = result["emotion"]
            print(f"   [Emotion detected: {emotion.primary_emotion} (confidence: {emotion.confidence:.2f})]")
        
        # Display response
        response = result.get("response", "")
        print(f"\n🤖 RAFAIL: {response}\n")
        
        # Check if call should end
        if not result.get("should_continue", True):
            print("   [Call ending due to spam/inappropriate content]")
            self.end_current_call()
        
        return result
    
    def end_current_call(self):
        """End the current call and generate summary"""
        if not self.current_context:
            print("❌ No active call to end.")
            return
        
        print("\n" + "-"*60)
        print("📋 Generating Call Summary...")
        print("-"*60)
        
        # End call and get summary
        summary = self.call_handler.end_call(self.current_context)
        
        # Display summary
        print(summary.to_formatted_string())
        
        # Save reference
        call_id = summary.call_id
        
        # Clear current context
        self.current_context = None
        
        print(f"✓ Call summary saved with ID: {call_id}")
        print(f"✓ Full log saved to: {Config.CALL_LOGS_DIR}/call_{call_id}_*.json\n")
        
        return summary
    
    def interactive_mode(self):
        """
        Run RAFAIL in interactive mode for testing/demonstration
        """
        print("\n" + "="*60)
        print("🎯 RAFAIL Interactive Mode")
        print("="*60)
        print("Commands:")
        print("  'new' or 'call' - Start a new call")
        print("  'end' - End current call")
        print("  'quit' or 'exit' - Exit the program")
        print("  Any other text - Send as caller message")
        print("="*60 + "\n")
        
        while True:
            try:
                user_input = input(">>> ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['quit', 'exit', 'q']:
                    if self.current_context:
                        print("⚠️  Ending current call before exit...")
                        self.end_current_call()
                    print("\n👋 Thank you for using RAFAIL. Goodbye!")
                    break
                
                elif user_input.lower() in ['new', 'call']:
                    if self.current_context:
                        print("⚠️  There's already an active call. End it first with 'end' command.")
                    else:
                        self.start_new_call()
                
                elif user_input.lower() == 'end':
                    if self.current_context:
                        self.end_current_call()
                    else:
                        print("❌ No active call to end.")
                
                else:
                    # Treat as caller message
                    if not self.current_context:
                        print("⚠️  No active call. Start a new call with 'new' or 'call' command.")
                    else:
                        self.handle_caller_message(user_input)
            
            except KeyboardInterrupt:
                print("\n\n⚠️  Interrupted by user.")
                if self.current_context:
                    print("Ending current call...")
                    self.end_current_call()
                print("👋 Goodbye!")
                break
            
            except Exception as e:
                print(f"❌ Error: {e}")
                print("Please try again or type 'quit' to exit.")


def main():
    """Main entry point for RAFAIL application"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        RAFAIL - Personal Emotional AI Call Manager          ║
║                                                              ║
║        A female emotional AI that handles your calls        ║
║        with grace, empathy, and intelligence                ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Initialize RAFAIL
    rafail = RAFAIL()
    
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == '--help' or sys.argv[1] == '-h':
            print("""
Usage:
  python rafail.py              Run in interactive mode
  python rafail.py --help       Show this help message
  python rafail.py --version    Show version information
            """)
            return
        
        elif sys.argv[1] == '--version' or sys.argv[1] == '-v':
            print("RAFAIL v1.0.0")
            print("Personal Emotional AI Call Manager")
            return
    
    # Run in interactive mode
    rafail.interactive_mode()


if __name__ == "__main__":
    main()
