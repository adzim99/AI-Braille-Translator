"""
Enhanced Main Window GUI Module
Redesigned PyQt6-based interface with improved layout and functionality
"""
import sys
import logging
import time
from pathlib import Path
from typing import Dict, Any

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QGridLayout, QLabel, QPushButton, QTextEdit, QPlainTextEdit, QLineEdit, QFileDialog,
        QMessageBox, QProgressBar, QTabWidget, QGroupBox, QComboBox,
        QSplitter, QFrame, QScrollArea, QStatusBar, QMenuBar, QMenu
    )
    from PyQt6.QtCore import QThread, pyqtSignal, Qt, QTimer, QSizeF
    from PyQt6.QtGui import QFont, QTextOption, QAction, QPalette, QColor
except ImportError:
    print("PyQt6 not available. Install with: pip install PyQt6")
    sys.exit(1)

# Import our modules
from ..utils.text_extractor import TextExtractor
from ..utils.speech_handler import SpeechHandler
from ..ai_core.llm_handler import LLMHandler
from ..ai_core.braille_mapper import BrailleMapper
from ..hardware_com.serial_manager import OptimizedSerialManager
from ..hardware_com.arduino_controller import ArduinoAutoResetController
from ..config.logging_config import ClearFilter, ClearFileHandler

# Import Braille verifier
try:
    from ..utils.braille_verifier import BrailleVerifier
except ImportError:
    BrailleVerifier = None

