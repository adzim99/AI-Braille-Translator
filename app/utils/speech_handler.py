"""
Enhanced Speech Handler with Maximum Audibility
Audio output system with improved TTS engine reliability and maximum volume settings
"""

import threading
import logging
import time
from typing import Dict, Any
from PyQt6.QtCore import QObject, pyqtSignal


class SpeechHandler(QObject):
    """Enhanced speech handler with maximum audibility and reliability"""
    
    # Signals
    tts_finished = pyqtSignal()
    tts_progress = pyqtSignal(int)  # Percentage progress
    tts_error = pyqtSignal(str)
    speech_recognized = pyqtSignal(str)  # Speech recognition result
    speech_error = pyqtSignal(str)  # Speech recognition error
    speech_status = pyqtSignal(str)  # Speech recognition status
    
    def __init__(self):
        """Initialize TTS engine with maximum audibility settings"""
        super().__init__()
        
        # Setup logging
        self.logger = logging.getLogger('SpeechHandler')
        
        # Engine state
        self.tts_engine = None
        self.native_sapi = None  # Windows native SAPI backup
        self.use_native_sapi = False
        self.engine_lock = threading.Lock()
        self.engine_busy = False
        self.engine_initialized = False
        
        # Speech state
        self.is_speaking = False
        self.is_paused = False
        self.stop_speaking_flag = False
        self.speech_recognition_active = False  # Speech recognition state (renamed to avoid conflict with signal)
        
        # Text tracking
        self.current_text = ""
        self.words_spoken = 0
        self.total_words = 0
        
        # DON'T initialize TTS engine during __init__ to avoid hanging
        # It will be initialized lazily when first needed
        
        self.logger.info("✓ Enhanced Speech Handler created (TTS engine will initialize on first use)")
    
    def _initialize_tts_engine(self) -> bool:
        """Initialize TTS engine with enhanced Windows compatibility and error handling"""
        with self.engine_lock:
            if self.engine_initialized:
                return True
                
            try:
                import pyttsx3
                
                self.logger.info("Initializing Windows-optimized TTS engine...")
                
                # Create engine instance with enhanced error handling
                try:
                    # Try SAPI5 first (Windows native)
                    self.tts_engine = pyttsx3.init('sapi5', debug=False)
                    
                    if not self.tts_engine:
                        # Fallback to default engine
                        self.logger.warning("SAPI5 failed, trying default engine")
                        self.tts_engine = pyttsx3.init(debug=False)
                            
                    if not self.tts_engine:
                        self.logger.error("All TTS engine initialization attempts failed")
                        return False
                    
                    # Configure engine with safe settings
                    try:
                        self.tts_engine.setProperty('volume', 1.0)  # Maximum volume
                        self.tts_engine.setProperty('rate', 150)    # Clear speech rate
                        
                        # Test available voices and use the best one
                        voices = self.tts_engine.getProperty('voices')
                        if voices and len(voices) > 0:
                            # Use first available voice or prefer clarity
                            best_voice = voices[0]
                            for voice in voices:
                                if voice and hasattr(voice, 'name') and voice.name:
                                    if 'zira' in voice.name.lower() or 'david' in voice.name.lower():
                                        best_voice = voice
                                        break
                            if best_voice and hasattr(best_voice, 'id'):
                                self.tts_engine.setProperty('voice', best_voice.id)
                                self.logger.info(f"Using voice: {best_voice.name}")
                        
                        # Verify settings were applied
                        current_volume = self.tts_engine.getProperty('volume')
                        current_rate = self.tts_engine.getProperty('rate')
                        self.logger.info(f"📊 TTS Settings - Volume: {current_volume}, Rate: {current_rate}")
                        
                    except Exception as config_error:
                        self.logger.warning(f"TTS configuration issue: {config_error}, using defaults")
                    
                    # Mark as initialized
                    self.engine_initialized = True
                    self.logger.info("✅ TTS engine initialized successfully")
                    return True
                    
                except Exception as init_error:
                    self.logger.error(f"TTS engine initialization failed: {init_error}")
                    self.tts_engine = None
                    return False
                    
            except ImportError:
                self.logger.error("pyttsx3 not available - TTS disabled")
                return False
            except Exception as e:
                self.logger.error(f"Unexpected TTS initialization error: {e}")
                return False
    
    def is_engine_available(self) -> bool:
        """Check if TTS engine is available with graceful fallback"""
        try:
            if not self.engine_initialized:
                self.engine_initialized = self._initialize_tts_engine()
            return self.engine_initialized and self.tts_engine is not None
        except Exception:
            return False
    
    def test_audio_output(self) -> bool:
        """Test TTS audio output - MANUAL TESTING ONLY (not automatic)"""
        try:
            self.logger.info("🔊 MANUAL TTS AUDIO TEST...")
            
            # Force initialize if not ready
            if not self.engine_initialized:
                if not self._initialize_tts_engine():
                    self.logger.error("❌ TTS engine initialization failed during test")
                    return False
            
            if not self.tts_engine:
                self.logger.error("❌ TTS engine is None during test")
                return False
            
            # Set maximum audibility
            self.tts_engine.setProperty('volume', 1.0)  # Maximum volume
            self.tts_engine.setProperty('rate', 150)    # Clear rate
            
            # Test with simple, clear text - ONLY when manually called
            test_text = "Manual audio test - this should only play when explicitly requested"
            
            self.logger.info(f"🔊 Speaking manual test text: '{test_text}'")
            self.tts_engine.say(test_text)
            self.tts_engine.runAndWait()
            
            self.logger.info("✅ Manual TTS audio test completed")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ TTS audio test failed: {e}")
            return False
    
    def speak_with_countdown(self, text: str, countdown_seconds: int = 3) -> bool:
        """Speak countdown then main text with maximum audibility"""
        try:
            self.logger.info(f"🔊 TTS Countdown: {countdown_seconds} seconds then speech")
            
            # Stop any current speech
            self.stop_speaking()
            
            # Countdown with immediate blocking speech
            for i in range(countdown_seconds, 0, -1):
                countdown_text = f"{i}"
                if not self._execute_blocking_speech(countdown_text):
                    self.logger.error(f"Countdown {i} failed")
                time.sleep(0.8)  # Short pause between countdown numbers
            
            # Final "Go" signal
            if not self._execute_blocking_speech("Go"):
                self.logger.error("Go signal failed")
            
            time.sleep(0.3)  # Brief pause before main text
            
            # Speak main text with maximum audibility
            success = self._execute_blocking_speech(text)
            
            if success:
                self.logger.info("✓ Countdown TTS sequence completed successfully")
            else:
                self.logger.error("❌ Countdown TTS sequence failed")
                
            return success
            
        except Exception as e:
            self.logger.error(f"Countdown TTS failed: {e}")
            self.tts_error.emit(str(e))
            return False
    
    def _reinitialize_tts_engine(self) -> bool:
        """Reinitialize TTS engine after failure with enhanced cleanup"""
        self.logger.info("Reinitializing TTS engine...")
        
        # Enhanced cleanup of existing engine
        with self.engine_lock:
            if self.tts_engine:
                try:
                    self.tts_engine.stop()
                    del self.tts_engine
                except Exception as e:
                    self.logger.debug(f"Engine cleanup exception (expected): {e}")
                self.tts_engine = None
            
            # Reset state flags
            self.engine_initialized = False
            self.engine_busy = False
            self.is_speaking = False
            
            # Brief pause to allow system cleanup
            import time
            time.sleep(0.1)
        
        # Reinitialize with fresh state
        return self._initialize_tts_engine()
    
    def speak_text(self, text: str, blocking: bool = False) -> bool:
        """Speak text with maximum audibility - ENHANCED COMPLETE FRESH ENGINE APPROACH"""
        if not text or not text.strip():
            self.logger.warning("Empty text provided for TTS")
            return False
        
        # ENHANCED CRITICAL FIX: Force complete engine reset for EVERY speech request
        # This ensures summaries, answers, and all text types work reliably
        self.logger.info(f"🔄 Complete TTS engine reset for: {text[:30]}...")
        
        # Complete engine state reset (enhanced with thorough cleanup)
        try:
            # Stop any current speech immediately
            if self.tts_engine:
                try:
                    self.tts_engine.stop()
                    # Force garbage collection to release resources
                    del self.tts_engine
                except:
                    pass
            
            # Clear native SAPI if exists
            if self.native_sapi:
                try:
                    del self.native_sapi
                except:
                    pass
            
            # Reset ALL state flags completely
            self.engine_initialized = False
            self.tts_engine = None
            self.native_sapi = None
            self.engine_busy = False
            self.is_speaking = False
            self.stop_speaking_flag = False
            self.use_native_sapi = False
            
            # Force system cleanup with longer pause
            import time
            time.sleep(0.2)  # Extended pause for complete cleanup
            
        except Exception as cleanup_error:
            self.logger.warning(f"Engine cleanup warning: {cleanup_error}")
        
        # Initialize completely fresh engine with verification
        initialization_success = False
        max_init_attempts = 3
        
        for attempt in range(max_init_attempts):
            self.logger.info(f"🔄 TTS initialization attempt {attempt + 1}/{max_init_attempts}")
            
            if self._initialize_tts_engine():
                # Verify engine is actually ready
                if self.tts_engine and self.engine_initialized:
                    initialization_success = True
                    self.logger.info(f"✅ TTS engine successfully initialized on attempt {attempt + 1}")
                    break
                else:
                    self.logger.warning(f"⚠️ TTS engine initialization incomplete on attempt {attempt + 1}")
            
            # Brief pause before retry
            time.sleep(0.1)
        
        if not initialization_success:
            self.logger.error("❌ Fresh TTS engine initialization failed after all attempts")
            self.tts_error.emit("TTS engine not available")
            return False
        
        # Verify fresh engine is ready
        if not self.tts_engine:
            self.logger.error("Fresh TTS engine is None - cannot proceed")
            self.tts_error.emit("TTS engine not available")
            return False
        
        self.logger.info(f"🔊 TTS REQUEST (FRESH ENGINE): {text[:50]}...")
        
        if blocking:
            # BLOCKING MODE - Direct speech execution with fresh engine
            return self._execute_blocking_speech(text)
        else:
            # NON-BLOCKING MODE - Thread-based execution with fresh engine
            thread = threading.Thread(
                target=self._speak_text_thread,
                args=(text, False),
                daemon=True
            )
            thread.start()
            return True
    
    def speak_for_gui(self, text: str, text_type: str = "text") -> bool:
        """Specialized TTS method for GUI calls - delegates to speak_text for consistency"""
        self.logger.info(f"🔊 GUI TTS REQUEST: {text_type} - {text[:30]}...")
        return self.speak_text(text, blocking=True)

    def _execute_blocking_speech(self, text: str) -> bool:
        """Execute speech in blocking mode for immediate audibility - NO RE-INITIALIZATION"""
        try:
            with self.engine_lock:
                if self.engine_busy:
                    # Silent conflict resolution - no re-initialization
                    self.stop_speaking()
                    time.sleep(0.1)
                
                # Verify engine is ready WITHOUT re-initialization
                if not self.tts_engine:
                    self.logger.error("TTS engine is None - cannot execute speech")
                    return False
                
                self.engine_busy = True
                self.is_speaking = True
                self.stop_speaking_flag = False
                
                # Clean text for speech
                clean_text = self._clean_text_for_speech(text)
                
                self.logger.info(f"🔊 EXECUTING TTS: {clean_text}")
                
                # Configure engine for maximum audibility WITHOUT re-initialization
                try:
                    # Stop any previous speech cleanly
                    try:
                        self.tts_engine.stop()
                        time.sleep(0.05)  # Brief pause to ensure clean stop
                    except:
                        pass  # Ignore stop errors
                    
                    # Configure audio settings (no voice changes to avoid conflicts)
                    self.tts_engine.setProperty('volume', 1.0)  # Maximum volume
                    self.tts_engine.setProperty('rate', 150)    # Clear speech rate
                    
                    # Execute speech immediately - NO TESTING, NO CONFLICTS
                    self.logger.info(f"🔊 Speaking: '{clean_text}'")
                    self.tts_engine.say(clean_text)
                    
                    # CRITICAL: Blocking execution to ensure completion
                    self.logger.info("🔊 Executing runAndWait...")
                    self.tts_engine.runAndWait()  # Block until speech completes
                    self.logger.info("✓ TTS runAndWait completed successfully")
                    
                    # CRITICAL: Ensure engine is ready for next speech
                    try:
                        self.tts_engine.stop()  # Clear any remaining state
                    except:
                        pass
                    
                    # Brief verification pause
                    time.sleep(0.1)
                    
                    self.logger.info("✓ Speech execution completed and engine reset")
                    
                except Exception as speech_error:
                    self.logger.error(f"Speech execution failed: {speech_error}")
                    
                    # Try Windows SAPI backup (single attempt, no conflicts)
                    try:
                        self.logger.info("🔊 Attempting Windows SAPI backup...")
                        import win32com.client
                        sapi = win32com.client.Dispatch("SAPI.SpVoice")
                        sapi.Volume = 100  # Maximum volume
                        sapi.Rate = 0      # Normal speed
                        self.logger.info(f"🔊 SAPI Speaking: '{clean_text}'")
                        sapi.Speak(clean_text)
                        self.logger.info("✓ Windows SAPI backup completed")
                        return True
                    except Exception as sapi_error:
                        self.logger.error(f"Windows SAPI backup failed: {sapi_error}")
                        return False
                
                # CRITICAL: Proper state cleanup for next speech
                self.is_speaking = False
                self.engine_busy = False
                self.stop_speaking_flag = False
                
                # Emit completion signal
                self.tts_finished.emit()
                return True
                
        except Exception as e:
            self.logger.error(f"Blocking TTS execution failed: {e}")
            self.is_speaking = False
            self.engine_busy = False
            self.tts_error.emit(str(e))
            return False
    
    def _speak_text_thread(self, text: str, is_resume: bool = False):
        """Speak text with maximum audibility and reliable execution"""
        with self.engine_lock:
            if self.engine_busy:
                # ENHANCED: Silent handling of engine conflicts
                self.stop_speaking()
                time.sleep(0.15)  # Longer pause for proper engine reset
                
            self.engine_busy = True

        try:
            self.is_speaking = True
            self.stop_speaking_flag = False
            
            # Clean text for speech
            clean_text = self._clean_text_for_speech(text)
            
            self.logger.info(f"🔊 TTS (MAX VOLUME): {clean_text[:50]}...")
            
            # Reset tracking
            self.words_spoken = 0
            self.current_text = clean_text
            self.total_words = len(clean_text.split())
            
            # MAXIMUM AUDIBILITY TTS EXECUTION
            if not self.tts_engine:
                self.logger.warning("TTS engine not available")
                return
                
            try:
                # Direct execution with maximum volume
                self.tts_engine.say(clean_text)
                self.tts_engine.runAndWait()
                
                self.logger.info("✓ TTS completed with maximum audibility")
                
            except RuntimeError as e:
                # Handle engine conflicts
                if "run loop" in str(e) or "generator" in str(e):
                    self.logger.warning("TTS conflict - reinitializing engine")
                    self._reinitialize_tts_engine()
                    
                    # Retry with fresh engine
                    if self.tts_engine:
                        try:
                            self.tts_engine.say(clean_text)
                            self.tts_engine.runAndWait()
                            self.logger.info("✓ TTS completed after restart")
                        except Exception as retry_error:
                            self.logger.error(f"TTS retry failed: {retry_error}")
                    else:
                        self.logger.error("Engine reinitialization failed")
                else:
                    self.logger.error(f"TTS error: {e}")
                    
            except Exception as e:
                self.logger.error(f"TTS execution failed: {e}")
                # Emergency fallback - Windows SAPI
                try:
                    import subprocess
                    subprocess.run(['powershell', '-command', 
                                  f'Add-Type -AssemblyName System.Speech; '
                                  f'$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; '
                                  f'$synth.Volume = 100; '
                                  f'$synth.Speak("{clean_text[:100]}")'], 
                                 timeout=10, check=False)
                    self.logger.info("✓ Emergency TTS fallback completed")
                except Exception as fallback_error:
                    self.logger.error(f"Emergency TTS failed: {fallback_error}")
            
            # Signal completion
            if not self.stop_speaking_flag:
                self.tts_finished.emit()
                self.logger.info("✓ TTS completed successfully")
            else:
                self.logger.info("TTS stopped by user")
                
        except Exception as e:
            self.logger.error(f"TTS thread error: {e}")
        finally:
            # Clean up state
            self.is_speaking = False
            self.is_paused = False
            with self.engine_lock:
                self.engine_busy = False
    
    def _clean_text_for_speech(self, text: str) -> str:
        """Clean text for better speech synthesis"""
        if not text:
            self.logger.warning("❌ TTS: Empty text received")
            return ""
        
        self.logger.info(f"🔊 TTS INPUT: '{text[:100]}...' (length: {len(text)})")
        
        # Remove excessive whitespace
        clean_text = ' '.join(text.split())
        
        # Replace common symbols with spoken equivalents
        replacements = {
            '&': ' and ',
            '@': ' at ',
            '#': ' hash ',
            '%': ' percent ',
            '()': ' ',
            '[]': ' ',
            '{}': ' ',
            '  ': ' '  # Double spaces to single
        }
        
        for old, new in replacements.items():
            clean_text = clean_text.replace(old, new)
        
        # Ensure text ends with period for natural pause
        if clean_text and not clean_text.rstrip().endswith(('.', '!', '?')):
            clean_text = clean_text.rstrip() + '.'
        
        result = clean_text.strip()
        self.logger.info(f"🔊 TTS CLEANED: '{result[:100]}...' (length: {len(result)})")
        
        if not result:
            self.logger.error("❌ TTS: Text became empty after cleaning!")
        
        return result
    
    def stop_speaking(self):
        """Stop current speech immediately"""
        self.stop_speaking_flag = True
        
        if self.tts_engine and self.is_speaking:
            try:
                self.tts_engine.stop()
                self.logger.info("✓ TTS stopped")
            except Exception as e:
                self.logger.warning(f"Stop TTS failed: {e}")
        
        self.is_speaking = False
        self.is_paused = False
    
    def stop_speech(self):
        """Alias for stop_speaking - delegates to main function"""
        self.stop_speaking()
    
    def pause_speaking(self):
        """Pause current speech"""
        if self.is_speaking and not self.is_paused:
            self.is_paused = True
            self.logger.info("TTS paused")
    
    def resume_speaking(self):
        """Resume paused speech"""
        if self.is_paused:
            self.is_paused = False
            # Resume from current position
            remaining_text = ' '.join(self.current_text.split()[self.words_spoken:])
            if remaining_text:
                self.speak_text(remaining_text)
            self.logger.info("TTS resumed")
    
    def get_speech_status(self) -> Dict[str, Any]:
        """Get current speech status"""
        return {
            'is_speaking': self.is_speaking,
            'is_paused': self.is_paused,
            'engine_available': self.is_engine_available(),
            'words_spoken': self.words_spoken,
            'total_words': self.total_words,
            'progress': int((self.words_spoken / max(self.total_words, 1)) * 100)
        }
    
    def cleanup(self):
        """Clean up TTS engine"""
        self.stop_speaking()
        
        if self.tts_engine:
            try:
                self.tts_engine.stop()
                del self.tts_engine
            except Exception:
                pass
            self.tts_engine = None
        
        self.logger.info("✓ Speech handler cleaned up")

    # Speech Recognition Methods  
    def start_continuous_listening(self):
        """Start speech recognition with 10-second timeout and actual recognition"""
        try:
            self.logger.info("Starting speech recognition with 10-second timeout...")
            self.speech_recognition_active = True
            self.speech_status.emit("Initializing microphone...")
            
            # Start background thread for speech recognition with timeout
            def listen_with_timeout():
                start_time = time.time()
                timeout_duration = 10.0  # 10 seconds
                
                try:
                    # Try to import and initialize speech recognition
                    import speech_recognition as sr
                    recognizer = sr.Recognizer()
                    microphone = sr.Microphone()
                    
                    # Adjust for ambient noise
                    self.speech_status.emit("Adjusting for ambient noise...")
                    with microphone as source:
                        recognizer.adjust_for_ambient_noise(source, duration=1)
                    
                    self.speech_status.emit("Listening for speech...")
                    self.logger.info("✓ Speech recognition initialized, listening...")
                    
                    while self.speech_recognition_active and (time.time() - start_time < timeout_duration):
                        try:
                            remaining_time = timeout_duration - (time.time() - start_time)
                            if remaining_time <= 0:
                                break
                                
                            # Update status with remaining time
                            self.speech_status.emit(f"Listening... {remaining_time:.1f}s remaining")
                            
                            # Listen for audio with shorter timeout
                            with microphone as source:
                                try:
                                    audio = recognizer.listen(source, timeout=1, phrase_time_limit=5)
                                    
                                    # Recognize speech using Google Web Speech API
                                    self.speech_status.emit("Processing speech...")
                                    text = recognizer.recognize_google(audio)
                                    
                                    if text:
                                        self.logger.info(f"✓ Speech recognized: {text}")
                                        self.speech_recognized.emit(text)
                                        self.speech_status.emit(f"Recognized: {text}")
                                        self.speech_recognition_active = False
                                        return
                                        
                                except sr.WaitTimeoutError:
                                    # No speech detected in this interval, continue
                                    continue
                                except sr.UnknownValueError:
                                    # Speech was unintelligible
                                    self.speech_status.emit("Speech unclear, listening...")
                                    continue
                                except sr.RequestError as e:
                                    self.logger.warning(f"Speech recognition service error: {e}")
                                    # Try offline recognition as fallback
                                    try:
                                        text = recognizer.recognize_sphinx(audio)
                                        if text:
                                            self.logger.info(f"✓ Speech recognized (offline): {text}")
                                            self.speech_recognized.emit(text)
                                            self.speech_status.emit(f"Recognized: {text}")
                                            self.speech_recognition_active = False
                                            return
                                    except:
                                        continue
                                        
                        except Exception as e:
                            self.logger.warning(f"Speech recognition error: {e}")
                            time.sleep(0.5)
                    
                except ImportError:
                    self.logger.warning("speech_recognition library not available")
                    self.speech_status.emit("Installing speech recognition...")
                    
                    try:
                        import subprocess
                        subprocess.run(['pip', 'install', 'SpeechRecognition', 'pyaudio'], 
                                     capture_output=True, timeout=30)
                        self.speech_status.emit("Speech recognition installed, please try again")
                        self.logger.info("✓ Speech recognition library installed")
                    except Exception as install_error:
                        self.logger.warning(f"Failed to install speech recognition: {install_error}")
                        self.speech_status.emit("Speech recognition unavailable")
                
                except Exception as init_error:
                    self.logger.warning(f"Speech recognition initialization failed: {init_error}")
                    self.speech_status.emit("Microphone not available")
                
                # Timeout reached or stopped
                self.speech_recognition_active = False
                if time.time() - start_time >= timeout_duration:
                    self.speech_status.emit("10-second listening timeout reached")
                    self.logger.info("Speech recognition timeout (10s) reached")
                else:
                    self.speech_status.emit("Speech recognition stopped")
                    self.logger.info("Speech recognition stopped by user")
                    self.speech_status.emit("Speech recognition stopped")
            
            # Start listening thread
            listen_thread = threading.Thread(target=listen_with_timeout, daemon=True)
            listen_thread.start()
            
            self.logger.info("✓ Speech recognition started with 10-second timeout")
            return True
        except Exception as e:
            self.logger.warning(f"Continuous speech recognition start failed: {e}")
            self.speech_error.emit(f"Failed to start continuous listening: {e}")
            return False
    
    def start_listening(self):
        """Start speech recognition - delegates to continuous listening"""
        return self.start_continuous_listening()
    
    def stop_listening(self):
        """Stop speech recognition"""
        try:
            self.speech_recognition_active = False
            self.speech_status.emit("Stopped")
            self.logger.info("Speech recognition stopped")
        except Exception as e:
            self.logger.warning(f"Speech recognition stop failed: {e}")
            self.speech_error.emit(f"Failed to stop speech recognition: {e}")
    
    def is_listening(self) -> bool:
        """Check if currently listening for speech"""
        return getattr(self, 'speech_recognition_active', False)
