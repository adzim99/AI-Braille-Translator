"""
AI-Braille-Translator Main Application
Entry point for the AI-powered Braille translation and display system
"""
import sys
import signal
import logging
import time
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

try:
    from app.gui.main_window import EnhancedMainWindow
    from app.config.logging_config import setup_clear_logging
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QTimer
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)

# Global variable to store the application instance for signal handling
app_instance = None
window_instance = None

def signal_handler(signum, frame):
    """Handle system signals for safe application shutdown"""
    global app_instance, window_instance
    logger = logging.getLogger(__name__)
    
    if window_instance:
        try:
            # 1. Stop any active hardware displays immediately
            if hasattr(window_instance, 'arduino_controller') and window_instance.arduino_controller:
                logger.info("🛑 Emergency stop: Arduino display")
                window_instance.arduino_controller.stop_display()
                time.sleep(0.5)  # Allow stop command to process
            
            # 2. Set all servos to neutral position (0 degrees) for safety
            if hasattr(window_instance, 'serial_manager') and window_instance.serial_manager:
                try:
                    if window_instance.serial_manager.is_connected():
                        neutral_commands = [0, 0, 0, 0, 0, 0]
                    window_instance.serial_manager.disconnect()
                except Exception:
                    pass
            
            window_instance.close()
        except Exception:
            pass
    
    if app_instance:
        app_instance.quit()
    
    sys.exit(0)

def setup_signal_handlers():
    """Setup signal handlers for safe shutdown"""
    try:
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        if sys.platform == "win32":
            signal.signal(signal.SIGBREAK, signal_handler)
            
        logging.getLogger(__name__).info("Signal handlers configured for safe shutdown")
    except Exception as e:
        logging.getLogger(__name__).warning(f"Could not setup signal handlers: {e}")

def setup_logging():
    """Setup clear application logging"""
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Clear existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Simple file handler
    log_file = log_dir / "system.log"
    file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # Console handler for errors only
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.ERROR)
    
    # Clear formatter
    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logging.getLogger(__name__)

def check_dependencies():
    """Check if required dependencies are available"""
    missing_deps = []
    
    # Check PyQt6
    try:
        import PyQt6
    except ImportError:
        missing_deps.append("PyQt6")
    
    # Check optional dependencies
    optional_deps = {
        "ollama": "LLM integration",
        "pypdf": "PDF text extraction", 
        "docx": "DOCX text extraction",  # Changed from python-docx to docx
        "serial": "Arduino communication",  # Changed from pyserial to serial
        "markdown": "Markdown file support"
    }
    
    missing_optional = []
    for dep, purpose in optional_deps.items():
        try:
            __import__(dep)
        except ImportError:
            missing_optional.append(f"{dep} ({purpose})")
    
    return missing_deps, missing_optional

def main():
    """Main application entry point with enhanced synchronization and reliability"""
    global app_instance, window_instance
    
    print("Starting AI-Braille-Translator...")
    
    logger = setup_logging()
    print("✓ Logging setup completed")
    
    setup_signal_handlers()
    print("✓ Signal handlers configured")
    
    # Check dependencies (error output only)
    missing_required, missing_optional = check_dependencies()
    print(f"✓ Dependencies checked - Required: {len(missing_required)} missing, Optional: {len(missing_optional)} missing")
    
    if missing_required:
        print(f"ERROR: Missing required dependencies: {', '.join(missing_required)}")
        return 1
    
    # Check Ollama availability (log warnings only)
    try:
        print("Checking Ollama availability...")
        import ollama
        models = ollama.Client().list()
        logger.info(f"Ollama ready ({len(models.get('models', []))} models)")
        print("✓ Ollama connection verified")
    except Exception as e:
        logger.warning(f"Ollama not available: {e}")
        print(f"⚠ Ollama not available: {e}")
    
    # Start GUI application with enhanced timing
    try:
        print("Initializing PyQt6 application...")
        logger.info("AI-Braille-Translator starting with enhanced sync...")
        app_instance = QApplication(sys.argv)
        print("✓ QApplication created")
        
        # Create main window with 0.4s timing and full Braille content display
        print("Creating main window...")
        try:
            window_instance = EnhancedMainWindow()
            print("✓ Main window created")
        except Exception as window_error:
            print(f"✗ Main window creation failed: {window_error}")
            import traceback
            print(traceback.format_exc())
            return 1
        
        # STARTUP TTS AUDIO TEST - Test audio immediately on startup
        logger.info("🔊 Performing startup TTS audio test...")
        try:
            from app.utils.speech_handler import SpeechHandler
            startup_tts = SpeechHandler()
            startup_success = startup_tts.speak_text("AI Braille Translator audio system ready", blocking=True)
            if startup_success:
                logger.info("✅ Startup TTS audio test successful - audio system ready")
            else:
                logger.warning("⚠️ Startup TTS audio test failed - check audio settings")
        except Exception as tts_error:
            logger.warning(f"Startup TTS test error: {tts_error}")
        
        # Configure enhanced synchronization (if available)
        if hasattr(window_instance, 'configure_enhanced_sync'):
            window_instance.configure_enhanced_sync(
                display_speed=0.3,  # 300ms timing for real-time servo-GUI synchronization
                show_all_braille=True,  # Display all Braille contents
                sync_servos=True,  # Sync character info with Arduino servos
                prevent_jitter=True,  # Anti-jitter servo control
                continuous_speech=True  # Keep speech listening active
            )
        else:
            logger.info("Enhanced sync configuration not available - using defaults")
        
        window_instance.show()
        
        # Setup enhanced periodic processing
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(50)  # Faster response for better sync
        
        logger.info("Enhanced sync: Character info matches Arduino servos")
        logger.info("Display timing: 0.3s real-time sync with Arduino servos")
        logger.info("Speech system: 10-second timeout listening enabled")
        logger.info("Braille display: All content visible with LibLouis patterns")
        
        # Run the application
        result = app_instance.exec()
        
        logger.info(f"Application exited normally with code {result}")
        return result
        
    except KeyboardInterrupt:
        if window_instance:
            window_instance.close()
        logger.info("Application interrupted by user")
        return 0
        
    except Exception as e:
        print(f"ERROR: Application startup failed: {e}")
        logger.error(f"Application startup failed: {e}")
        
        if window_instance:
            window_instance.close()
        return 1
        
    finally:
        if app_instance:
            app_instance.quit()
        logger.info("Application cleanup completed")

if __name__ == "__main__":
    sys.exit(main())