class WorkerThread(QThread):
    """Background worker thread for long-running operations"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    
    def __init__(self, operation: str, *args, **kwargs):
        super().__init__()
        self.operation = operation
        self.args = args
        self.kwargs = kwargs
        self.text_extractor = TextExtractor()
        self.llm_handler = None
        self.braille_mapper = BrailleMapper()
    
    def run(self):
        try:
            if self.operation == "extract_text":
                self._extract_text()
            elif self.operation == "generate_summary":
                self._generate_summary()
            elif self.operation == "translate_braille":
                self._translate_braille()
            elif self.operation == "answer_question":
                self._answer_question()
            elif self.operation == "convert_answer_to_braille":
                self._convert_answer_to_braille()
        except Exception as e:
            self.error.emit(str(e))
    
    def _extract_text(self):
        file_path = self.args[0]
        self.progress.emit("Extracting text from file...")
        result = self.text_extractor.extract_text(file_path)
        self.finished.emit({"type": "extract", "data": result})
    
    def _generate_summary(self):
        text = self.args[0]
        self.progress.emit("Connecting to LLM...")
        
        if not self.llm_handler:
            self.llm_handler = LLMHandler()
        
        self.progress.emit("Generating summary...")
        summary = self.llm_handler.generate_summary(text)
        self.finished.emit({"type": "summary", "data": summary})
    
    def _translate_braille(self):
        text = self.args[0]
        self.progress.emit("Translating to Braille...")
        
        try:
            # Use BrailleMapper directly for pure Braille translation (no LLM)
            braille_text = self.braille_mapper.translate_to_braille(text)
            
            # Validate that result contains only Braille Unicode and spaces
            if braille_text and self._is_pure_braille(braille_text):
                self.finished.emit({"type": "braille", "data": braille_text})
            else:
                self.logger.error("Translation produced mixed text/braille - using fallback")
                # Force pure braille fallback
                braille_text = self.braille_mapper._safe_char_by_char_translation(text)
                self.finished.emit({"type": "braille", "data": braille_text})
                
        except Exception as e:
            self.logger.error(f"Braille translation failed: {e}")
            self.error.emit(f"Braille translation failed: {str(e)}")
    
    def _is_pure_braille(self, text: str) -> bool:
        """Validate that text contains only Braille Unicode characters and spaces"""
        if not text:
            return False
        
        # Braille Unicode range: U+2800-U+28FF
        for char in text:
            if char == ' ':  # Allow spaces
                continue
            code_point = ord(char)
            if not (0x2800 <= code_point <= 0x28FF):
                self.logger.warning(f"Non-Braille character detected: '{char}' (U+{code_point:04X})")
                return False
        return True
    
    def _answer_question(self):
        question, context = self.args[0], self.args[1]
        self.progress.emit("Processing question...")
        
        if not self.llm_handler:
            self.llm_handler = LLMHandler()
        
        answer = self.llm_handler.answer_question(question, context)
        self.finished.emit({"type": "answer", "data": answer})
    
    def _convert_answer_to_braille(self):
        answer_text = self.args[0]
        self.progress.emit("Converting answer to UEB Grade 2 Braille...")
        
        # Log the conversion process
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"🔄 Converting answer to Braille: '{answer_text[:50]}...'")
        
        try:
            # Use BrailleMapper directly for pure Braille translation (no LLM)
            braille_answer = self.braille_mapper.translate_to_braille(answer_text)
            
            # Validate that result contains only Braille Unicode and spaces
            if braille_answer and self._is_pure_braille(braille_answer):
                logger.info(f"✓ Answer Braille conversion complete: {len(braille_answer)} characters")
                self.finished.emit({"type": "answer_braille", "data": braille_answer})
            else:
                logger.error("Answer translation produced mixed text/braille - using fallback")
                # Force pure braille fallback
                braille_answer = self.braille_mapper._safe_char_by_char_translation(answer_text)
                logger.info(f"✓ Fallback answer Braille conversion: {len(braille_answer)} characters")
                self.finished.emit({"type": "answer_braille", "data": braille_answer})
                
        except Exception as e:
            logger.error(f"Answer Braille translation failed: {e}")
            self.error.emit(f"Answer Braille translation failed: {str(e)}")

class EnhancedMainWindow(QMainWindow):
    """Enhanced Main application window with improved layout"""
    
    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger(__name__)
        
        # Apply 500-line log limitation for maintenance
        try:
            ClearFileHandler("logs/ai_braille_translator.log", 500)
            ClearFileHandler("logs/hardware_test.log", 500)
            ClearFileHandler("logs/software_test.log", 500)
        except Exception as e:
            self.logger.warning(f"Log file limitation failed: {e}")
        
        # Initialize components
        self.text_extractor = TextExtractor()
        self.braille_mapper = BrailleMapper()
        # Set up component variables
        self.serial_manager = None
        self.arduino_controller = None  # New auto-reset controller
        self.llm_handler = None
        self.speech_handler = None  # Speech-to-text and text-to-speech
        
        # Initialize Braille verifier
        self.braille_verifier = None
        if BrailleVerifier:
            try:
                self.braille_verifier = BrailleVerifier()
                self.logger.info("Braille verifier initialized in main window")
            except Exception as e:
                self.logger.warning(f"Could not initialize Braille verifier: {e}")
        else:
            self.logger.warning("Braille verifier not available")
            
        # Session tracking for one-time warnings
        self._hardware_warning_logged = False
        self._speech_warning_logged = False
            
        print("Setting up document variables...")
        self.current_document = None
        self.current_summary = None
        self.current_braille = None
        self.current_answer = None
        self.current_answer_braille = None
        self.last_question = ""
        self.latest_output = ""  # Track latest output for TTS
        
        # Hardware display state (simplified) with enhanced coordination
        self.is_displaying = False
        
        # SYNCHRONIZED TIMING CONSTANTS (OPTIMIZED - Based on jitter-free servo testing)
        # UPDATED TIMING: Match new Arduino optimized servo movement (250ms total)
        # Hardware timing: Arduino servos now use sequential movement (6 servos × 25ms + 180ms settle = 330ms)
        # SYNCHRONIZED timing: Must match Arduino exactly at 280ms intervals for jitter-free operation
        self.OPTIMAL_SERVO_WAIT_MS = 280            # OPTIMIZED: Exact Arduino timing for jitter prevention
        self.CHARACTER_INFO_DELAY_MS = 500          # GUI updates EXACTLY with Arduino (no delay)
        self.SERVO_COORDINATION_TIMEOUT = 1000      # 1s timeout for coordination
        self.is_speaking = False                    # Track TTS state
        self.speech_paused = False                  # Track TTS pause state
        
        # Setup timers
        # SYNCHRONIZATION SOLUTION:
        # Updated to match new Arduino sequential servo timing (300ms)
        
        # Countdown timer for 3-second delay
        self.countdown_timer = QTimer()
        self.countdown_timer.timeout.connect(self._countdown_tick)
        self.countdown_value = 0
        self.pending_speech_text = ""
        self.pending_braille_text = ""
        self.pending_output_type = ""
        
        # Character info update timer (SYNCHRONIZED - Exact 280ms to match optimized servo timing)
        # This timer MUST match Arduino servo timing exactly for synchronous display
        # Updated for sequential servo movement optimization with jitter prevention
        self.char_info_timer = QTimer()
        self.char_info_timer.timeout.connect(self._timer_update_character_info)
        self.char_info_index = 0
        
        # Set timer interval to match Arduino timing exactly at 280ms for jitter-free operation
        self.char_info_timer.setInterval(280)  # OPTIMIZED: 280ms exactly matching Arduino jitter-free timing
        
        # COMPREHENSIVE TIMING SYNCHRONIZATION FIX
        # Physical Hardware Constraints Analysis:
        # - SG90 servo movement: 0° to 90° takes ~150ms
        # - Serial transmission: ~20-50ms latency  
        # - Arduino processing: ~10ms per command
        # - Total hardware delay per pattern: ~180-240ms
        
        # SOFTWARE SYNCHRONIZATION STRATEGY:
        # Arduino starts first (hardware needs head start due to physical constraints)
        # Character info starts AFTER Arduino with calculated delay to stay synchronized
        
        self.SERVO_MOVEMENT_TIME = 120      # Physical servo movement time (ms) - staggered pairs
        self.SERIAL_LATENCY = 35            # Average serial communication latency
        self.ARDUINO_PROCESSING_TIME = 15   # Arduino command processing time
        self.HARDWARE_TOTAL_DELAY = self.SERVO_MOVEMENT_TIME + self.SERIAL_LATENCY + self.ARDUINO_PROCESSING_TIME
        
        # SYNCHRONIZED TIMING CONSTANTS (Perfect 280ms Arduino-GUI jitter-free sync)
        self.ARDUINO_SERVO_INTERVAL = 280              # Arduino timing exactly optimized for jitter prevention
        self.CHARACTER_INFO_DELAY_START = 80             # GUI starts with minimal delay for real-time sync
        self.CHARACTER_INFO_INTERVAL = 280             # Same 280ms interval as Arduino (jitter-free sync)
        self.PATTERN_COMPLETION_BUFFER = 40             # Buffer for pattern completion sync
        
        # ENHANCED COORDINATION FLAGS
        self.arduino_started = False
        self.character_info_sync_enabled = True
        self.pattern_sync_index = 0                     # Track synchronized pattern index
        
        # Worker thread
        self.worker_thread = None
        
        # Initialize UI
        self.init_ui()
        
        # Apply light theme
        self.apply_light_theme()  # Apply LIGHT theme ONLY
        
        # Setup placeholder visibility
        self.force_placeholder_visibility()  # Force placeholder text to be visible
        
        # Setup connections
        self.setup_connections()
        
        # Auto-initialize LLM and Arduino in background
        try:
            self.auto_initialize()
        except Exception as e:
            self.logger.warning(f"Auto-initialization failed: {e}")
            # Continue with initialization even if auto_initialize fails
    
    def auto_initialize(self):
        """Auto-initialize LLM and Arduino connections with enhanced error handling"""
        
        try:
            # Reduce log spam before initialization
            ClearFilter()
        except Exception as e:
            self.logger.warning(f"reduce_log_spam failed: {e}")
        
        # Initialize LLM handler
        try:
            self.llm_handler = LLMHandler()
            # Get the actual model name and info from LLM handler
            model_info = getattr(self.llm_handler, 'current_model_display', 'gemma3:latest')
            self.model_info_label.setText(f"🤖 LLM: Connected to {model_info} • Braille: UEB Grade 2 • Status: Ready")
            self.update_status(f"LLM Connected ({model_info})", "success")
        except Exception as e:
            self.logger.warning(f"LLM initialization failed: {e}")
            self.model_info_label.setText("🤖 LLM: Not connected • Braille: UEB Grade 2 • Status: Offline")
            self.update_status("LLM Connection Failed", "warning")
        
        # Initialize Arduino connection with auto-reset controller
        try:
            # Use OptimizedSerialManager for all Arduino communication
            self.serial_manager = OptimizedSerialManager()
            
            # Initialize Arduino auto-reset controller with optimized serial manager
            self.arduino_controller = ArduinoAutoResetController(self.serial_manager, self.braille_mapper)
            
            # Connect Arduino controller signals
            self.arduino_controller.status_changed.connect(self.update_hardware_status)
            self.arduino_controller.display_started.connect(self.on_display_started)
            self.arduino_controller.display_stopped.connect(self.on_display_stopped)
            self.arduino_controller.pattern_displayed.connect(self.on_pattern_displayed_realtime)  # NEW: Real-time sync
            
            # Try to auto-connect to Arduino using optimized serial manager
            arduino_port = self.serial_manager.find_arduino_port()
            
            # Disable auto-connection for now to ensure main.py runs successfully
            # Arduino can be connected manually via menu
            self.logger.info("Arduino auto-connection disabled - connect manually via menu")
            self._update_connection_menu_state(False)
                
        except Exception as e:
            self.logger.warning(f"Arduino initialization failed: {e}")
        
        # Initialize speech handler for accessibility (immediate)
        try:
            # Initialize speech handler immediately for TTS functionality
            self.speech_handler = SpeechHandler()
            if self.speech_handler.is_engine_available():
                self.speech_handler.speech_recognized.connect(self.on_speech_recognized)
                self.speech_handler.speech_error.connect(self.on_speech_error)
                self.speech_handler.speech_status.connect(self.on_speech_status)
                self.speech_handler.tts_finished.connect(self.on_tts_finished)
                
                # Enable speech button after successful initialization
                self.speech_button.setEnabled(True)
                self.speech_button.setText("🎤 Speak")
                
                self.update_status("Speech features enabled", "success")
                self.logger.info("Speech handler initialized successfully")
            else:
                self.logger.warning("Speech functionality not available")
                self.update_status("Speech features unavailable", "warning")
        except Exception as e:
            self.logger.error(f"Speech handler initialization failed: {e}")
            self.update_status("Speech initialization failed", "warning")
            # Still create a fallback speech handler
            try:
                self.speech_handler = SpeechHandler()
            except:
                self.speech_handler = None
        
        # Initialize display components
        try:
            if not hasattr(self, 'display_manager'):
                self.display_manager = None
        except Exception as e:
            self.logger.warning(f"Display manager initialization failed: {e}")
    
    def handle_tts_request(self, text: str, text_type: str = "text"):
        """Handle TTS requests with enhanced reliability"""
        if not self.speech_handler:
            self.logger.warning("Speech handler not initialized")
            return False
        
        try:
            self.logger.info(f"🔊 GUI TTS Request: {text_type}")
            
            # Use the specialized GUI TTS method
            if hasattr(self.speech_handler, 'speak_for_gui'):
                success = self.speech_handler.speak_for_gui(text, text_type)
            else:
                # Fallback to regular TTS with fresh initialization
                success = self.speech_handler.speak_text(text, blocking=True)
            
            if success:
                self.logger.info(f"✅ TTS successful for {text_type}")
            else:
                self.logger.error(f"❌ TTS failed for {text_type}")
                
            return success
            
        except Exception as e:
            self.logger.error(f"TTS request handler failed: {e}")
            return False

    def closeEvent(self, event):
        """Handle application close event with COMPREHENSIVE SAFE SHUTDOWN"""
        try:
            self.logger.info("Application closing - performing comprehensive safe shutdown...")
            
            # 0. Stop any active speech output immediately
            if hasattr(self, 'speech_handler') and self.speech_handler:
                self.logger.info("🔇 Stopping speech output for safe shutdown")
                self.speech_handler.stop_speech()
            
            # 1. Stop any active hardware displays immediately
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                self.logger.info("🛑 Stopping Arduino display for safe shutdown")
                self.arduino_controller.stop_display()
                time.sleep(0.4)  # Allow stop command to process
            
            # 2. Set all servos to neutral position (0 degrees) for hardware safety
            if hasattr(self, 'serial_manager') and self.serial_manager:
                try:
                    if self.serial_manager.is_connected():
                        self.logger.info("🔧 Setting servos to neutral position for shutdown")
                        # Send neutral command to all servos
                        neutral_commands = [0, 0, 0, 0, 0, 0]  # All servos to 0 degrees
                        if hasattr(self, 'arduino_controller') and self.arduino_controller:
                            packet = self.arduino_controller._create_servo_packet(neutral_commands)
                            self.serial_manager.send_simple_pattern(packet)
                            time.sleep(0.2)  # Allow servos to move to neutral
                            self.logger.info("✅ Servos set to safe neutral position")
                except Exception as servo_error:
                    self.logger.warning(f"Servo neutralization on shutdown: {servo_error}")
            
            # 3. Stop all timers and background processes
            if hasattr(self, 'char_info_timer'):
                self.char_info_timer.stop()
            if hasattr(self, 'countdown_timer'):
                self.countdown_timer.stop()
            
            # 4. Stop any worker threads safely
            if hasattr(self, 'worker_thread') and self.worker_thread and self.worker_thread.isRunning():
                self.logger.info("🔄 Stopping worker threads")
                self.worker_thread.terminate()
                self.worker_thread.wait(2000)  # Wait max 2 seconds
            
            # 5. Safely disconnect serial communication
            if hasattr(self, 'serial_manager') and self.serial_manager and self.serial_manager.is_connected():
                self.logger.info("🔌 Disconnecting serial communication safely")
                self.serial_manager.disconnect()
                self.logger.info("✅ Serial communication disconnected")
            
            # 6. Reset application state
            self.is_displaying = False
            
            self.logger.info("✅ Comprehensive safe shutdown completed - all hardware secured")
            
        except Exception as e:
            self.logger.error(f"Error during safe shutdown: {e}")
            
        finally:
            # Always accept close event after safe shutdown
            event.accept()
    
    def init_ui(self):
        """Initialize comprehensive UI with consistent styling and optimal layout"""
        self.setWindowTitle("AI-Braille-Translator - Speech & UEB Edition")
        self.setGeometry(100, 100, 1200, 700)  # Compact window size
        self.setMinimumSize(800, 600)  # Minimum resizable size
        
        # Set unified application font family
        app_font = QFont("Segoe UI", 9)  # Smaller font for compact design
        self.setFont(app_font)
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main layout with minimal margins
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(2, 2, 2, 2)  # Very minimal margins
        main_layout.setSpacing(2)  # Very minimal spacing
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        # Left panel - Document operations (fit to content)
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Results and interactions (expandable)
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # Set splitter proportions for optimal Braille display
        # This will automatically adjust based on window size
        splitter.setStretchFactor(0, 1)  # Left panel - less stretch
        splitter.setStretchFactor(1, 3)  # Right panel - MORE stretch for Braille
        splitter.setSizes([350, 850])  # Initial sizing optimized for Braille visibility
        
        # Create menu bar
        self.create_menu_bar()
        
        # Setup status bar before applying styling
        self.setup_status_bar()
        
        # Apply unified styling
        self.apply_consistent_styling()
    
    def create_left_panel(self) -> QWidget:
        """Create optimized left panel with document upload, enlarged file info, text display, processing, and hardware control"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(2, 2, 2, 2)  # Very minimal margins
        layout.setSpacing(2)  # Very minimal spacing
        
        # Document Upload Section (Compact)
        upload_group = QGroupBox("Document Upload")
        upload_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        upload_layout = QVBoxLayout(upload_group)
        upload_layout.setContentsMargins(4, 4, 4, 4)
        
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("📄 Select your document file (PDF, DOCX, TXT, MD) - Click Browse")
        self.file_path_edit.setReadOnly(True)
        self.file_path_edit.setFont(QFont("Segoe UI", 10))
        self.file_path_edit.setFixedHeight(30)
        # Force placeholder text visibility
        self.file_path_edit.setStyleSheet("QLineEdit { background-color: #f8f8f8; color: #000000; } QLineEdit::placeholder { color: #666666; }")
        
        self.browse_button = QPushButton("Browse Files")
        self.browse_button.clicked.connect(self.browse_file)
        self.browse_button.setFont(QFont("Segoe UI", 10))
        self.browse_button.setFixedHeight(30)
        
        file_info_layout = QHBoxLayout()
        file_info_layout.addWidget(self.file_path_edit)
        file_info_layout.addWidget(self.browse_button)
        upload_layout.addLayout(file_info_layout)
        
        layout.addWidget(upload_group, 0)  # No stretch - Fixed size
        
        # File Information (ENLARGED - no more scrolling needed)
        file_info_group = QGroupBox("File Information")
        file_info_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        file_info_layout = QVBoxLayout(file_info_group)
        file_info_layout.setContentsMargins(4, 4, 4, 4)
        
        self.file_info_text = QTextEdit()
        self.file_info_text.setObjectName("file_info_display")  # Ensure proper styling
        self.file_info_text.setMinimumHeight(50)
        self.file_info_text.setMaximumHeight(100)
        self.file_info_text.setPlaceholderText("📊 File details will appear here (size, type, word count)...")
        self.file_info_text.setReadOnly(True)
        self.file_info_text.setFont(QFont("Segoe UI", 9))  # Smaller font for compact display
        self.file_info_text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)  # No scrollbars needed
        file_info_layout.addWidget(self.file_info_text)
        
        layout.addWidget(file_info_group, 0)  # No stretch - Fixed small size
        
        # Document Text Section (Optimized size)
        doc_text_group = QGroupBox("Document Text")
        doc_text_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        doc_text_layout = QVBoxLayout(doc_text_group)
        doc_text_layout.setContentsMargins(4, 4, 4, 4)
        
        self.doc_text_edit = QTextEdit()
        self.doc_text_edit.setObjectName("document_display")  # Ensure proper styling
        self.doc_text_edit.setMinimumHeight(250)  # INCREASED for more space
        # Removed maximum height for dynamic scaling
        self.doc_text_edit.setPlaceholderText("📖 Document content will be shown here after file processing...")
        self.doc_text_edit.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.doc_text_edit.setReadOnly(True)
        self.doc_text_edit.setFont(QFont("Segoe UI", 10))
        doc_text_layout.addWidget(self.doc_text_edit)
        
        layout.addWidget(doc_text_group, 4)  # INCREASED STRETCH FACTOR 4 - Much more space for document text
        
        # AI Processing Section (Simplified - Status moved to bottom)
        processing_group = QGroupBox("AI Processing & Model Information")
        processing_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        processing_layout = QVBoxLayout(processing_group)
        processing_layout.setContentsMargins(4, 4, 4, 4)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(4)  # Smaller height
        self.progress_bar.setTextVisible(False)  # Hide text
        processing_layout.addWidget(self.progress_bar)
        
        # Model information display only (status moved to status bar)
        self.model_info_label = QLabel("🤖 LLM: Not connected • Braille: UEB Grade 2")
        self.model_info_label.setWordWrap(True)
        self.model_info_label.setFixedHeight(40)  # Slightly taller for more info
        self.model_info_label.setFont(QFont("Segoe UI", 9))
        self.model_info_label.setStyleSheet("color: #0078d4; font-weight: bold; padding: 4px;")
        processing_layout.addWidget(self.model_info_label)
        
        layout.addWidget(processing_group, 0)  # No stretch - Fixed size
        
        # Speech and Display Control Section (Unified controls)
        hardware_group = QGroupBox("Speech and Display Control")
        hardware_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        hardware_layout = QVBoxLayout(hardware_group)
        hardware_layout.setContentsMargins(4, 4, 4, 4)
        
        # Port selection
        port_layout = QHBoxLayout()
        port_label = QLabel("COM Port:")
        port_label.setFont(QFont("Segoe UI", 10))
        port_layout.addWidget(port_label)
        
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(120)
        self.port_combo.setFixedHeight(30)
        self.port_combo.setFont(QFont("Segoe UI", 10))
        port_layout.addWidget(self.port_combo)
        
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_ports)
        self.refresh_button.setFixedHeight(30)
        self.refresh_button.setFixedWidth(70)
        self.refresh_button.setFont(QFont("Segoe UI", 10))
        port_layout.addWidget(self.refresh_button)
        hardware_layout.addLayout(port_layout)
        
        # Unified control buttons for Speech + Display
        button_layout = QVBoxLayout()
        
        # Primary control buttons
        primary_layout = QHBoxLayout()
        
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.start_speech_and_display)
        self.play_button.setEnabled(False)
        self.play_button.setFixedHeight(35)
        self.play_button.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.play_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-weight: bold;
                border: 2px solid #1e7e34;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:disabled {
                background-color: #6c757d;
                border-color: #5a6268;
            }
        """)
        primary_layout.addWidget(self.play_button)
        
        # EMERGENCY STOP BUTTON - Immediate termination of all operations
        
        self.stop_button = QPushButton("🛑 EMERGENCY STOP")
        self.stop_button.clicked.connect(self.emergency_stop_all_operations)
        self.stop_button.setEnabled(True)  # Always available for emergency use
        self.stop_button.setFixedHeight(40)  # Larger for emergency access
        self.stop_button.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                font-weight: bold;
                border: 3px solid #bd2130;
                border-radius: 6px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #c82333;
                border-color: #a71e2a;
            }
            QPushButton:pressed {
                background-color: #a71e2a;
                border-color: #8b1a1d;
            }
            QPushButton:disabled {
                background-color: #6c757d;
                border-color: #5a6268;
            }
        """)
        primary_layout.addWidget(self.stop_button)
        
        button_layout.addLayout(primary_layout)
        hardware_layout.addLayout(button_layout)
        
        layout.addWidget(hardware_group, 0)  # No stretch - Fixed size
        
        return panel
    
    def create_right_panel(self) -> QWidget:
        """Create optimized right panel with enlarged sections that fit the whole window"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(2, 2, 2, 2)  # Very minimal margins
        layout.setSpacing(2)  # Very minimal spacing
        
        # Summary Section (ENLARGED)
        summary_group = QGroupBox("AI-Generated Summary")
        summary_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        summary_layout = QVBoxLayout(summary_group)
        summary_layout.setContentsMargins(4, 4, 4, 4)
        
        self.summary_text_edit = QTextEdit()
        self.summary_text_edit.setObjectName("summary_display")  # Ensure proper styling
        self.summary_text_edit.setMinimumHeight(100)  # Minimum height for functionality
        # Removed maximum height for dynamic scaling
        self.summary_text_edit.setPlaceholderText("📝 AI summary will be shown here (under 75 words)...")
        self.summary_text_edit.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.summary_text_edit.setReadOnly(True)
        self.summary_text_edit.setFont(QFont("Segoe UI", 10))
        summary_layout.addWidget(self.summary_text_edit)
        
        layout.addWidget(summary_group, 2)  # STRETCH FACTOR 2 - Dynamic scaling
        
        # Braille Unicode Section (Dynamic with Proper Word Wrapping)
        braille_group = QGroupBox("Braille Unicode Translation")
        braille_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        braille_layout = QVBoxLayout(braille_group)
        braille_layout.setContentsMargins(4, 4, 4, 4)
        
        # ENHANCED Braille text widget with FIXED word wrapping and scrolling
        self.braille_text_edit = QTextEdit()
        self.braille_text_edit.setObjectName("braille_display")
        self.braille_text_edit.setMinimumHeight(200)  # Increased height
        self.braille_text_edit.setMaximumHeight(400)  # Allow growth but with limit
        self.braille_text_edit.setPlaceholderText("⠃⠗⠁⠊⠇⠇⠑ Braille Unicode will display here...")
        
        # FIXED word wrapping configuration for responsive text display
        self.braille_text_edit.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.braille_text_edit.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.braille_text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.braille_text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.braille_text_edit.setReadOnly(True)
        self.braille_text_edit.setFont(QFont("Segoe UI", 12))  # Slightly smaller for better fit
        
        # ENHANCED text options for optimal wrapping behavior
        text_option = QTextOption()
        text_option.setWrapMode(QTextOption.WrapMode.WordWrap)
        text_option.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.braille_text_edit.document().setDefaultTextOption(text_option)
        
        # Force immediate word wrapping
        self.braille_text_edit.setAcceptRichText(False)  # Plain text only for consistent wrapping
        
        # Enhanced resize event for proper word wrapping
        original_resize = self.braille_text_edit.resizeEvent
        def enhanced_resize_event(event):
            original_resize(event)
            # Force immediate text width update
            self.braille_text_edit.document().setTextWidth(self.braille_text_edit.width() - 40)
            self.braille_text_edit.updateGeometry()
            
        self.braille_text_edit.resizeEvent = enhanced_resize_event
        
        braille_layout.addWidget(self.braille_text_edit)
        
        layout.addWidget(braille_group, 4)  # MAXIMUM STRETCH FACTOR 4 - Maximum space for Braille
        
        # Q&A Section (ENLARGED)
        qa_group = QGroupBox("Ask Questions About Document")
        qa_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        qa_layout = QVBoxLayout(qa_group)
        qa_layout.setContentsMargins(4, 4, 4, 4)
        
        # Question input section
        question_input_layout = QHBoxLayout()
        self.question_edit = QLineEdit()
        self.question_edit.setPlaceholderText("❓ Ask a question about the document content...")
        self.question_edit.setFixedHeight(35)
        self.question_edit.setFont(QFont("Segoe UI", 10))
        
        # Speech-to-text button for accessibility
        self.speech_button = QPushButton("🎤 Speak")
        self.speech_button.clicked.connect(self.start_speech_recognition)
        self.speech_button.setEnabled(False)  # Enabled after speech handler initialization
        self.speech_button.setFixedHeight(35)
        self.speech_button.setFixedWidth(80)
        self.speech_button.setFont(QFont("Segoe UI", 10))
        self.speech_button.setToolTip("Click to ask a question using voice input")
        
        self.ask_button = QPushButton("Ask")
        self.ask_button.clicked.connect(self.ask_question)
        self.ask_button.setEnabled(False)
        self.ask_button.setFixedHeight(35)
        self.ask_button.setFixedWidth(60)
        self.ask_button.setFont(QFont("Segoe UI", 10))
        
        question_input_layout.addWidget(self.question_edit)
        question_input_layout.addWidget(self.speech_button)
        question_input_layout.addWidget(self.ask_button)
        qa_layout.addLayout(question_input_layout)
        
        # Answer display (ENLARGED)
        answer_label = QLabel("Answer:")
        answer_label.setFont(QFont("Segoe UI", 10))
        qa_layout.addWidget(answer_label)
        
        self.answer_text_edit = QTextEdit()
        self.answer_text_edit.setObjectName("answer_display")  # Ensure proper styling
        self.answer_text_edit.setMinimumHeight(100)  # Minimum height for functionality
        # Removed maximum height for dynamic scaling
        self.answer_text_edit.setPlaceholderText("💬 AI answers will be shown here (under 60 words)...")
        self.answer_text_edit.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.answer_text_edit.setReadOnly(True)
        self.answer_text_edit.setFont(QFont("Segoe UI", 10))
        qa_layout.addWidget(self.answer_text_edit)
        
        layout.addWidget(qa_group, 1)  # STRETCH FACTOR 1 - Some dynamic scaling
        
        # Character Information Section (ENLARGED - No scrolling needed)
        char_info_group = QGroupBox("Character Information")
        char_info_group.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        char_info_layout = QVBoxLayout(char_info_group)
        char_info_layout.setContentsMargins(4, 4, 4, 4)
        
        # Character display status
        self.current_char_label = QLabel("No character displayed")
        self.current_char_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.current_char_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_char_label.setFixedHeight(30)
        char_info_layout.addWidget(self.current_char_label)
        
        # Detailed character information
        self.braille_info_text = QTextEdit()
        self.braille_info_text.setObjectName("character_info_display")
        self.braille_info_text.setMinimumHeight(80)
        self.braille_info_text.setMaximumHeight(120)
        self.braille_info_text.setPlaceholderText("🔤 Character details and servo status will be shown here...")
        self.braille_info_text.setReadOnly(True)
        self.braille_info_text.setFont(QFont("Courier New", 9))
        self.braille_info_text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.braille_info_text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.braille_info_text.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.braille_info_text.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        char_info_layout.addWidget(self.braille_info_text)
        
        layout.addWidget(char_info_group, 0)  # No stretch - Fixed size
        
        return panel
    
    def create_menu_bar(self):
        """Create application menu bar"""
        menubar = self.menuBar()
        
        # File Menu
        file_menu = menubar.addMenu("File")
        
        open_action = QAction("Open Document", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.browse_file)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Emergency Stop & Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.emergency_exit)
        file_menu.addAction(exit_action)
        
        # Tools Menu
        tools_menu = menubar.addMenu("Tools")
        
        # Arduino Connection Action (single toggle action)
        self.connect_action = QAction("Connect to Arduino", self)
        self.connect_action.triggered.connect(self.toggle_connection)
        tools_menu.addAction(self.connect_action)
        
        tools_menu.addSeparator()
        
        refresh_action = QAction("Refresh Ports", self)
        refresh_action.triggered.connect(self.refresh_ports)
        tools_menu.addAction(refresh_action)
        
        # Help Menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def _update_connection_menu_state(self, is_connected: bool):
        """Update Tools menu based on connection state"""
        if is_connected:
            self.connect_action.setText("Disconnect Arduino")
        else:
            self.connect_action.setText("Connect to Arduino")
    
    def _configure_scrollbars_and_wrapping(self):
        """Configure scrollbar policies and word wrapping"""
        # Hide scrollbars for summary and answer displays
        if hasattr(self, 'summary_text_edit'):
            self.summary_text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.summary_text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        if hasattr(self, 'answer_text_edit'):
            self.answer_text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.answer_text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Hide scrollbars for Braille display
        if hasattr(self, 'braille_text_edit'):
            self.braille_text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.braille_text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        if hasattr(self, 'braille_display'):
            self.braille_display.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.braille_display.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Hide scrollbars for character info display
        if hasattr(self, 'braille_info_text'):
            self.braille_info_text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.braille_info_text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        if hasattr(self, 'character_info_display'):
            self.character_info_display.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.character_info_display.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Keep scrollbars for document text (file info and document display)
        if hasattr(self, 'doc_text_edit'):
            self.doc_text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.doc_text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        if hasattr(self, 'file_info_text'):
            self.file_info_text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.file_info_text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    
    def _configure_word_wrapping(self):
        """Configure word wrapping for all text widgets - Braille display matches summary/answer boxes"""
        # Enable word wrap for all text displays
        text_widgets = [
            'summary_text_edit', 'answer_text_edit', 'braille_text_edit', 
            'braille_display', 'doc_text_edit', 'file_info_text'
        ]
        
        for widget_name in text_widgets:
            if hasattr(self, widget_name):
                widget = getattr(self, widget_name)
                if hasattr(widget, 'setWordWrapMode'):
                    widget.setWordWrapMode(QTextOption.WrapMode.WordWrap)
                elif hasattr(widget, 'setLineWrapMode'):
                    widget.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
    
    def apply_light_theme(self):
        """Apply comprehensive light theme with perfect uniformity and consistent fonts"""
        light_style = """
        /* MASTER LIGHT THEME - COMPLETE UNIFORMITY */
        
        /* Universal base - ALL widgets must inherit light theme */
        * {
            background-color: #ffffff;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            font-weight: normal;
        }
        
        /* Main application window */
        QMainWindow {
            background-color: #ffffff;
            color: #000000;
        }
        
        /* Central widget - enforce light background */
        QWidget {
            background-color: #ffffff;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        /* ALL frame types - no dark backgrounds allowed */
        QFrame, QFrame[frameShape="0"], QFrame[frameShape="1"], QFrame[frameShape="2"] {
            background-color: #ffffff;
            color: #000000;
            border: none;
        }
        
        /* Splitter components */
        QSplitter {
            background-color: #ffffff;
            border: none;
        }
        
        QSplitter::handle {
            background-color: #cccccc;
            width: 4px;
            height: 4px;
            border: 1px solid #999999;
        }
        
        QSplitter::handle:hover {
            background-color: #bbbbbb;
        }
        
        /* SCROLLBARS - Hide for all except document text */
        QScrollArea {
            background-color: #ffffff;
            border: none;
        }
        
        QScrollArea > QWidget {
            background-color: #ffffff;
        }
        
        QScrollArea > QWidget > QWidget {
            background-color: #ffffff;
        }
        
        /* Text edit widgets - consistent styling with VISIBLE placeholders */
        QTextEdit, QPlainTextEdit, QLineEdit {
            background-color: #f8f8f8;
            color: #000000;
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            line-height: 1.4;
            selection-background-color: #0078d4;
            selection-color: #ffffff;
        }
        
        /* FORCE PLACEHOLDER TEXT VISIBILITY - Multiple selectors for compatibility */
        QTextEdit[placeholderText], QPlainTextEdit[placeholderText], QLineEdit[placeholderText] {
            color: #888888;
        }
        
        QTextEdit::placeholder, QPlainTextEdit::placeholder, QLineEdit::placeholder {
            color: #888888 !important;
            font-style: italic;
            opacity: 1 !important;
        }
        
        /* Alternative placeholder styling with highest specificity */
        
        /* PLACEHOLDER TEXT - LIGHTER GRAY for enhanced visibility */
        QTextEdit {
            placeholder-text-color: #888888;
        }
        
        QPlainTextEdit {
            placeholder-text-color: #888888;
        }
        
        QLineEdit {
            placeholder-text-color: #888888;
        }
        
        /* Alternative placeholder styling */
        *::placeholder {
            color: #666666 !important;
            font-style: italic;
            opacity: 1;
        }
        
        /* Remove scrollbars from specific text widgets */
        QTextEdit[objectName="summary_display"],
        QTextEdit[objectName="braille_display"], 
        QTextEdit[objectName="answer_display"],
        QTextEdit[objectName="character_info_display"] {
            background-color: #f8f8f8;
            color: #000000;
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            line-height: 1.4;
            /* Remove scrollbars */
        }
        
        /* Document text keeps scrollbars */
        QTextEdit[objectName="file_info_display"],
        QTextEdit[objectName="document_display"] {
            background-color: #f8f8f8;
            color: #000000;
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            line-height: 1.4;
        }
        
        /* Braille display - ENHANCED SIZING and WORD WRAPPING for complete visibility */
        QTextEdit[objectName="braille_display"], 
        QTextEdit[objectName="braille_text_edit"] {
            background-color: #f8f8f8;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 14pt;  /* LARGER font for better visibility */
            font-weight: normal;
            letter-spacing: 1px;
            line-height: 1.8;  /* INCREASED line height for better readability */
            border: 2px solid #0078d4;  /* HIGHLIGHTED border for Braille section */
            border-radius: 6px;
            padding: 12px;  /* INCREASED padding for better spacing */
            /* PYQT6-COMPATIBLE WORD WRAP: Use only supported CSS properties */
            white-space: pre-wrap;
            /* Minimum height for complete text display */
            min-height: 200px;
        }
        
        /* Plain text edit widgets */
        QPlainTextEdit {
            background-color: #f8f8f8;
            color: #000000;
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            line-height: 1.4;
        }
        
        /* Line edit inputs */
        QLineEdit {
            background-color: #ffffff;
            color: #000000;
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 6px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            selection-background-color: #0078d4;
            selection-color: #ffffff;
        }
        
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
            border-color: #0078d4;
            background-color: #ffffff;
        }
        
        /* Labels - Enhanced visibility but NO BOLD */
        QLabel {
            background-color: #ffffff;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            font-weight: normal;
        }
        
        /* Group boxes - Better contrast but NO BOLD */
        QGroupBox {
            background-color: #f5f5f5;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 11pt;
            font-weight: normal;
            border: 2px solid #cccccc;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 8px;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 6px 0 6px;
            color: #000000;
            background-color: #f5f5f5;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 11pt;
            font-weight: normal;
        }
        
        /* Buttons - uniform styling but NO BOLD */
        QPushButton {
            background-color: #e1e1e1;
            color: #000000;
            border: 2px solid #cccccc;
            border-radius: 6px;
            padding: 8px 12px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            font-weight: normal;
        }
        
        QPushButton:hover {
            background-color: #d4edda;
            border-color: #28a745;
        }
        
        QPushButton:pressed {
            background-color: #c3e6cb;
        }
        
        QPushButton:disabled {
            background-color: #f8f8f8;
            color: #666666;
            border-color: #e0e0e0;
        }
        
        /* Combo boxes */
        QComboBox {
            background-color: #ffffff;
            color: #000000;
            border: 2px solid #cccccc;
            border-radius: 4px;
            padding: 6px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QComboBox:hover {
            border-color: #999999;
        }
        
        QComboBox::drop-down {
            border: none;
            width: 20px;
        }
        
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            color: #000000;
            border: 2px solid #cccccc;
            selection-background-color: #0078d4;
            selection-color: #ffffff;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        /* Menu bar - consistent with theme */
        QMenuBar {
            background-color: #f0f0f0;
            color: #000000;
            border-bottom: 1px solid #cccccc;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QMenuBar::item {
            background-color: #f0f0f0;
            color: #000000;
            padding: 6px 12px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QMenuBar::item:hover {
            background-color: #e0e0e0;
        }
        
        QMenuBar::item:selected {
            background-color: #0078d4;
            color: #ffffff;
        }
        
        QMenu {
            background-color: #ffffff;
            color: #000000;
            border: 1px solid #cccccc;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QMenu::item {
            background-color: #ffffff;
            color: #000000;
            padding: 6px 20px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QMenu::item:hover {
            background-color: #0078d4;
            color: #ffffff;
        }
        
        QMenu::item:selected {
            background-color: #0078d4;
            color: #ffffff;
        }
        
        /* Status bar */
        QStatusBar {
            background-color: #f0f0f0;
            color: #000000;
            border-top: 1px solid #cccccc;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QStatusBar QLabel {
            background-color: #f0f0f0;
            color: #000000;
            padding: 4px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        /* Progress bars */
        QProgressBar {
            background-color: #ffffff;
            border: 2px solid #cccccc;
            border-radius: 4px;
            text-align: center;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
            font-weight: bold;
        }
        
        QProgressBar::chunk {
            background-color: #0078d4;
            border-radius: 2px;
        }
        
        /* Scrollbars for document text only */
        QTextEdit[objectName="document_display"] QScrollBar:vertical,
        QTextEdit[objectName="file_info_display"] QScrollBar:vertical {
            background-color: #f0f0f0;
            width: 16px;
            border: none;
        }
        
        QTextEdit[objectName="document_display"] QScrollBar::handle:vertical,
        QTextEdit[objectName="file_info_display"] QScrollBar::handle:vertical {
            background-color: #cccccc;
            border-radius: 8px;
            min-height: 20px;
        }
        
        QTextEdit[objectName="document_display"] QScrollBar::handle:vertical:hover,
        QTextEdit[objectName="file_info_display"] QScrollBar::handle:vertical:hover {
            background-color: #999999;
        }
        
        /* Hide scrollbars for other text widgets */
        QTextEdit[objectName="summary_display"] QScrollBar:vertical,
        QTextEdit[objectName="braille_display"] QScrollBar:vertical,
        QTextEdit[objectName="answer_display"] QScrollBar:vertical,
        QTextEdit[objectName="character_info_display"] QScrollBar:vertical {
            width: 0px;
        }
        
        QTextEdit[objectName="summary_display"] QScrollBar:horizontal,
        QTextEdit[objectName="braille_display"] QScrollBar:horizontal,
        QTextEdit[objectName="answer_display"] QScrollBar:horizontal,
        QTextEdit[objectName="character_info_display"] QScrollBar:horizontal {
            height: 0px;
        }
        
        /* Tab widgets */
        QTabWidget {
            background-color: #ffffff;
            color: #000000;
        }
        
        QTabWidget::pane {
            background-color: #ffffff;
            border: 1px solid #cccccc;
        }
        
        QTabBar::tab {
            background-color: #f0f0f0;
            color: #000000;
            border: 1px solid #cccccc;
            padding: 6px 12px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 10pt;
        }
        
        QTabBar::tab:selected {
            background-color: #0078d4;
            color: #ffffff;
        }
        
        QTabBar::tab:hover {
            background-color: #e0e0e0;
        }
        
        /* Viewport styling for all scroll areas */
        QAbstractScrollArea::viewport {
            background-color: #ffffff;
            color: #000000;
        }
        
        /* ALL PLACEHOLDER TEXT - Ensure HIGH visibility in light theme */
        QLineEdit::placeholder, QTextEdit::placeholder, QPlainTextEdit::placeholder {
            color: #333333 !important;
            font-style: italic !important;
            font-weight: bold !important;
            font-size: 10pt !important;
        }
        """
        
        self.setStyleSheet(light_style)
        
        # Apply light palette programmatically to ensure comprehensive coverage
        self._apply_light_palette_to_all_widgets()
        
        # Configure scrollbars and word wrapping
        self._configure_scrollbars_and_wrapping()
        
        # Set text wrapping for Braille display
        if hasattr(self, 'braille_display'):
            self.braille_display.setWordWrapMode(QTextOption.WrapMode.WordWrap)
            self.braille_display.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.braille_display.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Set text wrapping for other displays that should wrap
        for widget_name in ['summary_display', 'answer_display', 'character_info_display']:
            if hasattr(self, widget_name):
                widget = getattr(self, widget_name)
                widget.setWordWrapMode(QTextOption.WrapMode.WordWrap)
                widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Theme logging suppressed to reduce spam
    
    def force_placeholder_visibility(self):
        """ULTRA-ENHANCED: Force all placeholder text to be visible with maximum contrast and multiple approaches"""
        self.logger.info("ULTRA-FORCING placeholder visibility with maximum techniques")
        
        # Ultra-enhanced placeholder styling with multiple fallbacks and highest contrast
        ultra_placeholder_style = """
            /* ULTRA-MAXIMUM placeholder visibility - ALL APPROACHES */
            QTextEdit { 
                background-color: #ffffff !important; 
                color: #000000 !important; 
                border: 2px solid #cccccc !important;
                padding: 6px !important;
            }
            QTextEdit::placeholder { 
                color: #444444 !important; 
                font-style: italic !important; 
                font-weight: bold !important;
                opacity: 1 !important;
            }
            QPlainTextEdit { 
                background-color: #ffffff !important; 
                color: #000000 !important; 
                border: 2px solid #cccccc !important;
                padding: 6px !important;
            }
            QPlainTextEdit::placeholder { 
                color: #444444 !important; 
                font-style: italic !important; 
                font-weight: bold !important;
                opacity: 1 !important;
            }
            QLineEdit { 
                background-color: #ffffff !important; 
                color: #000000 !important; 
                border: 2px solid #cccccc !important;
                padding: 6px !important;
            }
            QLineEdit::placeholder { 
                color: #444444 !important; 
                font-style: italic !important; 
                font-weight: bold !important;
                opacity: 1 !important;
            }
            
            /* Alternative syntax for Qt6 compatibility */
            *::placeholder {
                color: #444444 !important;
                font-style: italic !important;
                font-weight: bold !important;
                opacity: 1 !important;
            }
            
            /* Individual widget targeting */
            QTextEdit[placeholderText] { color: #444444 !important; }
            QPlainTextEdit[placeholderText] { color: #444444 !important; }
            QLineEdit[placeholderText] { color: #444444 !important; }
        """
        
        # Apply ultra styling to the main window
        self.setStyleSheet(self.styleSheet() + ultra_placeholder_style)
        
        # Enhanced widget list with ALL widgets containing placeholders
        widgets_with_placeholders = [
            (self.file_path_edit, "📄 Select your document file (PDF, DOCX, TXT, MD)"),
            (self.file_info_text, "📊 File details will appear here (size, type, word count)..."),
            (self.doc_text_edit, "📖 Document content will be shown here after file processing..."),
            (self.summary_text_edit, "📝 AI summary will be shown here..."),
            (self.braille_text_edit, "⠃⠗⠁⠊⠇⠇⠑ Braille Unicode will display here..."),
            (self.braille_info_text, "🔤 Character details and servo status will be shown here..."),
            (self.question_edit, "❓ Ask a question about the document content..."),
            (self.answer_text_edit, "💬 AI answers will be shown here...")
        ]
        
        # ULTRA-FORCE: Apply individual styling and multiple refresh techniques
        for widget, placeholder_text in widgets_with_placeholders:
            if widget and hasattr(widget, 'setStyleSheet'):
                # Individual widget ultra-styling
                individual_style = f"""
                    background-color: #ffffff !important;
                    color: #000000 !important;
                    border: 2px solid #cccccc !important;
                    padding: 6px !important;
                """
                
                # Add placeholder-specific styling based on widget type
                if hasattr(widget, 'setPlainText'):  # QTextEdit or QPlainTextEdit
                    individual_style += """
                        QTextEdit::placeholder { color: #444444 !important; font-style: italic !important; font-weight: bold !important; }
                        QPlainTextEdit::placeholder { color: #444444 !important; font-style: italic !important; font-weight: bold !important; }
                    """
                elif hasattr(widget, 'setText'):  # QLineEdit
                    individual_style += """
                        QLineEdit::placeholder { color: #444444 !important; font-style: italic !important; font-weight: bold !important; }
                    """
                
                widget.setStyleSheet(individual_style)
                
                # FORCE placeholder text refresh
                if hasattr(widget, 'setPlaceholderText'):
                    widget.setPlaceholderText("")  # Clear first
                    QApplication.processEvents()   # Process events
                    widget.setPlaceholderText(placeholder_text)  # Reset with proper text
                
                # ULTRA-FORCE visual refresh with multiple methods
                widget.repaint()      # Force visual refresh
                widget.update()       # Force update
                widget.updateGeometry()  # Force geometry update
                
                # Hide and show to force complete refresh
                was_visible = widget.isVisible()
                if was_visible:
                    widget.hide()
                    QApplication.processEvents()
                    widget.show()
                
        # Use QPalette approach for additional placeholder visibility
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(68, 68, 68))  # Dark gray #444444
        self.setPalette(palette)
        
        # Apply palette to ALL child widgets recursively
        for widget in self.findChildren(QWidget):
            if widget:
                widget.setPalette(palette)
                widget.repaint()
                widget.update()
        
        # Process all pending events to ensure immediate visual update
        QApplication.processEvents()
        
        # Final forced refresh of the entire main window
        self.repaint()
        self.update()
        self.updateGeometry()
        
        self.logger.info("✓ ULTRA-ENHANCED placeholder visibility applied with maximum contrast (#444444)")
        # Log to file only - no terminal output
    
    def get_file_info(self, file_path: str) -> str:
        """Get file information"""
        try:
            path_obj = Path(file_path)
            file_size = path_obj.stat().st_size
            
            # Format file size
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024 * 1024:
                size_str = f"{file_size / 1024:.1f} KB"
            else:
                size_str = f"{file_size / (1024 * 1024):.1f} MB"
            
            return f"File: {path_obj.name}\nSize: {size_str}\nType: {path_obj.suffix.upper()[1:] if path_obj.suffix else 'Unknown'}\nPath: {file_path}"
        except Exception as e:
            return f"Error reading file info: {str(e)}"
    
    def clear_all_content(self):
        """Clear all cached content to ensure fresh processing of new files"""
        try:
            # Clear text displays with correct widget names and force refresh
            if hasattr(self, 'document_text'):
                self.document_text.clear()
            if hasattr(self, 'summary_text_edit'):
                self.summary_text_edit.clear()
                self.summary_text_edit.setPlaceholderText("📝 AI summary will be shown here (under 75 words)...")
            if hasattr(self, 'braille_text'):
                self.braille_text.clear()
            if hasattr(self, 'braille_info_text'):
                self.braille_info_text.clear()
            if hasattr(self, 'answer_text_edit'):
                self.answer_text_edit.clear()
                self.answer_text_edit.setPlaceholderText("💬 AI answers will be shown here (under 60 words)...")
            if hasattr(self, 'question_edit'):
                self.question_edit.clear()
                self.question_edit.setPlaceholderText("❓ Ask a question about the document content...")
            
            # CRITICAL: Clear internal state variables immediately
            self.current_text = ""
            self.current_summary = ""
            self.current_answer = ""
            self.current_answer_braille = ""
            self.current_braille = ""  # CRITICAL: Also clear current_braille
            self.latest_output = ""
            
            # Clear character info display
            if hasattr(self, 'current_char_label'):
                self.current_char_label.setText("No character data")
                
            # Reset button states properly
            self.play_button.setEnabled(False)
            self.play_button.setText("Play")
            # CRITICAL FIX: Stop button ALWAYS available for user control
            self.stop_button.setEnabled(True)
            self.ask_button.setEnabled(False)
            
            # Force immediate UI refresh
            QApplication.processEvents()
            
            self.logger.info("✓ All content and UI state cleared completely - system ready for fresh file processing")
            
        except Exception as e:
            self.logger.error(f"Error clearing content: {e}")
    
    def start_worker(self, operation: str, *args, **kwargs):
        """Start worker thread for background operations"""
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.terminate()
            self.worker_thread.wait()
        
        self.worker_thread = WorkerThread(operation, *args, **kwargs)
        self.worker_thread.finished.connect(self.on_worker_finished)
        self.worker_thread.error.connect(self.on_worker_error)
        self.worker_thread.progress.connect(self.on_worker_progress)
        
        # Enable stop button during operations
        self.stop_button.setEnabled(True)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        self.worker_thread.start()
    
    def update_status(self, message: str, status_type: str = "info"):
        """Update status with message and type"""
        self.status_label.setText(message)
        
        # Apply color based on status type
        if status_type == "error":
            self.status_label.setStyleSheet("color: #dc3545; font-weight: bold;")
        elif status_type == "warning":
            self.status_label.setStyleSheet("color: #fd7e14; font-weight: bold;")
        elif status_type == "success":
            self.status_label.setStyleSheet("color: #28a745; font-weight: bold;")
        elif status_type == "processing":
            self.status_label.setStyleSheet("color: #007bff; font-weight: bold;")
        else:
            self.status_label.setStyleSheet("color: #6c757d;")
    

    
    def _apply_dark_palette_to_all_widgets(self):
        """Apply comprehensive dark palette to all child widgets"""
        # Create dark palette
        dark_palette = QPalette()
        dark_palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ColorRole.WindowText, QColor(255, 255, 255))
        dark_palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
        dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(25, 25, 25))
        dark_palette.setColor(QPalette.ColorRole.ToolTipText, QColor(255, 255, 255))
        dark_palette.setColor(QPalette.ColorRole.Text, QColor(255, 255, 255))
        dark_palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ColorRole.ButtonText, QColor(255, 255, 255))
        dark_palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
        dark_palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(25, 25, 25))
        
        # Apply to main application
        QApplication.instance().setPalette(dark_palette)
        
        # Apply to all widgets recursively
        self._apply_palette_recursive(self, dark_palette)
    
    def apply_styling(self):
        """Apply consistent styling across all components except stop button and system status"""
        # Basic styling that works for both themes
        group_box_style = """
        QGroupBox {
            font-weight: bold;
            border: 2px solid #cccccc;
            border-radius: 8px;
            margin-top: 8px;
            padding-top: 4px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 8px;
            padding: 0px 4px 0px 4px;
        }
        """
        
        text_edit_style = """
        QTextEdit, QPlainTextEdit {
            border: 2px solid #cccccc;
            border-radius: 4px;
            padding: 6px;
            font-size: 9pt;
            line-height: 1.4;
        }
        """
        
        line_edit_style = """
        QLineEdit {
            border: 2px solid #cccccc;
            border-radius: 4px;
            padding: 6px;
            font-size: 9pt;
        }
        """
        
        button_style = """
        QPushButton {
            border: 2px solid #cccccc;
            border-radius: 6px;
            padding: 8px 16px;
            font-size: 9pt;
            font-weight: normal;
        }
        """
        
        # Apply styles to specific widgets
        for group_box in self.findChildren(QGroupBox):
            if group_box != self.system_status_group:
                group_box.setStyleSheet(group_box_style)
        
        for text_edit in self.findChildren(QTextEdit):
            text_edit.setStyleSheet(text_edit_style)
            
        for plain_text in self.findChildren(QPlainTextEdit):
            plain_text.setStyleSheet(text_edit_style)
            
        for line_edit in self.findChildren(QLineEdit):
            line_edit.setStyleSheet(line_edit_style)
            
        for button in self.findChildren(QPushButton):
            if button != self.stop_button:
                button.setStyleSheet(button_style)
        
        self.logger.info("Applied consistent styling to all components")
    
    def _apply_palette_recursive(self, widget, palette):
        """Apply palette to widget and all its children recursively"""
        widget.setPalette(palette)
        for child in widget.findChildren(QWidget):
            child.setPalette(palette)

    def _apply_light_palette_to_all_widgets(self):
        """Apply comprehensive light palette to all child widgets"""
        light_palette = QPalette()
        
        # Set base colors for light theme
        light_palette.setColor(QPalette.ColorRole.Window, QColor(255, 255, 255))
        light_palette.setColor(QPalette.ColorRole.WindowText, QColor(0, 0, 0))
        light_palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
        light_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(245, 245, 245))
        light_palette.setColor(QPalette.ColorRole.Text, QColor(0, 0, 0))
        light_palette.setColor(QPalette.ColorRole.Button, QColor(225, 225, 225))
        light_palette.setColor(QPalette.ColorRole.ButtonText, QColor(0, 0, 0))
        light_palette.setColor(QPalette.ColorRole.Highlight, QColor(0, 120, 212))
        light_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        
        # Apply to the main application and all widgets
        QApplication.instance().setPalette(light_palette)
        self.setPalette(light_palette)
        
        # Apply to all child widgets to ensure comprehensive coverage
        for widget in self.findChildren(QWidget):
            widget.setPalette(light_palette)
            widget.setAutoFillBackground(True)
    
    def setup_connections(self):
        """Setup signal connections"""
        self.question_edit.returnPressed.connect(self.ask_question)
        
        # Initialize optimized serial manager
        self.serial_manager = OptimizedSerialManager()
        self.refresh_ports()
    
    def setup_status_bar(self):
        """Setup enhanced status bar with full-width centered text"""
        self.status_bar = self.statusBar()
        
        # Create status label that spans full width
        self.status_label = QLabel("Ready - Load a document to begin")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # CENTERED as requested
        self.status_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        
        # FULL WIDTH with centered text as requested
        self.status_bar.addWidget(self.status_label, 1)  # Stretch factor 1 for full width
        self.status_bar.showMessage("")  # Clear default message
    
    def apply_consistent_styling(self):
        """Apply consistent styling across all components except stop button and system status"""
        # Unified GroupBox styling
        group_box_style = """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 5px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                background-color: #f8f9fa;
                color: #2c3e50;
            }
        """
        
        # Unified TextEdit styling
        text_edit_style = """
            QTextEdit {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 6px;
                background-color: #ffffff;
                selection-background-color: #007bff;
                font-family: 'Segoe UI';
            }
            QTextEdit:focus {
                border-color: #80bdff;
            }
        """
        
        # Unified LineEdit styling
        line_edit_style = """
            QLineEdit {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 6px;
                background-color: #ffffff;
                font-family: 'Segoe UI';
            }
            QLineEdit:focus {
                border-color: #80bdff;
            }
        """
        
        # Unified Button styling (except stop button)
        button_style = """
            QPushButton {
                background-color: #007bff;
                border: 1px solid #007bff;
                color: white;
                padding: 6px 12px;
                border-radius: 4px;
                font-family: 'Segoe UI';
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #0056b3;
                border-color: #0056b3;
            }
            QPushButton:pressed {
                background-color: #004085;
                border-color: #004085;
            }
            QPushButton:disabled {
                background-color: #6c757d;
                border-color: #6c757d;
                color: #ffffff;
            }
        """
        
        # ComboBox styling
        combo_style = """
            QComboBox {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 6px;
                background-color: #ffffff;
                font-family: 'Segoe UI';
            }
        """
        
        # Apply styling to all relevant widgets
        for widget in self.findChildren(QGroupBox):
            widget.setStyleSheet(group_box_style)
        
        for widget in self.findChildren(QTextEdit):
            widget.setStyleSheet(text_edit_style)
        
        for widget in self.findChildren(QLineEdit):
            widget.setStyleSheet(line_edit_style)
        
        for widget in self.findChildren(QPushButton):
            # Don't override stop button styling
            if widget != self.stop_button:
                widget.setStyleSheet(button_style)
        
        for widget in self.findChildren(QComboBox):
            widget.setStyleSheet(combo_style)
        
        # Character info and hardware status consistent styling
        self.current_char_label.setStyleSheet("""
            QLabel {
                background-color: #e9ecef;
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 6px;
                color: #495057;
                font-family: 'Segoe UI';
            }
        """)
        
        # Hardware status label removed - info now only in Character Information section
        
        # Status bar styling for FULL WIDTH CENTERED as requested
        self.status_label.setStyleSheet("""
            QLabel {
                color: white;
                background-color: #17a2b8;
                padding: 8px;
                font-weight: bold;
                font-family: 'Segoe UI';
                border-radius: 4px;
                margin: 2px;
            }
        """)
    
    def browse_file(self):
        """Open file dialog to select document"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Document",
            "",
            "Supported Files (*.pdf *.docx *.txt *.md);;PDF Files (*.pdf);;Word Documents (*.docx);;Text Files (*.txt);;Markdown Files (*.md)"
        )
        
        if file_path:
            self.file_path_edit.setText(file_path)
            self.update_status(f"Selected: {Path(file_path).name}", "info")
            
            # Auto-extract text after file selection
            self.extract_text()
    
    def extract_text(self):
        """Extract text from selected file"""
        file_path = self.file_path_edit.text()
        if not file_path:
            return
        
        self.start_worker("extract_text", file_path)
    
    def ask_question(self):
        """Ask question about document"""
        question = self.question_edit.text().strip()
        if not question:
            return
        
        if not self.current_document:
            QMessageBox.warning(self, "Warning", "Please load a document first.")
            self.update_status("No document loaded", "warning")
            return
        
        # Store the question for reference
        self.last_question = question
        
        context = self.current_document.get('text', '')
        self.start_worker("answer_question", question, context)
        # Keep question visible instead of clearing
    
    def on_worker_finished(self, result: Dict[str, Any]):
        """Handle worker thread completion with improved stop button management"""
        self.progress_bar.setVisible(False)
        
        # ALWAYS re-enable stop button after ANY operation completes
        # This ensures stop button never gets permanently disabled
        self.stop_button.setEnabled(True)
        
        result_type = result.get("type")
        data = result.get("data")
        
        if result_type == "extract":
            self.current_document = data
            self.doc_text_edit.setText(data.get('text', ''))
            
            # Display file info
            info = f"File: {data.get('file_name', 'Unknown')}\n"
            info += f"Size: {data.get('file_size', 0):,} bytes\n"
            info += f"Words: {data.get('word_count', 0):,}\n"
            info += f"Characters: {data.get('char_count', 0):,}"
            self.file_info_text.setText(info)
            
            self.ask_button.setEnabled(True)
            self.update_status("Text extracted - generating summary...", "processing")
            
            # Auto-generate summary after text extraction
            if data.get('text'):
                self.start_worker("generate_summary", data.get('text'))
            
        elif result_type == "summary":
            self.current_summary = data
            self.summary_text_edit.setText(data)
            self.update_status("Summary generated - translating to UEB Grade 2...", "processing")
            
            # Update latest output for TTS
            self.update_latest_output(data, "summary")
            
            # CRITICAL FIX: Direct TTS trigger for summary
            self._trigger_immediate_tts(data, "summary")
            
            # Auto-translate to Braille after summary generation
            self.start_worker("translate_braille", data)
            
        elif result_type == "braille":
            self.current_braille = data
            self.logger.info(f"✓ UEB Grade 2 translation completed: {len(data)} characters")
            
            # Update Braille display with proper text formatting
            self.update_braille_display_text(data)
            
            # Update character info for first character
            if data and len(data) > 0:
                self.update_character_info(0)
                
            # Enable play button if both speech and hardware are available
            if (self.speech_handler and self.speech_handler.is_engine_available() and 
                self.serial_manager and self.serial_manager.is_connected()):
                self.play_button.setEnabled(True)
            
            # Refresh button states after Braille translation is complete
            self._reset_control_buttons()
            
            # CHARACTER INFO: Will be started by start_full_display() when needed
            # Removed redundant auto-start to prevent timing conflicts
            
            # AUTO-START WITH COUNTDOWN: Start TTS and hardware display automatically
            self.auto_start_synchronized_display_with_countdown()
            
            self.update_status("Braille translation complete - ready for display", "success")
            
        elif result_type == "answer":
            self.current_answer = data
            self.answer_text_edit.setText(data)
            self.update_status("Answer generated - converting to UEB Grade 2...", "processing")
            self.logger.info(f"🔄 Starting Braille conversion for answer: {data[:50]}...")
            
            # Update latest output for TTS immediately
            self.update_latest_output(data, "answer")
            
            # CRITICAL FIX: Direct TTS trigger for answer
            self._trigger_immediate_tts(data, "answer")
            
            # Auto-convert answer to Braille and display in shared Braille Unicode box
            self.start_worker("convert_answer_to_braille", data)
            
        elif result_type == "answer_braille":
            self.current_answer_braille = data
            self.current_braille = data  # Update main Braille state
            self.logger.info(f"✓ Answer UEB Grade 2 translation completed: {len(data)} characters")
            
            # Update the shared Braille Unicode box with the answer
            self.update_braille_display_text(data)
            
            # Update character info for first character of answer
            if data and len(data) > 0:
                self.update_character_info(0)
                
            # Enable play button if both speech and hardware are available
            if (self.speech_handler and self.speech_handler.is_engine_available() and 
                self.serial_manager and self.serial_manager.is_connected()):
                self.play_button.setEnabled(True)
            
            # Refresh button states after Braille translation is complete
            self._reset_control_buttons()
            
            # CHARACTER INFO: Will be started by start_full_display() when needed
            # Removed redundant auto-start to prevent timing conflicts
            
            # AUTO-START WITH COUNTDOWN: Start TTS and hardware display automatically for answers
            self.auto_start_synchronized_display_with_countdown()
            
            self.update_status("Answer Braille conversion complete - ready for display", "success")
            self.logger.info(f"🎯 Answer ready for TTS and Braille display: '{self.current_answer[:50]}...' → {len(data)} Braille characters")
    
    def on_worker_error(self, error_msg: str):
        """Handle worker thread error with improved stop button management"""
        self.progress_bar.setVisible(False)
        
        # Re-enable stop button even after errors to prevent permanent disable
        self.stop_button.setEnabled(True)
        
        QMessageBox.critical(self, "Error", f"Operation failed:\\n{error_msg}")
        self.update_status(f"Error: {error_msg[:50]}...", "error")
    
    def on_worker_progress(self, message: str):
        """Handle worker thread progress"""
        self.update_status(message, "processing")
    
    def on_braille_text_resize(self, event):
        """Handle dynamic resizing of Braille text display"""
        try:
            # Update text wrapping based on new width
            if hasattr(self, 'braille_text_edit'):
                # Get new width
                new_width = event.size().width()
                
                # Update document width for proper word wrapping
                document = self.braille_text_edit.document()
                document.setTextWidth(new_width - 20)  # Account for margins
                
                # Force text reflow
                self.braille_text_edit.update()
                
        except Exception as e:
            self.logger.debug(f"Braille text resize error: {e}")
        
        # Call original resize event
        QTextEdit.resizeEvent(self.braille_text_edit, event)

    def auto_start_synchronized_display_with_countdown(self):
        """Automatically start synchronized TTS and hardware display with 3-second countdown"""
        try:
            # Only auto-start if we have content and both TTS and hardware are available
            if not self.current_braille:
                self.logger.warning("No Braille content for auto-start")
                return
                
            # Get the text to speak
            text_to_speak = ""
            if hasattr(self, 'current_answer') and self.current_answer:
                text_to_speak = self.current_answer
                content_type = "answer"
            elif hasattr(self, 'current_summary') and self.current_summary:
                text_to_speak = self.current_summary  
                content_type = "summary"
            else:
                self.logger.warning("No text content for TTS auto-start")
                return
                
            # Check TTS and hardware availability (each can work independently)
            tts_available = (self.speech_handler and self.speech_handler.is_engine_available())
            hardware_available = (hasattr(self, 'arduino_controller') and self.arduino_controller and 
                                hasattr(self, 'serial_manager') and self.serial_manager and 
                                self.serial_manager.is_connected())
            
            # CRITICAL FIX: Allow TTS to work independently of hardware
            if not tts_available and not hardware_available:
                self.logger.warning("Neither TTS nor hardware available for auto-start")
                return
            
            # Force TTS initialization if not available but needed
            if not tts_available and self.speech_handler:
                self.logger.info("🔄 Force-initializing TTS engine for auto-start")
                if self.speech_handler._initialize_tts_engine():
                    tts_available = True
                    self.logger.info("✓ TTS engine force-initialized successfully")
                
            self.logger.info(f"🚀 AUTO-START: {content_type} ready - TTS: {tts_available}, Hardware: {hardware_available}")
            
            # Start countdown with synchronized display
            self.start_synchronized_countdown_display(text_to_speak, content_type, tts_available, hardware_available)
            
        except Exception as e:
            self.logger.error(f"Auto-start error: {e}")
    
    def start_synchronized_countdown_display(self, text_to_speak: str, content_type: str, 
                                           tts_available: bool, hardware_available: bool):
        """Start 3-second countdown then synchronized TTS and hardware display"""
        try:
            self.countdown_text = text_to_speak
            self.countdown_content_type = content_type
            self.countdown_tts_available = tts_available
            self.countdown_hardware_available = hardware_available
            self.countdown_value = 3
            
            # Start countdown timer
            if not hasattr(self, 'countdown_timer'):
                self.countdown_timer = QTimer()
            
            self.countdown_timer.timeout.connect(self.update_synchronized_countdown)
            self.countdown_timer.start(1000)  # 1 second intervals
            
            # Show initial countdown
            self.update_synchronized_countdown()
            
            self.logger.info(f"🔔 Countdown started for {content_type} auto-play")
            
        except Exception as e:
            self.logger.error(f"Countdown start error: {e}")
    
    def update_synchronized_countdown(self):
        """Update countdown and start synchronized display when finished"""
        try:
            if self.countdown_value > 0:
                # Update status with countdown
                status_msg = f"🔔 Auto-starting in {self.countdown_value} seconds... "
                if self.countdown_tts_available and self.countdown_hardware_available:
                    status_msg += "(TTS + Hardware synchronized)"
                elif self.countdown_tts_available:
                    status_msg += "(TTS only)"
                elif self.countdown_hardware_available:
                    status_msg += "(Hardware only)"
                    
                self.update_status(status_msg, "processing")
                
                # Also announce countdown via TTS if available
                if self.countdown_tts_available and hasattr(self, 'speech_handler'):
                    try:
                        self.speech_handler.speak_text(str(self.countdown_value), blocking=False)
                    except Exception as tts_error:
                        self.logger.warning(f"Countdown TTS error: {tts_error}")
                
                self.countdown_value -= 1
            else:
                # Countdown finished - start synchronized display
                self.countdown_timer.stop()
                self.execute_synchronized_display()
                
        except Exception as e:
            self.logger.error(f"Countdown update error: {e}")
    
    def execute_synchronized_display(self):
        """Execute synchronized TTS and hardware display after countdown"""
        try:
            self.logger.info("🚀 SYNCHRONIZED START: Beginning TTS and hardware display")
            
            # Prepare for synchronized start
            self.prepare_for_synchronized_display()
            
            # Start TTS if available
            if self.countdown_tts_available and hasattr(self, 'speech_handler'):
                self.logger.info(f"🔊 Starting TTS for {self.countdown_content_type}")
                success = self.speech_handler.speak_text(self.countdown_text, blocking=False)
                if success:
                    self.logger.info("✓ TTS started successfully")
                else:
                    self.logger.warning("⚠️ TTS start failed")
            
            # Start hardware display if available (slight delay for TTS to begin)
            if self.countdown_hardware_available:
                def start_hardware_delayed():
                    try:
                        self.logger.info("🔧 Starting hardware display (synchronized)")
                        if hasattr(self, 'arduino_controller') and self.arduino_controller:
                            success = self.arduino_controller.start_continuous_display(self.current_braille)
                            if success:
                                self.is_displaying = True
                                # Character info will start automatically via on_display_started signal
                                self.logger.info("✓ Hardware display started successfully")
                            else:
                                self.logger.warning("⚠️ Hardware display start failed")
                    except Exception as hw_error:
                        self.logger.error(f"Hardware start error: {hw_error}")
                
                # Start hardware with slight delay to sync with TTS
                QTimer.singleShot(100, start_hardware_delayed)
            
            # Update status
            status_parts = []
            if self.countdown_tts_available:
                status_parts.append("TTS")
            if self.countdown_hardware_available:
                status_parts.append("Hardware")
                
            status_msg = f"🎯 {' + '.join(status_parts)} synchronized playback active"
            self.update_status(status_msg, "processing")
            
            self.logger.info(f"✅ SYNCHRONIZED DISPLAY ACTIVE: {self.countdown_content_type}")
            
        except Exception as e:
            self.logger.error(f"Synchronized display execution error: {e}")
    
    def prepare_for_synchronized_display(self):
        """Prepare system for synchronized TTS and hardware display"""
        try:
            # Stop any current operations
            if hasattr(self, 'is_displaying') and self.is_displaying:
                self.stop_full_display()
                time.sleep(0.1)
                
            # Stop character info timer to avoid conflicts
            if hasattr(self, 'char_info_timer'):
                self.char_info_timer.stop()
                
            # Stop any current TTS
            if hasattr(self, 'speech_handler') and self.speech_handler:
                self.speech_handler.stop_speaking()
                
            # Set up state for synchronized operation
            self.is_displaying = False
            self.latest_output = self.countdown_text
            self.pending_speech_text = self.countdown_text
            self.pending_braille_text = self.current_braille
            self.pending_output_type = self.countdown_content_type
            
            self.logger.info("✓ System prepared for synchronized display")
            
        except Exception as e:
            self.logger.error(f"Preparation error: {e}")

    def auto_start_hardware_display(self):
        """Automatically start hardware display with 3-second countdown"""
        try:
            # Check if we have Braille content
            if not self.current_braille:
                return
            
            # STOP any current displays first to prevent conflicts
            if self.is_displaying:
                self.logger.info("Stopping current display to start new content")
                self.stop_full_display()
                time.sleep(0.2)  # Brief pause for clean transition
            
            # Stop character info timer if running
            self.char_info_timer.stop()
            
            # Start 3-second countdown using character info display
            self.start_display_countdown()
            
        except Exception as e:
            self.logger.error(f"Auto-start display error: {e}")
    
    def start_display_countdown(self):
        """Start 3-second countdown before hardware display"""
        try:
            self.countdown_value = 3
            self.countdown_timer = QTimer()
            self.countdown_timer.timeout.connect(self.update_countdown)
            self.countdown_timer.start(1000)  # Update every second
            self.update_countdown()  # Start immediately
            
        except Exception as e:
            self.logger.error(f"Countdown start error: {e}")
    
    def _count_display_patterns(self, braille_text: str) -> int:
        """Count displayable Braille characters using EXACT Arduino logic"""
        if not braille_text:
            return 0
        # EXACT match with Arduino _prepare_display_patterns: if char.strip()
        return len([char for char in braille_text if char.strip()])
    
    def update_countdown(self):
        """Update countdown display"""
        try:
            if self.countdown_value > 0:
                # Show countdown in character info with accurate pattern count
                pattern_count = self._count_display_patterns(self.current_braille)
                countdown_text = f"🚀 Starting hardware display in {self.countdown_value} seconds...\n\n"
                countdown_text += f"Total patterns to display: {pattern_count}\n"
                countdown_text += f"Estimated duration: {pattern_count * 0.4:.1f} seconds\n"
                countdown_text += f"Rate: 0.4 seconds per pattern"
                
                self.braille_info_text.clear()
                self.braille_info_text.setPlainText(countdown_text)
                
                # Update system status
                self.update_status(f"⏳ Starting in {self.countdown_value}...", "processing")
                
                self.countdown_value -= 1
            else:
                # Countdown finished, start actual display
                self.countdown_timer.stop()
                self.logger.info("Countdown finished, starting hardware display")
                self.execute_hardware_display()
                
        except Exception as e:
            self.logger.error(f"Countdown update error: {e}")
    
    def execute_hardware_display(self):
        """Execute the actual hardware display after countdown"""
        try:
            # Check if Arduino controller is available
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                # Start continuous display
                self.logger.info("🚀 Starting Arduino display after countdown")
                success = self.arduino_controller.start_continuous_display(self.current_braille)
                
                if success:
                    self.is_displaying = True
                    # Character info updates will start automatically via on_display_started signal
                    self.logger.info("✅ Hardware display started successfully after countdown")
                else:
                    self.logger.warning("❌ Failed to start hardware display after countdown")
                    
            else:
                self.logger.info("Arduino controller not available - display not started")
                
        except Exception as e:
            self.logger.error(f"Hardware display execution error: {e}")
    
    def start_independent_servo_display(self):
        """Start independent servo display system (separate from character info)"""
        try:
            if not self.current_braille:
                self.logger.warning("No Braille content available for servo display")
                self.update_status("No Braille content for servo display", "warning")
                return False
            
            # Use existing arduino_controller instead of separate servo_controller
            if not self.arduino_controller:
                self.logger.warning("Arduino controller not available for servo display")
                self.update_status("Arduino controller not initialized", "error")
                return False
            
            # Start servo display sequence using existing arduino_controller
            success = self.arduino_controller.start_continuous_display(self.current_braille)
            
            if success:
                # STOP character info timer to avoid conflicts with hardware sync
                if hasattr(self, 'char_info_timer') and self.char_info_timer.isActive():
                    self.char_info_timer.stop()
                    self.logger.info("✓ Character info timer stopped - hardware sync active")
                
                pattern_count = self._count_display_patterns(self.current_braille)
                self.logger.info(f"✅ Arduino servo display started: {pattern_count} patterns")
                self.update_status(f"🔄 Servo display active: {pattern_count} patterns at 0.25s each", "processing")
                return True
            else:
                self.logger.warning("Failed to start Arduino servo display")
                self.update_status("❌ Servo display failed to start", "error")
                return False
                
        except Exception as e:
            self.logger.error(f"Arduino servo display error: {e}")
            self.update_status(f"❌ Servo display error: {str(e)}", "error")
            return False
    
    def update_braille_display_text(self, braille_text: str):
        """Update Braille display with FIXED word wrapping and proper formatting"""
        try:
            # Verify Braille before displaying (but don't crash on failure)
            if self.braille_verifier and braille_text:
                verification = self.braille_verifier.quick_verify(braille_text)
                if "✅ PASS" in verification:
                    self.logger.info(f"✅ Braille verification passed: {verification}")
                elif "⚠️ WARNING" in verification:
                    self.logger.warning(f"⚠️ Braille verification warning: {verification}")
                else:
                    self.logger.warning(f"⚠️ Braille verification failed (non-critical): {verification}")
                    # Don't treat verification failure as critical error
                    
                # Update status with verification result
                if "PASS" in verification:
                    status_text = "✅ Valid Grade 2 Braille detected"
                elif "WARNING" in verification:
                    status_text = "⚠️ Braille format warning - check contractions"
                else:
                    status_text = "⚠️ Braille format issue (continuing anyway)"
                    
                self.update_status(status_text, "info" if "PASS" in verification else "warning")
            elif not braille_text:
                # Handle empty text gracefully
                self.logger.info("Empty Braille text provided - skipping verification")
                self.update_status("No Braille text to display", "info")
            
            # Clear existing content
            self.braille_text_edit.clear()
            
            # ENHANCED text wrapping - Add spaces between characters for proper word wrapping
            formatted_text = self._format_braille_for_wrapping(braille_text)
            
            # Set the formatted text with word wrapping enabled
            self.braille_text_edit.setPlainText(formatted_text)
            
            # FORCE immediate width calculation and wrapping
            self.braille_text_edit.updateGeometry()
            widget_width = self.braille_text_edit.width()
            
            if widget_width > 0:
                document = self.braille_text_edit.document()
                # Set text width accounting for margins and scrollbar space
                text_width = max(widget_width - 60, 200)  # Increased margin for better wrapping
                document.setTextWidth(text_width)
                
                # Enable word wrapping at document level
                document.setPageSize(QSizeF(text_width, -1))
                document.setDocumentMargin(10)  # Add document margins
            
            # Move cursor to beginning
            cursor = self.braille_text_edit.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self.braille_text_edit.setTextCursor(cursor)
            
            # Reduced forced updates to prevent lag
            self.braille_text_edit.update()
            # Removed excessive processEvents() and repaint() calls
            
            # Delayed finalization for complete wrapping
            QTimer.singleShot(100, lambda: self._finalize_braille_display(formatted_text))
            
            # Store current Braille for hardware display
            self.current_braille = braille_text
            
            # AUTO-START hardware display after Braille text is updated
            if braille_text and len(braille_text.strip()) > 0:
                self.logger.info("🔄 Auto-starting hardware display after Braille output")
                QTimer.singleShot(500, self.auto_start_hardware_display)  # Small delay to allow GUI update
            
            self.logger.info(f"✓ Braille display updated with {len(braille_text)} characters - enhanced wrapping applied")
            
        except Exception as e:
            self.logger.error(f"Failed to update Braille display: {e}")
    
    def _format_braille_for_wrapping(self, braille_text: str) -> str:
        """Format Braille text with proper spacing for word wrapping"""
        if not braille_text:
            return ""
        
        # Add space after every 10 characters to enable word wrapping
        formatted_chars = []
        for i, char in enumerate(braille_text):
            formatted_chars.append(char)
            # Add space every 10 characters (except at the end)
            if (i + 1) % 10 == 0 and i < len(braille_text) - 1:
                formatted_chars.append(' ')
        
        return ''.join(formatted_chars)
    
    def _finalize_braille_display(self, braille_text: str):
        """Finalize Braille display formatting with final adjustments"""
        try:
            # Final width adjustment
            widget_width = self.braille_text_edit.width()
            if widget_width > 0:
                document = self.braille_text_edit.document()
                final_width = max(widget_width - 60, 200)
                document.setTextWidth(final_width)
                
                # Force final layout update
                self.braille_text_edit.update()
                
            self.logger.debug("Braille display finalization completed")
            
        except Exception as e:
            self.logger.error(f"Braille display finalization error: {e}")
            self.braille_text_edit.setPlainText(f"Error displaying Braille: {str(e)}")
    
    def update_character_info(self, char_index: int):
        """Update character information display with PERFECT Arduino synchronization"""
        try:
            if not self.current_braille:
                self.braille_info_text.clear()
                self.braille_info_text.setPlainText("No character selected")
                self.current_char_label.setText("No character displayed")
                return
            
            # PERFECT SYNC: Get current Arduino status for exact coordination
            arduino_current_index = 0
            arduino_active = False
            arduino_completed = False
            
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                arduino_current_index = getattr(self.arduino_controller, 'current_index', 0)
                arduino_active = getattr(self.arduino_controller, 'is_active', False)
                arduino_completed = getattr(self.arduino_controller, 'display_completed', False)
            
            # EXACT FILTERING: Match Arduino pattern filtering logic exactly
            displayable_chars = [char for char in self.current_braille if char.strip()]
            
            if char_index >= len(displayable_chars):
                self.braille_info_text.clear()
                self.braille_info_text.setPlainText("No character selected")
                self.current_char_label.setText("No character displayed")
                return

            char = displayable_chars[char_index]
            char_info = self.braille_mapper.get_dot_info(char)
            
            # PERFECT TIMING: Calculate time remaining with 280ms Arduino coordination
            total_displayable_chars = len(displayable_chars)
            remaining_chars = total_displayable_chars - (char_index + 1)
            time_remaining = remaining_chars * 0.28  # EXACT 280ms timing match with Arduino
            
            # TIME FORMATTING: Show remaining time with Arduino sync status
            if time_remaining > 60:
                time_str = f"{int(time_remaining // 60)}m {int(time_remaining % 60)}s"
            elif time_remaining > 0:
                time_str = f"{int(time_remaining)}s"
            else:
                time_str = "finishing..."
            
            # SYNCHRONIZATION STATUS: Perfect Arduino coordination indicator
            if arduino_completed:
                sync_status = "🏁 COMPLETED"
            elif arduino_active and char_index == arduino_current_index:
                sync_status = "🟢 SYNCED"
            elif arduino_active and abs(char_index - arduino_current_index) <= 1:
                sync_status = "🟡 CLOSE"
            elif arduino_active:
                sync_status = "🔴 OFFSET"
            else:
                sync_status = "⏸️ IDLE"
            
            # ENHANCED CHARACTER INFO: Include Arduino synchronization details
            info_text = f"Unicode: {char_info['unicode']} (U+{ord(char):04X})\n"
            info_text += f"Description: {char_info['description']}\n"
            info_text += f"Raised Dots: {char_info['raised_dots']}\n"
            info_text += f"Pattern: {char_info['pattern']}\n"
            info_text += f"⏱️ Time Remaining: {time_str}\n"
            info_text += f"🔄 Arduino Sync: {sync_status}\n"
            info_text += f"📍 Hardware Index: {arduino_current_index + 1}/{total_displayable_chars}"
            
            # UPDATE DISPLAY: Show character info with perfect Arduino coordination
            self.braille_info_text.clear()
            self.braille_info_text.setPlainText(info_text)
            
            # STATUS UPDATE: Show current position with sync verification
            sync_indicator = "✅" if char_index == arduino_current_index and arduino_active else "⚠️"
            status_text = f"Displaying: {char_info['unicode']} ({char_index + 1}/{total_displayable_chars}) {sync_indicator}"
            self.current_char_label.setText(status_text)
            
            # COMPREHENSIVE LOGGING: Track character updates with Arduino sync
            self.logger.debug(f"📝 Character info: '{char}' at {char_index + 1}/{total_displayable_chars} | Arduino: {arduino_current_index + 1} | {sync_status}")
            
        except Exception as e:
            self.logger.error(f"Character info update failed: {e}")
            fallback_text = f"Error: Cannot display character {char_index + 1}\nReason: {str(e)[:50]}"
            self.braille_info_text.clear()
            self.braille_info_text.setPlainText(fallback_text)
            self.current_char_label.setText("Error in character display")
    
    def refresh_ports(self):
        """Refresh available COM ports"""
        self.port_combo.clear()
        ports = self.serial_manager.scan_ports()
        
        for port in ports:
            label = f"{port['device']} - {port['description']}"
            self.port_combo.addItem(label, port['device'])
        
        if not ports:
            self.port_combo.addItem("No ports found", "")
    
    def toggle_connection(self):
        """Toggle Arduino connection"""
        if self.serial_manager.is_connected():
            self.serial_manager.disconnect()
            self._update_connection_menu_state(False)
            # Hardware disconnect - play button will be auto-disabled
            self._reset_control_buttons()
            # CRITICAL FIX: Stop button ALWAYS available even when disconnected
            self.stop_button.setEnabled(True)
            self.current_char_label.setText("No character displayed")
            self.update_status("Disconnected from Arduino", "warning")
        else:
            port = self.port_combo.currentData()
            if not port:
                QMessageBox.warning(self, "Warning", "Please select a valid COM port.")
                self.update_status("No COM port selected", "warning")
                return
            
            # Try enhanced connection with permission fixes
            self.update_status(f"Connecting to {port}...", "processing")
            
            # Use enhanced serial manager with Windows optimization
            try:
                self.logger.info("Using enhanced serial manager with Windows optimization")
                # Enhanced serial manager now includes Windows optimization built-in
                if self.serial_manager.connect(port):
                    self._update_connection_menu_state(True)
                    if self.current_braille:
                        # Play button auto-enabled by update_latest_output()
                        pass
                    self.update_status(f"Connected to Arduino on {port}", "success")
                else:
                    self.update_status("Connection failed", "error")
                    self._update_connection_menu_state(False)
                    QMessageBox.critical(self, "Connection Error", 
                                       f"Cannot connect to {port}.\n\n"
                                       "Please:\n"
                                       "1. Close Arduino IDE\n" 
                                       "2. Disconnect and reconnect Arduino\n"
                                       "3. Try again")
            except Exception as e:
                self.logger.error(f"Enhanced connection failed: {e}")
                self.update_status("Connection failed", "error")
                self._update_connection_menu_state(False)
                QMessageBox.critical(self, "Error", f"Failed to connect to Arduino: {str(e)}")
    
    def start_full_display(self):
        """Start automatic continuous Braille display with Arduino auto-reset"""
        try:
            # Validate Braille content
            if not self.current_braille:
                self.update_status("No Braille content available", "warning")
                QMessageBox.warning(self, "No Content", "Please upload a document and generate Braille translation first.")
                return
            
            # Prevent concurrent displays
            if self.is_displaying:
                self.update_status("Display already in progress", "warning")
                return
            
            self.update_status("🔄 Starting automatic Braille display...", "processing")
            
            # Start Arduino controller display
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                success = self.arduino_controller.start_continuous_display(self.current_braille)
                
                if success:
                    self.is_displaying = True
                    # Button text handled by unified controls
                    # Event handling managed by unified controls
                    # Event handling managed by unified controls
                    
                    # Character info will start automatically via on_display_started signal
                    
                    self.update_status("✅ Automatic Braille display started", "success")
                    self.logger.info("Automatic Braille display started successfully")
                else:
                    self.update_status("❌ Failed to start display", "error")
                    QMessageBox.critical(self, "Display Error", "Failed to start Arduino display. Check connection.")
            else:
                self.update_status("❌ Arduino controller not available", "error")
                QMessageBox.critical(self, "Controller Error", "Arduino controller not initialized.")
                
        except Exception as e:
            self.logger.error(f"Display start error: {e}")
            self.update_status(f"❌ Display error: {str(e)}", "error")
            QMessageBox.critical(self, "Error", f"Failed to start display: {str(e)}")
    
    def stop_full_display(self):
        """ENHANCED Stop all operations immediately - all TTS, hardware, and processes"""
        try:
            self.logger.info("🛑 IMMEDIATE STOP: Terminating all operations")
            
            # Step 1: Set stop flag immediately
            self.is_displaying = False
            
            # Step 2: Stop all worker threads immediately
            if hasattr(self, 'worker_thread') and self.worker_thread and self.worker_thread.isRunning():
                self.worker_thread.quit()
                if not self.worker_thread.wait(100):  # 100ms timeout
                    self.worker_thread.terminate()
                self.logger.info("🛑 Worker thread stopped")
            
            # Step 3: FORCE stop speech engine immediately
            if hasattr(self, 'speech_handler') and self.speech_handler:
                try:
                    self.speech_handler.stop_speech()
                    # Force engine reset to prevent conflicts
                    if hasattr(self.speech_handler, '_reinitialize_tts_engine'):
                        self.speech_handler._reinitialize_tts_engine()
                    self.logger.info("🛑 Speech engine force stopped")
                except Exception as e:
                    self.logger.warning(f"Speech stop error: {e}")
            
            # Step 4: IMMEDIATE servo neutralization
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                try:
                    # Force immediate neutral position
                    self.arduino_controller.character_info_active = False
                    self.arduino_controller.stop_display()
                    self.logger.info("🛑 Arduino servos neutralized")
                except Exception as e:
                    self.logger.warning(f"Arduino stop error: {e}")
            
            # Step 5: Stop all timers immediately
            if hasattr(self, 'char_info_timer'):
                self.char_info_timer.stop()
            if hasattr(self, 'countdown_timer'):
                self.countdown_timer.stop()
            if hasattr(self, 'question_timer'):
                self.question_timer.stop()
                
            # Step 6: Clear all UI states
            self.stop_character_info_updates()
            
            # Step 7: Update status
            self.update_status("🛑 All operations stopped immediately", "success")
            self.logger.info("🛑 IMMEDIATE STOP: All operations terminated successfully")
            
        except Exception as e:
            self.logger.error(f"Emergency stop error: {e}")
            self.update_status(f"❌ Emergency stop error: {str(e)}", "error")
    
    def _timer_update_character_info(self):
        """Timer callback for character info updates - PERFECT Arduino synchronization"""
        if not self.current_braille:
            self.char_info_timer.stop()
            return
            
        # PERFECT SYNCHRONIZATION: Check Arduino status for exact coordination
        arduino_completed = False
        arduino_active = False
        arduino_current_index = 0
        
        if hasattr(self, 'arduino_controller') and self.arduino_controller:
            arduino_completed = getattr(self.arduino_controller, 'display_completed', False)
            arduino_active = getattr(self.arduino_controller, 'is_active', False)
            arduino_current_index = getattr(self.arduino_controller, 'current_index', 0)
        
        # EXACT LOGIC MATCH: Use identical filtering logic as Arduino _prepare_display_patterns
        displayable_chars = []
        displayable_indices = []
        
        for i, char in enumerate(self.current_braille):
            if char.strip():  # EXACT match with Arduino: if char.strip():
                displayable_chars.append(char)
                displayable_indices.append(i)
        
        total_displayable = len(displayable_chars)
        
        # COMPREHENSIVE COMPLETION CHECK: Stop character info when Arduino completes
        if arduino_completed or not arduino_active:
            self.logger.info(f"🏁 Character info completing with Arduino - displayed {self.char_info_index}/{total_displayable}")
            self.char_info_timer.stop()
            self.char_info_index = 0
            
            # Show final completion status
            if total_displayable > 0:
                final_char_index = total_displayable - 1
                self.update_character_info(final_char_index)
                self.logger.info("🏁 Final character displayed for completion")
            return
        
        # BOUNDS CHECK: Ensure we don't exceed available characters
        if self.char_info_index >= total_displayable:
            self.logger.info(f"✅ Character info sequence completed - all {total_displayable} patterns displayed")
            self.char_info_timer.stop()
            self.char_info_index = 0
            return
        
        # ANTI-RACE CONDITION: Prevent character info from getting too far ahead of Arduino
        sync_tolerance = 1  # Allow max 1 pattern ahead for smooth operation
        if self.char_info_index > arduino_current_index + sync_tolerance:
            self.logger.debug(f"⏸️ Character info ahead of Arduino ({self.char_info_index} vs {arduino_current_index}) - waiting for sync")
            return  # Skip this update, maintain synchronization
        
        # PERFECT COORDINATION: Update character info for current pattern
        if 0 <= self.char_info_index < total_displayable:
            # Use the actual index from the original string (matching Arduino exactly)
            actual_braille_index = self.char_info_index  # Direct index for displayable characters
            
            # Update character info with the exact character Arduino is processing
            self.update_character_info(actual_braille_index)
            
            # COMPREHENSIVE LOGGING with perfect sync verification
            remaining_patterns = total_displayable - (self.char_info_index + 1)
            self.logger.debug(f"✅ Character {self.char_info_index + 1}/{total_displayable} (Arduino: {arduino_current_index + 1}) - {remaining_patterns} remaining")
            
            # Advance to next character for next timer call
            self.char_info_index += 1
            
            # UPDATE PROGRESS: Update sync tracking
            self.pattern_sync_index = self.char_info_index
            
        else:
            # Safety reset if index becomes invalid
            self.logger.warning(f"Character info index {self.char_info_index} invalid, resetting")
            self.char_info_index = 0
    
    def start_character_info_updates(self):
        """Start automatic character information updates with COMPREHENSIVE Arduino coordination"""
        if not self.current_braille:
            return
            
        # CRITICAL FIX: Prevent double-starting character info timer
        if self.char_info_timer.isActive():
            self.logger.warning("🔤 Character info timer already active - skipping duplicate start")
            return
        
        # COMPREHENSIVE SYNCHRONIZATION: Wait for Arduino to start first
        # Arduino needs head start due to hardware delays (servo movement, serial latency)
        if not getattr(self, 'arduino_started', False):
            self.logger.info("🔤 Waiting for Arduino to start before character info synchronization")
            # Schedule character info to start AFTER Arduino has begun
            QTimer.singleShot(self.CHARACTER_INFO_DELAY_START, self._delayed_start_character_info)
            return
        
        self._delayed_start_character_info()
    
    def _delayed_start_character_info(self):
        """Start character info with proper delay synchronization - Real-time mode preferred"""
        try:
            # Notify Arduino controller that character info display is starting
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                self.arduino_controller.start_character_info_display()
                self.logger.info("🔤 Character info protection activated with Arduino")
                
                # Check if Arduino controller has pattern_displayed signal (real-time sync available)
                if hasattr(self.arduino_controller, 'pattern_displayed'):
                    self.logger.info("✅ Real-time sync available - using Arduino pattern_displayed signals")
                    self.update_status("🔄 Real-time Arduino-GUI synchronization active", "success")
                    return  # Skip timer-based updates, use real-time signals instead
            
            # Fallback to timer-based updates if real-time sync not available
            self.logger.info("⚠️ Falling back to timer-based character info updates")
            
            # CRITICAL FIX: Use EXACT same filtering logic as Arduino _prepare_display_patterns
            displayable_chars = []
            displayable_indices = []
            
            for i, char in enumerate(self.current_braille):
                if char.strip():  # EXACT match with Arduino: if char.strip():
                    displayable_chars.append(char)
                    displayable_indices.append(i)
            
            total_displayable = len(displayable_chars)
            
            # SYNCHRONIZED PATTERN TRACKING
            self.pattern_sync_index = 0
            self.char_info_index = 0
            
            if total_displayable > 0:
                # PERFECT SYNC: Show first displayable character immediately (Arduino coordination)
                first_char_pos = displayable_indices[0]
                self.update_character_info(first_char_pos)
                self.char_info_index += 1  # Advance for next timer call
                
                # PERFECT TIMING: Use exact 280ms Arduino synchronization
                if self.char_info_index < total_displayable:
                    self.char_info_timer.start(280)  # EXACT 280ms - perfect Arduino sync
                    self.logger.info(f"🔤 Character info PERFECTLY synchronized: {total_displayable} patterns, 280ms timing")
            else:
                self.logger.warning("No displayable characters found for character info updates")
                
        except Exception as e:
            self.logger.error(f"Character info sync start error: {e}")
    
    def stop_character_info_updates(self):
        """Stop character information updates with Arduino coordination and show final character"""
        self.char_info_timer.stop()
        
        # Notify Arduino controller that character info display is complete
        if hasattr(self, 'arduino_controller') and self.arduino_controller:
            self.arduino_controller.complete_character_info_display()
            self.logger.info("🔤 Character info protection deactivated with Arduino")
        
        # CRITICAL FIX: Show FINAL character info instead of clearing
        if hasattr(self, 'char_info_text') and self.current_braille:
            # Find the last displayable character to show final status
            displayable_chars = [char for char in self.current_braille if char.strip()]
            if displayable_chars:
                last_char = displayable_chars[-1]
                char_info = self.braille_mapper.get_dot_info(last_char)
                
                # Show completion status with final character
                final_info = f"✅ SEQUENCE COMPLETED\n\n"
                final_info += f"Final Character: {char_info['unicode']} (U+{ord(last_char):04X})\n"
                final_info += f"Description: {char_info['description']}\n"
                final_info += f"Raised Dots: {char_info['raised_dots']}\n"
                final_info += f"Pattern: {char_info['pattern']}\n"
                final_info += f"Total Characters Displayed: {len(displayable_chars)}"
                
                self.braille_info_text.clear()
                self.braille_info_text.setPlainText(final_info)
                self.current_char_label.setText(f"Final: {char_info['unicode']} - Sequence Complete")
                
                self.logger.info(f"🏁 Final character displayed: {last_char} - Total: {len(displayable_chars)} patterns")
            else:
                self.char_info_text.clear()
                self.char_info_text.append("Character information updates stopped")
        
        # ENSURE display button is re-enabled when stopping
        if hasattr(self, 'display_button'):
            # Button text handled by unified controls
            # Event handling managed by unified controls
            # Event handling managed by unified controls
            # Play button auto-enabled by update_latest_output()
            self.is_displaying = False
    
    def update_hardware_status(self, status_message: str):
        """Update hardware status from Arduino controller"""
        self.update_status(status_message, "info")
    
    def on_display_started(self):
        """Handle display started event - COMPREHENSIVE synchronization with hardware timing"""
        self.update_status("🎯 Hardware display started", "success")
        
        # COMPREHENSIVE SYNCHRONIZATION: Arduino has started, now coordinate character info
        self.arduino_started = True
        
        # CRITICAL TIMING: Start character info after calculated delay to compensate for hardware lag
        # Arduino servo movement + serial latency requires character info to wait for proper sync
        self.logger.info(f"🔤 Arduino started - scheduling character info with {self.CHARACTER_INFO_DELAY_START}ms delay")
        
        # Start character info with optimal delay for perfect synchronization
        QTimer.singleShot(self.CHARACTER_INFO_DELAY_START, self._delayed_start_character_info)
        
        self.logger.info("🔄 COMPREHENSIVE SYNC: Arduino active, character info will start with calculated delay")
    
    def on_display_stopped(self):
        """Handle display stopped event with synchronized character info stopping and button reset"""
        self.update_status("⏹️ Hardware display completed", "info")
        
        # Mark display as finished
        self.is_displaying = False
        
        # CRITICAL FIX: Stop character info when servo display stops for proper synchronization
        self.stop_character_info_updates()
        self.logger.info("🔤 Character info updates stopped - synchronized with servo display completion")
        
        # CRITICAL FIX: Reset play button to normal state after hardware completion
        if hasattr(self, 'play_button'):
            self.play_button.setText("Play")
            self.play_button.setEnabled(True)
            self.logger.info("▶️ Play button reset to normal state after hardware completion")
    
    def on_pattern_displayed_realtime(self, pattern_index: int, braille_char: str):
        """Handle real-time pattern display from Arduino - PERFECT SYNCHRONIZATION"""
        try:
            # CRITICAL: Stop the timer-based character info updates since we're now using real-time signals
            if hasattr(self, 'char_info_timer') and self.char_info_timer.isActive():
                self.char_info_timer.stop()
                self.logger.debug("✅ Real-time sync activated - timer-based updates disabled")
            
            # PERFECT SYNC: Update character info with the EXACT pattern Arduino just displayed
            # Convert Arduino pattern index to display character index
            if self.current_braille:
                # Filter to match Arduino's exact pattern logic: only displayable characters
                displayable_chars = [char for char in self.current_braille if char.strip()]
                
                # Validate pattern index is within bounds
                if 0 <= pattern_index < len(displayable_chars):
                    # Update character info immediately when Arduino completes the pattern
                    self.update_character_info(pattern_index)
                    
                    # Log perfect synchronization
                    actual_char = displayable_chars[pattern_index]
                    self.logger.debug(f"✅ PERFECT SYNC: Arduino pattern {pattern_index + 1}/{len(displayable_chars)} '{actual_char}' → GUI synced instantly")
                    
                    # Update sync status with completion tracking
                    remaining_patterns = len(displayable_chars) - (pattern_index + 1)
                    if remaining_patterns > 0:
                        self.update_status(f"✅ Pattern {pattern_index + 1}/{len(displayable_chars)}: {actual_char} - {remaining_patterns} remaining", "success")
                    else:
                        self.update_status(f"🏁 Final pattern {pattern_index + 1}/{len(displayable_chars)}: {actual_char} - Sequence complete", "success")
                else:
                    self.logger.warning(f"Pattern index {pattern_index} out of bounds for {len(displayable_chars)} displayable characters")
            
        except Exception as e:
            self.logger.error(f"Real-time pattern display sync error: {e}")
            # FALLBACK: Restart timer-based updates if real-time sync fails
            if hasattr(self, 'char_info_timer') and not self.char_info_timer.isActive():
                self.char_info_timer.start(self.CHARACTER_INFO_INTERVAL)
                self.logger.warning("⚠️ Falling back to timer-based character info updates")
    
    def on_display_started(self):
        """Handle display started event - ENHANCED synchronization with optimized timing"""
        self.update_status("🎯 Hardware display started - Real-time sync active", "success")
        
        # ENHANCED SYNCHRONIZATION: Arduino has started, prepare for real-time coordination
        self.arduino_started = True
        
        # Check if Arduino supports real-time pattern_displayed signals
        if hasattr(self.arduino_controller, 'pattern_displayed'):
            self.logger.info("✅ Real-time Arduino pattern signals available - Using perfect synchronization")
            # Real-time signals will handle character info updates automatically
            # No timer needed - each Arduino pattern will trigger immediate GUI update
        else:
            # FALLBACK: Use timer-based updates with optimized delay
            self.logger.info("⚠️ Real-time signals not available - Using optimized timer synchronization")
            
            # OPTIMIZED TIMING: Start character info with calculated delay for hardware compensation
            # Arduino servo movement (250ms) + communication latency (30ms) = 280ms total
            optimized_delay = 100  # Reduced delay since we optimized servo timing to 280ms
            QTimer.singleShot(optimized_delay, self._delayed_start_character_info)
        
        self.logger.info("🔄 ENHANCED SYNC: Arduino active, character info coordination optimized")
    
    def on_display_stopped(self):
        """Handle display stopped event - COMPREHENSIVE synchronization cleanup"""
        self.update_status("🏁 Hardware display completed - Synchronization complete", "info")
        
        # Mark display as finished
        self.is_displaying = False
        
        # ENHANCED: Ensure character info stops cleanly and shows completion status
        if hasattr(self, 'char_info_timer') and self.char_info_timer.isActive():
            self.char_info_timer.stop()
            self.logger.info("🔤 Timer-based character info stopped - synchronized with servo completion")
        
        # Show final completion status in character info
        self.stop_character_info_updates()
        
        # COMPREHENSIVE: Reset play button to normal state after hardware completion
        if hasattr(self, 'play_button'):
            self.play_button.setText("Play")
            self.play_button.setEnabled(True)
            self.logger.info("▶️ Play button reset to ready state after synchronized completion")
        
        # Check if speech has also finished for complete system reset
        if not self.is_speaking:
            self.logger.info("🎯 Both hardware and speech completed - Full system synchronization achieved")
            self._reset_control_buttons()
        else:
            self.logger.info("Hardware completed, speech still active - Partial synchronization")
        
        self.logger.info("✅ Hardware display synchronization completed successfully")
    
    def update_character_info_independent(self, index: int, char_info: dict):
        """Update character information from hardware display controller"""
        try:
            # Update character display
            unicode_char = char_info.get('unicode', ' ')
            pattern = char_info.get('pattern', '000000')
            raised_dots = char_info.get('raised_dots', [])
            description = char_info.get('description', 'Unknown')
            position = char_info.get('position', index + 1)
            total = char_info.get('total', len(self.current_braille) if self.current_braille else 0)
            
            self.logger.info(f"[INDEPENDENT_CHAR_INFO] Character: '{unicode_char}' at position {position}/{total}")
            
            # Create info text
            info_text = f"Position: {position}/{total}\n"
            info_text += f"Unicode: {unicode_char} (U+{ord(unicode_char):04X})\n"
            info_text += f"Description: {description}\n"
            info_text += f"Pattern: {pattern}\n"
            info_text += f"Raised Dots: {raised_dots if raised_dots else 'None'}\n"
            
            # FORCE Update GUI with repaint
            self.braille_info_text.clear()
            self.braille_info_text.setPlainText(info_text)
            self.braille_info_text.repaint()  # Force visual refresh
            self.braille_info_text.update()   # Force update
            
            self.current_char_label.setText(f"Displaying: {unicode_char} ({position}/{total})")
            self.current_char_label.repaint()  # Force visual refresh
            self.current_char_label.update()   # Force update
            
            self.logger.info(f"[INDEPENDENT_CHAR_INFO] Successfully updated character info display")
            
        except Exception as e:
            self.logger.error(f"[INDEPENDENT_CHAR_INFO] Character info update error: {e}")
            # Fallback display
            self.braille_info_text.setPlainText(f"Error displaying character {index + 1}")
            self.current_char_label.setText("Error in character display")
    
    def on_display_completed(self):
        """Handle completion of independent displays with character info synchronization and button reset"""
        self.is_displaying = False
        
        # CRITICAL FIX: Stop character info updates when hardware display completes
        self.stop_character_info_updates()
        self.logger.info("🔤 Character info updates stopped - synchronized with servo completion")
        
        # CRITICAL FIX: Reset play button to normal state after completion
        if hasattr(self, 'play_button'):
            self.play_button.setText("Play")
            self.play_button.setEnabled(True)
            self.logger.info("▶️ Play button reset to normal state after display completion")
        
        # CRITICAL FIX: Stop button ALWAYS available - never disable
        self.stop_button.setEnabled(True)
        if not self.is_speaking:
            self.logger.info("Hardware display completed - all systems ready for next operation")
            # Reset all control buttons
            self._reset_control_buttons()
        else:
            self.logger.info("Hardware display completed, but speech still running - keeping stop button enabled")
            
        self.current_char_label.setText("Display completed - all systems synchronized")
        self.logger.info("✅ Synchronized Braille display completed successfully")
    

    
    def advance_display(self):
        """Advance to next character in sequence"""
        if not self.is_displaying:
            return
        
        self.display_index += 1
        
        if self.display_index >= len(self.current_braille):
            # Sequence complete
            self.emergency_shutdown()
            QMessageBox.information(self, "Complete", "Full Braille sequence displayed!")
            self.update_status("Full Braille sequence displayed", "success")
        else:
            self.display_current_character()
    def emergency_shutdown(self):
        """Enhanced emergency stop - Comprehensive system shutdown with Arduino auto-reset"""
        try:
            # Show confirmation dialog with user-friendly message
            from PyQt6.QtWidgets import QMessageBox
            reply = QMessageBox.question(
                self, 
                "🛑 Stop System",
                "Are you sure you want to stop all system operations?\n\n"
                "This will:\n"
                "• Stop all servo movements immediately\n"
                "• Auto-reset Arduino connection\n" 
                "• Stop character information updates\n"
                "• Secure hardware in safe position\n\n"
                "The system will be ready to restart after stopping.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            
            if reply != QMessageBox.StandardButton.Yes:
                return
            
            self.logger.info("🛑 EMERGENCY STOP initiated by user")
            self.update_status("🛑 STOPPING SYSTEM - Securing all operations...", "warning")
            
            # Stop all display operations immediately
            self.is_displaying = False
            
            # Stop Arduino auto-reset controller
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                self.arduino_controller.stop_display()
                self.logger.info("✓ Arduino auto-reset controller stopped")
            
            # Stop character info timer
            if hasattr(self, 'char_info_timer'):
                self.char_info_timer.stop()
                self.logger.info("✓ Character info timer stopped")
            
            # Stop any legacy timers
            if hasattr(self, 'display_timer'):
                self.display_timer.stop()
            
            # Clear character information display
            if hasattr(self, 'char_info_text'):
                self.char_info_text.clear()
                self.char_info_text.append("System stopped - Character information cleared")
            
            # Reset display state
            self.char_info_index = 0
            
            # Success message
            success_msg = "✅ System stopped successfully!\n\n"
            success_msg += "All operations secured:\n"
            success_msg += "• Arduino auto-reset completed\n"
            success_msg += "• Character updates stopped\n"
            success_msg += "• Hardware secured\n\n"
            success_msg += "Ready to restart operations."
            
            # Re-enable display button after successful stop
            if hasattr(self, 'display_button') and hasattr(self, 'current_braille') and self.current_braille:
                # Play button auto-enabled by update_latest_output()
                # Button text handled by unified controls
                self.logger.info("✓ Display button re-enabled for restart")
            
            QMessageBox.information(
                self, 
                "✅ System Stopped", 
                success_msg
            )
            
            self.update_status("✅ System stopped - Ready to restart", "success")
            self.logger.info("✅ Emergency shutdown completed successfully")
            
        except Exception as e:
            error_msg = f"❌ Emergency shutdown error: {str(e)}"
            self.logger.error(error_msg)
            self.update_status(error_msg, "error")
            
            # Show error dialog
            QMessageBox.critical(
                self, 
                "❌ Shutdown Error", 
                f"An error occurred during shutdown:\n\n{str(e)}\n\n"
                "The system may need to be restarted manually."
            )
    
    def show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self,
            "About AI-Braille-Translator",
            "AI-Braille-Translator v2.1 - Speech & UEB Edition\n"
            "Advanced accessibility system for visual impairment\n\n"
            "Features:\n"
            "• Unified English Braille (UEB) Grade 2 translation\n"
            "• Integrated speech accessibility (TTS/STT)\n"
            "• Arduino tactile display with servo optimization\n"
            "• Gemma3 AI-powered document processing\n"
            "• Multi-format support (PDF/DOCX/TXT/MD)\n"
            "• Unified speech & hardware control system\n"
            "• Liblouis-compatible Braille standards\n\n"
            "Research Project - Universiti Malaya 2025\n"
            "Master of Artificial Intelligence Programme"
        )
    
    # Speech Functionality Methods
    def start_speech_recognition(self):
        """Start speech recognition for question input"""
        if not self.speech_handler or not self.speech_handler.is_engine_available():
            QMessageBox.warning(
                self, 
                "Speech Not Available", 
                "Speech recognition is not available.\n\n"
                "Please install required packages:\n"
                "pip install SpeechRecognition pyttsx3 pyaudio"
            )
            return
        
        # Disable button during recognition
        self.speech_button.setEnabled(False)
        self.speech_button.setText("...")
        
        # FAILSAFE: Always re-enable button after 10 seconds maximum
        QTimer.singleShot(10000, self._force_speech_button_reset)
        
        # Start listening
        self.speech_handler.start_listening()
        
        # Show status message
        self.update_status("Listening for speech...", "processing")
    
    def on_speech_recognized(self, text: str):
        """Handle successful speech recognition"""
        # Insert recognized text into question field
        self.question_edit.setText(text)
        
        # Re-enable speech button
        self.speech_button.setEnabled(True)
        self.speech_button.setText("🎤")
        
        # Show success status
        self.update_status(f"Speech recognized: {text[:30]}...", "success")
        
        # Auto-focus on ask button for easy activation
        self.ask_button.setFocus()
    
    def on_speech_error(self, error_msg: str):
        """Handle speech recognition errors"""
        # Re-enable speech button
        self.speech_button.setEnabled(True)
        self.speech_button.setText("🎤")
        
        # Show error status
        self.update_status(f"Speech error: {error_msg}", "error")
        
        # Optional: Show error dialog for user feedback
        if "timeout" not in error_msg.lower():
            QMessageBox.warning(self, "Speech Recognition Error", error_msg)
    
    def on_speech_status(self, status_msg: str):
        """Handle speech recognition status updates"""
        self.update_status(status_msg, "processing")
        
        # ALWAYS re-enable speech button on ANY status completion
        if any(keyword in status_msg.lower() for keyword in ['error', 'failed', 'timeout', 'stopped', 'completed', 'listening']):
            self.speech_button.setEnabled(True)
            self.speech_button.setText("🎤")
    
    def _force_speech_button_reset(self):
        """Failsafe method to always re-enable speech button"""
        self.speech_button.setEnabled(True)
        self.speech_button.setText("🎤")
        self.logger.info("🔄 Speech button failsafe reset triggered")
    
    def on_tts_finished(self):
        """Handle text-to-speech completion with proper button reset"""
        self.update_status("Speech output completed", "success")
        self.logger.info("✓ TTS finished - resetting system state")
        
        # Clear play in progress flag
        self.play_in_progress = False
        
        # Reset operation states
        self.is_speaking = False
        self.speech_paused = False
        
        # CRITICAL FIX: Reset play button to normal state after TTS completion
        if hasattr(self, 'play_button'):
            self.play_button.setText("Play")
            self.play_button.setEnabled(True)
            self.logger.info("▶️ Play button reset after TTS completion")
        
        # CRITICAL FIX: Stop button ALWAYS available - never disable
        self.stop_button.setEnabled(True)
        
        # Check if hardware display is still running
        if not self.is_displaying:
            self.logger.info("Speech completed - system ready for new operations")
            self.update_status("Ready for new operations", "success")
            # Reset all buttons if nothing else is running
            self._reset_control_buttons()
        else:
            self.logger.info("Speech completed, but hardware display still running")
    
    def _reset_play_button_after_completion(self):
        """Reset play button to proper state after operation completion"""
        try:
            # Reset button text and state
            self.play_button.setText("Play")
            
            # Enable play button if we have content and systems are available
            has_content = bool(self.latest_output or self.current_summary or self.current_answer)
            has_speech = self.speech_handler and self.speech_handler.is_engine_available()
            has_hardware = self.serial_manager and self.serial_manager.is_connected()
            
            # Enable play if we have content and at least one output method
            if has_content and (has_speech or has_hardware):
                self.play_button.setEnabled(True)
                self.logger.info("✓ Play button enabled - ready for new operations")
            else:
                self.play_button.setEnabled(False)
                self.logger.info("Play button disabled - missing content or output methods")
                
        except Exception as e:
            self.logger.error(f"Error resetting play button: {e}")
            # Ensure button is at least enabled for user interaction
            self.play_button.setEnabled(True)
            self.play_button.setText("Play")
    
    def update_latest_output(self, text: str, output_type: str):
        """Update latest output for TTS and track changes - automatically play when ready"""
        self.latest_output = text
        
        # Enable play button when new content is available and speech/hardware ready
        if (self.speech_handler and self.speech_handler.is_engine_available()) or \
           (self.serial_manager and self.serial_manager.is_connected()):
            self.play_button.setEnabled(True)
            self.logger.info(f"✓ Play button enabled for {output_type}")
            
        # ENHANCED AUTO-PLAY: Automatically start speech and display for summary and answer outputs
        if output_type in ["summary", "answer"]:
            # Ensure any previous auto-play timer is stopped
            if hasattr(self, 'auto_play_timer'):
                self.auto_play_timer.stop()
                
            # Create or reuse auto-play timer
            if not hasattr(self, 'auto_play_timer'):
                self.auto_play_timer = QTimer()
                self.auto_play_timer.setSingleShot(True)
                self.auto_play_timer.timeout.connect(self._trigger_auto_play)
            
            # Store the output type for the trigger
            self.pending_auto_play_type = output_type
            
            # Start timer for reliable auto-play
            self.auto_play_timer.start(750)  # Slightly longer delay for stability
            self.logger.info(f"🔄 Auto-play timer started for {output_type} (750ms)")
            
        # Log output update for debugging
        self.logger.info(f"✓ UEB Grade 2 {output_type} ready: {len(text)} chars - auto-play scheduled")
    
    def _trigger_auto_play(self):
        """Trigger auto-play with enhanced checking"""
        try:
            if hasattr(self, 'pending_auto_play_type'):
                output_type = self.pending_auto_play_type
                
                # Double-check that we have content and systems are ready
                if self.latest_output and (
                    (self.speech_handler and self.speech_handler.is_engine_available()) or
                    (self.serial_manager and self.serial_manager.is_connected())
                ):
                    self.logger.info(f"🎯 Triggering auto-play for {output_type}")
                    self.start_speech_and_display()
                else:
                    self.logger.warning(f"Auto-play aborted for {output_type} - systems not ready")
                
                # Clean up
                if hasattr(self, 'pending_auto_play_type'):
                    delattr(self, 'pending_auto_play_type')
                    
        except Exception as e:
            self.logger.error(f"Error in auto-play trigger: {e}")
    
    def _trigger_immediate_tts(self, text: str, content_type: str):
        """Trigger immediate TTS for summary and answer content"""
        try:
            if not text or not text.strip():
                self.logger.warning(f"Empty {content_type} text for TTS")
                return
            
            # Force TTS initialization if needed
            if not self.speech_handler:
                self.logger.info("🔄 Initializing speech handler for immediate TTS")
                self.speech_handler = SpeechHandler()
            
            # Check TTS availability and force init if needed
            if not self.speech_handler.is_engine_available():
                self.logger.info(f"🔄 Force-initializing TTS engine for {content_type}")
                if self.speech_handler._initialize_tts_engine():
                    self.logger.info("✓ TTS engine force-initialized successfully")
                else:
                    self.logger.warning(f"⚠️ TTS engine initialization failed for {content_type}")
                    return
            
            # Immediate TTS trigger - use blocking mode for reliability
            self.logger.info(f"🔊 IMMEDIATE TTS: {content_type} - {text[:50]}...")
            success = self.speech_handler.speak_for_gui(text, content_type)
            
            if success:
                self.logger.info(f"✓ {content_type} TTS completed successfully")
                self.is_speaking = False  # Reset speaking state
            else:
                self.logger.warning(f"⚠️ {content_type} TTS failed to start")
                
        except Exception as e:
            self.logger.error(f"Error in immediate TTS trigger for {content_type}: {e}")
    
    def start_speech_and_display(self):
        """
        Start both TTS and hardware display with comprehensive state management.
        
        Implements proper operation sequencing by stopping all current activities
        before initiating new speech and tactile display operations. Ensures
        system integrity and prevents conflicts between concurrent operations.
        
        State Management Features:
        - Stops all current speech operations before proceeding
        - Halts hardware display patterns and resets servos to neutral
        - Cancels pending countdown timers and worker operations
        - Validates system readiness before initiating new operations
        - Implements 3-second countdown for user feedback and preparation
        
        Operation Sequence:
        1. Stop all current operations (speech, hardware, timers)
        2. Validate system readiness (speech handler, hardware connection)
        3. Determine priority content (answer > summary)
        4. Initialize 3-second countdown with user feedback
        5. Execute synchronized speech and tactile display
        
        Error Handling:
        - Graceful recovery from component failures
        - Comprehensive logging for troubleshooting
        - UI state preservation during error conditions
        """
        # COMPREHENSIVE STATE MANAGEMENT - Stop all current operations first
        self.logger.info("🛑 Initiating comprehensive state management - stopping all operations")
        self._stop_all_current_operations()
        
        # PREVENT MULTIPLE SIMULTANEOUS ACTIVATIONS
        if hasattr(self, 'play_in_progress') and self.play_in_progress:
            self.logger.warning("Play operation already in progress - system state managed")
            return
            
        # Set operation flag to prevent conflicts
        self.play_in_progress = True
        
        try:
            # Validate system readiness for new operations
            if not self._check_speech_and_hardware_ready():
                self.play_in_progress = False
                return
            
            # Determine priority content for operation
            text_to_speak = ""
            braille_to_display = ""
            
            # Priority order: current answer > current summary > widget content
            if self.current_answer and self.current_answer_braille:
                text_to_speak = self.current_answer
                braille_to_display = self.current_answer_braille
                output_type = "answer"
                self.logger.info("🎯 Prioritizing answer content for speech and display")
            elif self.current_summary and self.current_braille:
                text_to_speak = self.current_summary
                braille_to_display = self.current_braille
                output_type = "summary"
                self.logger.info("📄 Using summary content for speech and display")
            elif hasattr(self, 'answer_text_edit') and self.answer_text_edit.toPlainText().strip():
                # FALLBACK: Check widget content if variables are empty
                text_to_speak = self.answer_text_edit.toPlainText().strip()
                if hasattr(self, 'braille_unicode_edit') and self.braille_unicode_edit.toPlainText().strip():
                    braille_to_display = self.braille_unicode_edit.toPlainText().strip()
                else:
                    braille_to_display = ""
                output_type = "answer_widget"
                self.logger.info("📱 Using answer widget content for speech and display")
            elif hasattr(self, 'summary_text_edit') and self.summary_text_edit.toPlainText().strip():
                # FALLBACK: Check summary widget content
                text_to_speak = self.summary_text_edit.toPlainText().strip()
                if hasattr(self, 'braille_unicode_edit') and self.braille_unicode_edit.toPlainText().strip():
                    braille_to_display = self.braille_unicode_edit.toPlainText().strip()
                else:
                    braille_to_display = ""
                output_type = "summary_widget"
                self.logger.info("📱 Using summary widget content for speech and display")
            else:
                # Enhanced debugging for content availability
                self.logger.warning(f"Content check failed:")
                self.logger.warning(f"  current_answer: {bool(self.current_answer)} (len: {len(self.current_answer) if self.current_answer else 0})")
                self.logger.warning(f"  current_answer_braille: {bool(self.current_answer_braille)} (len: {len(self.current_answer_braille) if self.current_answer_braille else 0})")
                self.logger.warning(f"  current_summary: {bool(self.current_summary)} (len: {len(self.current_summary) if self.current_summary else 0})")
                self.logger.warning(f"  current_braille: {bool(self.current_braille)} (len: {len(self.current_braille) if self.current_braille else 0})")
                
                QMessageBox.information(
                    self, 
                    "No Content Available", 
                    "No content available for speech and tactile display.\n\n"
                    "Please generate a document summary or ask a question first."
                )
                self.play_in_progress = False
                return
            
            # Store content for countdown and execution phases
            self.pending_speech_text = text_to_speak
            self.pending_braille_text = braille_to_display
            self.pending_output_type = output_type
            
            # ENHANCED DEBUGGING: Log exactly what will be spoken
            self.logger.info(f"🔊 SPEECH CONTENT READY: '{text_to_speak[:100]}...' (len: {len(text_to_speak)})")
            self.logger.info(f"⠿ BRAILLE CONTENT READY: '{braille_to_display[:50]}...' (len: {len(braille_to_display)})")
            
            # Initiate countdown sequence for user preparation
            self._start_countdown()
            
        except Exception as e:
            self.logger.error(f"Error in start_speech_and_display: {e}")
            self.play_in_progress = False
    
    def _stop_all_current_operations(self):
        """
        Comprehensive operation stopping system for proper state management.
        
        Systematically stops all concurrent operations to ensure clean state
        before initiating new activities. Prevents conflicts and ensures
        system stability during operation transitions.
        
        Operations Stopped:
        - Text-to-speech synthesis and audio playback
        - Hardware tactile display patterns and servo movements
        - Background countdown timers and UI update cycles
        - Worker thread operations and file processing
        - Arduino communication and pattern transmission
        
        Safety Features:
        - Graceful error handling for each component
        - Preserves system state integrity
        - Maintains UI responsiveness during stopping sequence
        - Comprehensive logging for operation tracking
        """
        try:
            self.logger.info("🛑 Comprehensive operation stopping initiated")
            
            # 1. STOP SPEECH OPERATIONS
            if self.speech_handler and self.speech_handler.is_speaking:
                self.speech_handler.stop_speech()
                self.logger.info("🔇 Speech synthesis stopped")
            
            # 2. STOP HARDWARE DISPLAY OPERATIONS (Using correct method name)
            if self.arduino_controller:
                # Stop current pattern display (this method includes servo reset to neutral)
                self.arduino_controller.stop_display()
                self.logger.info("🔧 Hardware display stopped with automatic servo reset")
            
            # 3. STOP COUNTDOWN TIMERS
            if hasattr(self, 'countdown_timer') and self.countdown_timer.isActive():
                self.countdown_timer.stop()
                self.logger.info("⏱️ Countdown timer stopped")
            
            # 4. STOP WORKER THREAD OPERATIONS
            if hasattr(self, 'worker_thread') and self.worker_thread and self.worker_thread.isRunning():
                self.worker_thread.quit()
                self.worker_thread.wait(1000)  # Wait max 1 second for graceful shutdown
                self.logger.info("🧵 Worker thread operations stopped")
            
            # 5. RESET SYSTEM STATES
            self.is_speaking = False
            self.speech_paused = False
            if hasattr(self, 'play_in_progress'):
                self.play_in_progress = False
            
            # 6. UPDATE UI STATES - ENHANCED STOP BUTTON MANAGEMENT
            self.play_button.setEnabled(True)
            self.play_button.setText("Play")
            
            # Ensure stop button stays enabled for future operations
            # Using QTimer to delay re-enabling to prevent double-clicks
            QTimer.singleShot(200, lambda: self.stop_button.setEnabled(True))
            
            # 7. RESET CHARACTER DISPLAY
            if hasattr(self, 'current_char_label'):
                self.current_char_label.setText("Ready for new operation...")
            
            self.logger.info("✅ All operations stopped successfully - system ready for new operation")
            
        except Exception as e:
            self.logger.error(f"Error during comprehensive operation stopping: {e}")
            # Ensure play_in_progress is reset even if stopping fails
            if hasattr(self, 'play_in_progress'):
                self.play_in_progress = False
    
    def _clear_previous_outputs(self):
        """Minimal clear operation - only stop speech, no hardware interference"""
        try:
            # MINIMAL CLEAR: Only stop current speech if running
            if self.speech_handler and self.speech_handler.is_speaking:
                self.speech_handler.stop_speech()
                self.logger.info("🔄 Previous speech stopped")
            
            # DON'T touch hardware - let it continue or be handled separately
            # DON'T reset servos here to avoid interference
            
            # Stop countdown if running
            if self.countdown_timer.isActive():
                self.countdown_timer.stop()
            
            # Only reset speech states
            self.is_speaking = False
            self.speech_paused = False
            
            self.logger.info("Previous outputs cleared (minimal - speech only)")
        except Exception as e:
            self.logger.error(f"Error in minimal clear: {e}")
    
    def _start_countdown(self):
        """Start 3-second countdown before activating speech and display"""
        self.countdown_value = 3
        self.countdown_timer.start(1000)  # 1 second intervals
        self.update_status(f"🕒 Starting in {self.countdown_value} seconds...", "processing")
        
        # Update button states during countdown
        self.play_button.setEnabled(False)
        self.play_button.setText("Starting...")
        # Pause button removed - simplified control
        self.stop_button.setEnabled(True)  # Allow stopping during countdown
        
        # Reset character info display
        self.current_char_label.setText("Preparing UEB Grade 2 display...")
    
    def _countdown_tick(self):
        """Handle countdown timer ticks"""
        self.countdown_value -= 1
        
        if self.countdown_value > 0:
            self.update_status(f"🕒 Starting in {self.countdown_value} seconds...", "processing")
        else:
            # Countdown finished, start actual speech and display
            self.countdown_timer.stop()
            self._execute_speech_and_display()
    
    def _execute_speech_and_display(self):
        """Execute the actual speech and display after countdown with servo reset"""
        try:
            # Update UI state
            self.is_speaking = True
            self.speech_paused = False
            self.play_button.setEnabled(False)
            self.play_button.setText("Playing...")
            # Pause button removed - simplified control
            self.stop_button.setEnabled(True)
            
            # Reset character info display
            self.current_char_label.setText("Resetting servos then starting UEB Grade 2 display...")
            
            # SERVO RESET FIRST: Reset all servos to neutral position before starting
            if self.arduino_controller:
                self.logger.info("🔄 Resetting servos to neutral before starting display")
                # Send neutral commands to reset servos
                neutral_pattern = "000000"  # All servos to 0 degrees
                servo_commands = self.arduino_controller._convert_to_servo_commands(neutral_pattern)
                self.arduino_controller._send_raw_servo_commands(servo_commands)
                # Wait for servos to reset
                QTimer.singleShot(500, self._start_actual_display)
            else:
                # No hardware, start speech only
                self._start_speech_only()
            
        except Exception as e:
            self.logger.error(f"Error executing speech and display: {e}")
            self.update_status("Failed to start speech and display", "error")
            self._reset_control_buttons()
    
    def _start_actual_display(self):
        """Start actual display after servo reset with proper synchronization"""
        try:
            self.current_char_label.setText("Starting synchronized UEB Grade 2 display...")
            
            # Start hardware display FIRST and wait for confirmation
            if self.arduino_controller and self.pending_braille_text:
                self.logger.info(f"Starting hardware display for {len(self.pending_braille_text)} characters")
                self.arduino_controller.start_continuous_display(self.pending_braille_text)
                
                # CRITICAL FIX: Wait longer for hardware to be fully ready before starting character info
                QTimer.singleShot(1200, self._start_character_info_when_ready)  # Increased from 800ms
                self.logger.info("Hardware display started - character info will start when hardware is ready")
            else:
                self.logger.warning(f"Hardware not started - controller: {bool(self.arduino_controller)}, text: {bool(self.pending_braille_text)}")
                # No hardware, start character info immediately
                self.start_character_info_updates()
            
            # Start speech AFTER hardware initialization with proper delay
            if self.speech_handler and self.pending_speech_text:
                self.logger.info(f"🔊 STARTING TTS: '{self.pending_speech_text[:100]}...' (len: {len(self.pending_speech_text)})")
                
                # Start speech in background thread to avoid blocking
                def start_speech_async():
                    try:
                        success = self.speech_handler.speak_text(self.pending_speech_text, blocking=False)
                        if success:
                            self.logger.info("✓ TTS started successfully in background")
                        else:
                            self.logger.warning("⚠️ TTS failed to start")
                    except Exception as e:
                        self.logger.error(f"Error starting TTS: {e}")
                
                # Start speech with slight delay to ensure hardware is running
                QTimer.singleShot(300, start_speech_async)
            else:
                self.logger.warning(f"Speech not started - handler: {bool(self.speech_handler)}, text: {bool(self.pending_speech_text)}")
            
        except Exception as e:
            self.logger.error(f"Error starting actual display: {e}")
            self.update_status("Failed to start display", "error")
            self._reset_control_buttons()
    
    def _start_character_info_when_ready(self):
        """Start character info only when hardware is confirmed ready"""
        try:
            # Verify hardware is actually running before starting character info
            if self.arduino_controller and hasattr(self.arduino_controller, 'is_displaying') and self.arduino_controller.is_displaying:
                self.logger.info("🔤 Hardware confirmed ready - starting character info display")
                self.start_character_info_updates()
            elif self.arduino_controller:
                # Hardware might still be initializing - wait a bit more
                self.logger.info("🔤 Hardware still initializing - waiting longer...")
                QTimer.singleShot(500, self._start_character_info_when_ready)  # Retry after 500ms
            else:
                # No hardware - proceed with character info anyway
                self.logger.info("🔤 No hardware detected - starting character info without sync")
                self.start_character_info_updates()
                
        except Exception as e:
            self.logger.error(f"Error starting character info when ready: {e}")
            # Fallback - start character info anyway
            self.start_character_info_updates()
    
    def _start_speech_only(self):
        """Start speech only when no hardware available"""
        try:
            if self.speech_handler and self.pending_speech_text:
                # Clean and verify the text content
                clean_text = self.pending_speech_text.strip()
                if not clean_text:
                    self.logger.error("❌ PENDING_SPEECH_TEXT IS EMPTY AFTER CLEANING!")
                    return
                
                self.logger.info(f"🔊 STARTING TTS-ONLY: '{clean_text[:100]}...' (len: {len(clean_text)})")
                
                # CRITICAL FIX: Use blocking mode for TTS-only to ensure immediate execution
                result = self.speech_handler.speak_text(clean_text, blocking=True)
                self.logger.info(f"🔊 TTS-ONLY RESULT: {result}")
                
                if not result:
                    # Fallback: Try test audio to verify engine
                    self.logger.warning("TTS-only failed, testing engine...")
                    test_result = self.speech_handler.test_audio_output()
                    self.logger.info(f"🔊 TTS ENGINE TEST RESULT: {test_result}")
                
            else:
                self.logger.warning(f"TTS-only not started - handler: {bool(self.speech_handler)}, text length: {len(self.pending_speech_text) if self.pending_speech_text else 0}")
                if not self.pending_speech_text:
                    self.logger.error("❌ PENDING_SPEECH_TEXT IS EMPTY IN TTS-ONLY!")
            
            self.update_status(f"Playing {self.pending_output_type} with speech only", "processing")
            
        except Exception as e:
            self.logger.error(f"Error starting speech only: {e}")
            self.update_status("Failed to start speech", "error")
            self._reset_control_buttons()
    
    def pause_speech_and_display(self):
        """Pause both TTS and hardware display at exact moment clicked"""
        # If countdown is active, cancel it
        if self.countdown_timer.isActive():
            self.countdown_timer.stop()
            self.update_status("Countdown cancelled", "warning")
            self._reset_control_buttons()
            return
        
        if self.speech_paused:
            # Resume from where we left off
            self.speech_paused = False
            self.pause_button.setText("Pause")
            self.pause_button.setEnabled(True)
            self.stop_button.setEnabled(True)
            
            # Resume speech and display from exact position
            self._resume_speech_and_display()
            self.update_status("Resumed from pause position", "processing")
        else:
            # Pause at exact moment - capture current positions
            self.speech_paused = True
            self.pause_button.setText("Resume")
            
            # Pause speech and hardware at current position
            QTimer.singleShot(0, self._immediate_pause_operations)
            
            self.update_status("Paused at current position", "warning")
    
    def _immediate_pause_operations(self):
        """Immediate pause operations in background"""
        try:
            if self.speech_handler:
                self.speech_handler.pause_speech()  # Use new pause method
            
            if self.arduino_controller:
                self.arduino_controller.stop_display()
        except Exception as e:
            self.logger.error(f"Error during pause: {e}")
    
    def _resume_speech_and_display(self):
        """Resume speech and display from pause"""
        try:
            self.speech_paused = False
            self.pause_button.setText("Pause")
            
            # Resume speech from where it left off
            if self.speech_handler:
                self.speech_handler.resume_speech()
            
            # Restart hardware display (Arduino doesn't support pause/resume)
            if self.arduino_controller and self.current_braille:
                self.arduino_controller.start_continuous_display(self.current_braille)
                # Restart character info updates to sync with hardware
                self.start_character_info_updates()
            
            self.update_status("Speech and display resumed", "success")
        except Exception as e:
            self.logger.error(f"Error during resume: {e}")
            self.update_status("Resume operation failed", "error")
    
    def emergency_stop_all_operations(self):
        """
        Emergency stop - Gentle termination allowing restart
        
        Provides controlled shutdown with restart capability:
        - Safely stops all hardware operations
        - Gracefully terminates speech synthesis
        - Stops timers and operations
        - Preserves system state for restart
        - Allows play button to work again
        """
        self.logger.info("Emergency stop activated - graceful shutdown")
        
        # UI feedback
        self.update_status("Stopping operations...", "info")
        
        try:
            # 1. Graceful hardware shutdown
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                try:
                    self.arduino_controller.emergency_stop_requested = False  # Don't lock it permanently
                    self.arduino_controller.stop_display()
                    # Send neutral position
                    if hasattr(self.arduino_controller, 'serial_manager') and self.arduino_controller.serial_manager:
                        neutral_angles = [0, 0, 0, 0, 0, 0]
                        self.arduino_controller.serial_manager.send_servo_angles(neutral_angles)
                    self.logger.debug("Hardware stopped gracefully")
                except Exception as e:
                    self.logger.debug(f"Hardware stop: {e}")
                
            # 2. Graceful speech termination
            if hasattr(self, 'speech_handler') and self.speech_handler:
                try:
                    self.speech_handler.stop_speaking()
                    self.speech_handler.is_speaking = False
                    self.logger.debug("Speech stopped gracefully")
                except Exception as e:
                    self.logger.debug(f"Speech stop: {e}")
                
            # 3. Stop timers
            timer_attributes = ['char_info_timer', 'character_timer', 'auto_play_timer']
            for timer_name in timer_attributes:
                if hasattr(self, timer_name):
                    timer = getattr(self, timer_name)
                    if isinstance(timer, QTimer) and timer.isActive():
                        timer.stop()
                        
            # 4. Reset operation flags (but preserve system readiness)
            self.is_speaking = False
            self.is_displaying = False
            self.play_in_progress = False
            self.speech_paused = False
            
            # 5. Reset UI to ready state (not disabled)
            if hasattr(self, 'play_button'):
                self.play_button.setText("Play")
                self.play_button.setEnabled(True)  # Keep enabled for restart
            if hasattr(self, 'stop_button'):
                self.stop_button.setEnabled(True)
                
            # 6. Clear pending operations
            self.pending_auto_play = False
            self.pending_auto_play_type = None
            
            self.logger.debug("Emergency stop completed gracefully")
            self.update_status("Operations stopped - ready to play again", "success")
            
        except Exception as e:
            self.logger.warning(f"Stop operation: {e}")
            self.update_status("Operations stopped", "info")
            
        # Ensure all buttons remain functional
        if hasattr(self, 'play_button'):
            self.play_button.setEnabled(True)
        if hasattr(self, 'stop_button'):
            self.stop_button.setEnabled(True)

    def stop_speech_and_display(self):
        """Legacy stop function - redirects to emergency stop"""
        self.emergency_stop_all_operations()
    
    def _immediate_servo_emergency_reset(self):
        """IMMEDIATE emergency servo reset for stop button"""
        try:
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                self.logger.info("⚡ IMMEDIATE EMERGENCY SERVO RESET")
                self.arduino_controller.stop_display()  # Stop immediately
                
                # Reset to neutral position immediately
                neutral_pattern = "000000"
                if hasattr(self.arduino_controller, 'serial_manager') and self.arduino_controller.serial_manager:
                    self.arduino_controller.serial_manager.send_pattern(neutral_pattern)
                
                self.logger.info("⚡ Emergency servo reset completed")
            else:
                self.logger.warning("⚠️ Arduino controller not available for emergency reset")
        except Exception as e:
            self.logger.error(f"Emergency servo reset error: {e}")
    
    def _enhanced_comprehensive_stop_operations(self):
        """
        ENHANCED comprehensive background operation stopping with servo coordination.
        
        Performs thorough system cleanup while maintaining UI responsiveness.
        CRITICAL FIX: Implements proper servo reset coordination after ALL
        display on hardware and TTS are done, or when new output performs
        reset first before doing new ones.
        """
        try:
            self.logger.info("🔄 Executing ENHANCED comprehensive background stop operations")
            
            # Use existing comprehensive stopping system
            self._stop_all_current_operations()
            
            # ENHANCED: Additional cleanup for user-initiated stops
            if hasattr(self, 'countdown_timer') and self.countdown_timer.isActive():
                self.countdown_timer.stop()
                self.logger.info("⏱️ User stop: Countdown timer terminated")
            
            # Stop character information updates
            self.stop_character_info_updates()
            
            # CRITICAL: ENHANCED servo reset coordination
            self._perform_enhanced_servo_reset_coordination()
            
            # Update character display for user feedback
            if hasattr(self, 'current_char_label'):
                self.current_char_label.setText("Operations stopped - system ready")
            
            # CRITICAL: Ensure stop button remains ALWAYS available
            self.stop_button.setEnabled(True)
            
            # Completion feedback with delay for visual confirmation
            QTimer.singleShot(100, lambda: self.update_status("All operations stopped successfully", "success"))
            
        except Exception as e:
            self.logger.error(f"Error during ENHANCED comprehensive stop operations: {e}")
            # CRITICAL: Ensure stop button remains available even on error
            self.stop_button.setEnabled(True)
            # Ensure user gets feedback even if stopping encounters issues
            QTimer.singleShot(100, lambda: self.update_status("Stop completed with minor issues", "warning"))
    
    def _perform_enhanced_servo_reset_coordination(self):
        """
        ENHANCED servo reset coordination as requested:
        - Reset servos AFTER all display on hardware and TTS are done
        - OR perform reset FIRST before doing new operations
        """
        try:
            self.logger.info("🤖 Performing ENHANCED servo reset coordination...")
            
            # Check if any hardware display or TTS operations are active
            hardware_active = self.is_displaying if hasattr(self, 'is_displaying') else False
            tts_active = self.is_speaking if hasattr(self, 'is_speaking') else False
            
            if hardware_active or tts_active:
                self.logger.info(f"📋 Operations still active - Hardware: {hardware_active}, TTS: {tts_active}")
                self.logger.info("🕐 Scheduling servo reset after all operations complete...")
                
                # Schedule servo reset to happen after operations complete
                QTimer.singleShot(500, self._execute_enhanced_servo_reset)
            else:
                self.logger.info("✅ All operations complete - executing immediate servo reset")
                self._execute_enhanced_servo_reset()
                
        except Exception as e:
            self.logger.error(f"Enhanced servo reset coordination error: {e}")
    
    def _execute_enhanced_servo_reset(self):
        """Execute ENHANCED servo reset after all operations are complete"""
        try:
            if hasattr(self, 'arduino_controller') and self.arduino_controller:
                self.logger.info("🔄 Executing servo reset after all operations complete")
                self.arduino_controller.stop_display()  # FIXED: Use correct method
                self.logger.info("✅ Enhanced servo reset completed")
            else:
                self.logger.warning("⚠️ Arduino controller not available for servo reset")
        except Exception as e:
            self.logger.error(f"Enhanced servo reset execution error: {e}")
    
    def _reset_control_buttons(self):
        """
        ENHANCED reset control button states for immediate user feedback.
        
        CRITICAL FIX: Ensures stop button is NEVER greyed out - always available
        for user control during any operation type (summary, answer, hardware, TTS).
        """
        try:
            # CRITICAL: ALWAYS keep stop button enabled for user control
            self.stop_button.setEnabled(True)
            
            # CRITICAL FIX: Reset play button to normal state
            if hasattr(self, 'play_button'):
                self.play_button.setText("Play")
                self.play_button.setEnabled(True)
                self.logger.info("▶️ Play button reset to 'Play' state")
            
            # Reset other buttons to default state
            if hasattr(self, 'display_button'):
                self.display_button.setEnabled(True)
            
            # Reset display flags
            self.is_displaying = False
            self.is_speaking = False
            
            self.logger.info("🔄 All control buttons reset - stop button ALWAYS available, play button ready")
            
        except Exception as e:
            self.logger.error(f"Error resetting control buttons: {e}")
            # Ensure critical buttons are available even on error
            self.stop_button.setEnabled(True)
            if hasattr(self, 'play_button'):
                self.play_button.setText("Play")
                self.play_button.setEnabled(True)
            
    def _reset_control_buttons_enhanced(self):
        """Enhanced control button reset with servo coordination
        
        CRITICAL FIX: Ensures stop button is NEVER greyed out - always available
        for user control during any operation type (summary, answer, hardware, TTS).
        """
        self.is_speaking = False
        self.speech_paused = False
        
        # Enable play button if we have content AND hardware is connected OR speech is available
        has_content = bool(self.latest_output or self.current_summary or self.current_answer)
        has_speech = self.speech_handler and self.speech_handler.is_engine_available()
        has_hardware = self.serial_manager and self.serial_manager.is_connected()
        
        # Enable play if we have content and at least speech OR hardware available
        if has_content and (has_speech or has_hardware):
            self.play_button.setEnabled(True)
        else:
            self.play_button.setEnabled(False)
            
        self.play_button.setText("Play")
        # Pause button removed - simplified control
        # Stop button ALWAYS available - removed disabling
    
    def _check_speech_and_hardware_ready(self):
        """Check if both speech and hardware are ready with enhanced logging and TTS force initialization"""
        speech_ready = self.speech_handler and self.speech_handler.is_engine_available()
        hardware_ready = self.serial_manager and self.serial_manager.is_connected()
        
        # CRITICAL FIX: Force TTS initialization if not available
        if not speech_ready and self.speech_handler:
            self.logger.info("🔄 TTS not ready - attempting force initialization")
            if self.speech_handler._initialize_tts_engine():
                speech_ready = True
                self.logger.info("✓ TTS force-initialized successfully")
            else:
                # Create new speech handler if current one failed
                try:
                    from ..utils.speech_handler import SpeechHandler
                    self.speech_handler = SpeechHandler()
                    if self.speech_handler._initialize_tts_engine():
                        speech_ready = True
                        self.logger.info("✓ TTS recreated and initialized successfully")
                except Exception as e:
                    self.logger.error(f"TTS recreation failed: {e}")
        
        self.logger.info(f"System readiness check: Speech={speech_ready}, Hardware={hardware_ready}")
        
        # RELAXED CHECK: Allow operation if either speech OR hardware is available, or force speech
        if not speech_ready and not hardware_ready:
            QMessageBox.warning(
                self, 
                "System Not Ready", 
                "Neither speech nor hardware is available.\n\n"
                "Please check system setup or try again."
            )
            return False
            
        if not speech_ready:
            # Only log this once per session to avoid spam
            if not hasattr(self, '_speech_warning_logged'):
                self.logger.info("ℹ️ Speech not available - hardware-only mode enabled")
                self._speech_warning_logged = True
            
        if not hardware_ready:
            # Only log this once per session to avoid spam
            if not hasattr(self, '_hardware_warning_logged'):
                self.logger.info("ℹ️ Hardware not connected - speech-only mode enabled")
                self._hardware_warning_logged = True
            
        return True  # Return True if at least one system is available
    
    def disconnect_hardware(self):
        """Disconnect hardware from Tools menu"""
        if self.serial_manager and self.serial_manager.is_connected():
            self.serial_manager.disconnect()
            self.update_status("Hardware disconnected", "warning")
            self._update_connection_menu_state(False)
            self._reset_control_buttons()
    
    def emergency_exit(self):
        """Emergency stop and safe exit"""
        try:
            self.logger.info("Emergency exit initiated - performing safe shutdown...")
            
            # Stop all operations immediately
            self.stop_speech_and_display()
            
            # Perform comprehensive safe shutdown
            self.closeEvent(None)
            
            # Force close application
            self.close()
            
        except Exception as e:
            self.logger.error(f"Emergency exit error: {e}")
            # Force close even if there are errors
            import sys
            sys.exit(0)
    
# Create alias for compatibility  
MainWindow = EnhancedMainWindow
