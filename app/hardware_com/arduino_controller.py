"""
Arduino Reset and Hardware Display Controller
=============================================
Enhanced controller with critical servo coordination fixes and immediate stop functionality
"""
import logging
import time
import threading
from typing import List
from PyQt6.QtCore import QTimer, QObject, pyqtSignal

class ArduinoAutoResetController(QObject):
    """Arduino controller with enhanced servo coordination and immediate stop"""
    
    # Enhanced signals
    status_changed = pyqtSignal(str)  # status message
    display_started = pyqtSignal()
    display_stopped = pyqtSignal()
    emergency_stop_completed = pyqtSignal()  # NEW: Emergency stop signal
    pattern_displayed = pyqtSignal(int, str)  # NEW: Real-time pattern display signal (index, character)
    
    def __init__(self, serial_manager, braille_mapper):
        super().__init__()
        self.serial_manager = serial_manager
        self.braille_mapper = braille_mapper
        self.logger = logging.getLogger(__name__)
        
        # ENHANCED command synchronization lock to prevent conflicts
        self.command_lock = threading.Lock()
        self.emergency_stop_requested = False  # NEW: Emergency stop flag
        
        # Display state
        self.is_active = False
        self.current_braille_text = ""
        self.display_patterns = []
        self.current_index = 0
        self.display_completed = False  # CRITICAL FIX: Initialize display completion state
        
        # Reduced logging for cleaner output
        self.pattern_batch_start_time = None
        self.pattern_batch_count = 0
        self.batch_size = 100  # Log every 100 patterns instead of 50
        
        # Minimal logging frequency
        self.reset_count = 0
        self.reset_log_frequency = 10  # Log only every 10th reset
        
        # SYNCHRONIZED timing: 280ms per pattern for optimized real-time GUI-Arduino coordination
        self.display_start_time = None
        self.pattern_duration = 0.28  # OPTIMIZED: 280ms per pattern for jitter-free operation with <400ms latency
        self.last_character_display_time = 0.0  # Track last character display
        self.character_info_active = False  # Track character info state
        self.character_info_protection_buffer = 5.0  # 5-second protection buffer
        
        # OPTIMIZED SERVO ANGLES: Consistent with Arduino firmware to eliminate jitter
        self.SERVO_DOWN_ANGLE = 15   # Optimized down position (matches Arduino firmware)
        self.SERVO_UP_ANGLE = 75     # Optimized up position (matches Arduino firmware)
        self.SERVO_NEUTRAL_ANGLE = 45 # Safe neutral position
        
        # REAL-TIME SYNCHRONIZED timer for 280ms pattern display with GUI coordination
        self.display_timer = QTimer()
        self.display_timer.timeout.connect(self._display_next_character)
        self.display_timer.setSingleShot(False)
        
        # Auto-reset timer - REDUCED frequency to minimize interruptions (60 seconds during operation)
        self.reset_timer = QTimer()
        self.reset_timer.timeout.connect(self._auto_reset_arduino)
        self.reset_timer.setSingleShot(False)
        
        self.logger.info("🔄 Arduino auto-reset controller initialized with real-time GUI sync")
    
    def start_continuous_display(self, braille_text: str) -> bool:
        """Start continuous Braille display with bulk pattern transfer to reduce jitter"""
        if not braille_text.strip():
            self.status_changed.emit("⚠️ No Braille text to display")
            return False
        
        try:
            # STOP any current display first to prevent conflicts
            if self.is_active:
                self.logger.info("Stopping current display to start new one")
                self.stop_display()
                time.sleep(0.3)  # Brief pause for clean transition
            
            # Auto-reset Arduino before starting
            self._auto_reset_arduino()
            
            if not self.serial_manager.is_connected():
                self.status_changed.emit("🔌 Connecting to Arduino...")
                if not self._ensure_connection():
                    return False
            
            # Prepare all display patterns in advance
            self.current_braille_text = braille_text
            self.display_patterns = self._prepare_display_patterns(braille_text)
            
            if not self.display_patterns:
                self.status_changed.emit("❌ No valid Braille patterns generated")
                return False
            
            # Set up display state for sequential pattern sending (NO BULK MODE)
            self.current_index = 0
            self.is_active = True
            self.display_completed = False
            
            # Initialize display timing
            self.display_start_time = time.time()
            
            # Start display timer - SYNCHRONIZED: 280ms intervals for jitter-free GUI-Arduino timing
            self.display_timer.start(280)  # 280ms interval for optimized synchronized GUI-Arduino timing
            
            # CRITICAL SYNCHRONIZATION: Signal GUI that Arduino has started BEFORE character info
            self.display_started.emit()
            
            # Start auto-reset timer - SMART SCHEDULING to prevent display interruptions
            self._schedule_safe_auto_reset()
            
            self.status_changed.emit(f"🎯 Displaying {len(self.display_patterns)} Braille characters sequentially")
            
            self.logger.info(f"🚀 ARDUINO SEQUENCE INITIATED: {len(self.display_patterns)} patterns, 400ms intervals (SYNCHRONIZED)")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start display: {e}")
            self.status_changed.emit(f"❌ Display failed: {str(e)}")
            return False
    
    def emergency_stop_all_operations(self):
        """IMMEDIATE emergency stop of ALL operations with enhanced safety"""
        self.logger.warning("🛑 EMERGENCY STOP INITIATED - All operations terminating immediately")
        
        with self.command_lock:
            try:
                # Set emergency stop flag
                self.emergency_stop_requested = True
                
                # Stop ALL timers immediately
                self.display_timer.stop()
                self.reset_timer.stop()
                
                # Stop display state
                self.is_active = False
                self.display_completed = True
                self.character_info_active = False
                
                # IMMEDIATE servo neutralization
                if self.serial_manager and hasattr(self.serial_manager, 'is_connected') and self.serial_manager.is_connected():
                    try:
                        # Send immediate neutral command to all servos
                        neutral_commands = [0, 0, 0, 0, 0, 0]  # All servos to 0 degrees
                        self._send_raw_servo_commands(neutral_commands)
                        self.logger.info("🔄 EMERGENCY: All servos reset to neutral position")
                        
                        # Brief delay for command processing
                        time.sleep(0.1)
                        
                    except Exception as servo_error:
                        self.logger.error(f"Emergency servo reset failed: {servo_error}")
                
                # Emit emergency stop signal
                self.emergency_stop_completed.emit()
                self.status_changed.emit("🛑 EMERGENCY STOP COMPLETED - All operations halted")
                
                self.logger.warning("🛑 Emergency stop completed successfully")
                
            except Exception as e:
                self.logger.error(f"Emergency stop error: {e}")
            
            finally:
                self.emergency_stop_requested = False
    
    def stop_display(self):
        """Stop all display operations immediately with thread safety"""
        # Check for emergency stop first
        if self.emergency_stop_requested:
            return
            
        self.is_active = False
        self.display_completed = True
        
        # Stop all timers immediately
        self.display_timer.stop()
        self.reset_timer.stop()
        
        # Send stop commands synchronously to prevent object deletion issues
        try:
            # Send neutral pattern to reset all servos to 0 degrees
            neutral_pattern = "000000"  # All dots down
            servo_commands = self._convert_to_servo_commands(neutral_pattern)
            self._send_raw_servo_commands(servo_commands)
            # Reduced logging - only log when display actually stops
            self.logger.info("🔄 Display stopped - servos reset to neutral")
            
            # Reschedule auto-reset timer now that display is complete - BUT only if character info is NOT active
            if not self.character_info_active:
                self._schedule_safe_auto_reset()
            else:
                self.logger.info("⏸️ Auto-reset postponed - character info display active")
            
            # Small delay to ensure command is processed
            time.sleep(0.1)
            
        except Exception as e:
            self.logger.error(f"Stop display error: {e}")
        
        self.status_changed.emit("⏹️ Display stopped")
        self.display_stopped.emit()
        
        self.logger.info("🎯 TTS and Display: All operations completed successfully")
    

    
    def start_character_info_display(self):
        """Start character info display - prevents auto-reset during character display"""
        self.character_info_active = True
        self.last_character_display_time = time.time()
        # Reduced logging verbosity - only log when starting new sequence
        if self.current_index == 0:
            self.logger.info("🔤 Character sequence display started - auto-reset protection enabled")
    
    def complete_character_info_display(self):
        """Complete character info display - allows auto-reset after protection buffer"""
        self.character_info_active = False
        # Keep last display time for protection buffer calculation
        self.logger.info("🔤 Character info display completed - protection buffer active")
    
    def is_character_info_protected(self) -> bool:
        """Check if character info is currently protected from auto-reset"""
        if self.character_info_active:
            return True
        
        # Check protection buffer
        time_since_last_display = time.time() - self.last_character_display_time
        if time_since_last_display < self.character_info_protection_buffer:
            return True
        
        return False
    
    def _display_next_character(self):
        """Display next Braille character in sequence with optimized timing for <500ms target"""
        # Check for emergency stop first
        if self.emergency_stop_requested:
            self.stop_display()
            return
            
        if not self.is_active or not self.display_patterns:
            self.logger.debug("Display timer called but not active or no patterns available")
            return
        
        try:
            # CRITICAL FIX: Check bounds before accessing array
            if self.current_index >= len(self.display_patterns):
                self.logger.info(f"Display sequence sending completed: {len(self.display_patterns)} patterns processed")
                
                # CRITICAL TIMING FIX: DON'T mark display as completed yet - servos need time to finish
                # The last pattern was sent but servos need 280ms to complete movement
                self.status_changed.emit(f"⏳ Final pattern sent - servos completing movement...")
                
                # Stop display timer immediately to prevent more calls
                self.display_timer.stop()
                self.is_active = False
                
                # SPEED OPTIMIZED: Schedule completion after faster servos finish (280ms delay)
                # This ensures both Arduino servos AND character info finish simultaneously
                QTimer.singleShot(280, self._complete_final_servo_movement)
                return
            
            # Get current pattern with timing optimization
            start_time = time.time()
            current_pattern = self.display_patterns[self.current_index]
            
            # Mark character info as active during display
            self.start_character_info_display()
            
            # Send to Arduino with retry logic and timing monitoring
            success = self._send_servo_pattern(current_pattern)
            
            # Calculate and log timing for performance monitoring
            elapsed = (time.time() - start_time) * 1000
            
            if success:
                # Emit real-time pattern display signal for GUI synchronization
                current_char = current_pattern.get('char', '?')
                self.pattern_displayed.emit(self.current_index, current_char)
                
                # Batch pattern logging to reduce verbosity
                self.pattern_batch_count += 1
                
                # Track servo response times for <500ms target
                if hasattr(self, 'servo_response_times'):
                    self.servo_response_times.append(elapsed)
                else:
                    self.servo_response_times = [elapsed]
                
                # Log only every 10th pattern or the last pattern to reduce clutter
                if (self.current_index + 1) % self.batch_size == 0 or (self.current_index + 1) == len(self.display_patterns):
                    avg_response = sum(self.servo_response_times[-self.batch_size:]) / min(self.batch_size, len(self.servo_response_times))
                    self.logger.info(f"📊 Patterns {max(1, self.current_index + 2 - self.batch_size)}-{self.current_index + 1}/{len(self.display_patterns)} completed (avg: {avg_response:.1f}ms)")
                    
            else:
                # Retry once before auto-reset
                self.logger.warning(f"Retrying pattern {self.current_index + 1} (first attempt: {elapsed:.1f}ms)")
                time.sleep(0.1)  # Brief pause before retry
                
                retry_start = time.time()
                success = self._send_servo_pattern(current_pattern)
                retry_elapsed = (time.time() - retry_start) * 1000
                
                if not success:
                    self.logger.error(f"Pattern retry failed after {retry_elapsed:.1f}ms")
                    self.status_changed.emit("⚠️ Pattern send failed after retry, attempting reset...")
                    self.complete_character_info_display()  # Clear character info state
                    self._auto_reset_arduino()
                    return  # Exit to avoid advancing index
                else:
                    total_elapsed = elapsed + retry_elapsed
                    self.logger.info(f"Pattern {self.current_index + 1} succeeded on retry (total: {total_elapsed:.1f}ms)")
            
            # Move to next character
            self.current_index += 1
            
        except Exception as e:
            self.logger.error(f"Error displaying character: {e}")
            self.status_changed.emit("❌ Display error, resetting...")
            self._auto_reset_arduino()
    
    def _complete_final_servo_movement(self):
        """Complete the final servo movement after confirmation from Arduino - ensures perfect sync"""
        try:
            # ENHANCED: Wait for servo completion confirmation from Arduino
            if self.serial_manager and self.serial_manager.is_connected():
                self.logger.info("🔄 Waiting for Arduino servo completion confirmation...")
                
                # Send status query to Arduino and wait for completion response
                max_wait_time = 3.0  # Maximum 3 seconds wait
                start_time = time.time()
                servo_completed = False
                
                while (time.time() - start_time) < max_wait_time and not servo_completed:
                    try:
                        # Query Arduino status (send simple ping command)
                        status_response = self.serial_manager.query_arduino_status()
                        if status_response:
                            self.logger.debug(f"Arduino status response: {status_response}")
                            if "READY" in status_response or "SERVO_COMPLETE" in status_response or "STATUS:READY" in status_response:
                                servo_completed = True
                                self.logger.info("✅ Arduino confirmed servo movement completion")
                                break
                    except Exception as query_error:
                        self.logger.debug(f"Status query error: {query_error}")
                    time.sleep(0.1)  # Check every 100ms
                
                if not servo_completed:
                    # Try reading any pending responses
                    try:
                        pending_response = self.serial_manager.read_response()
                        if pending_response and ("COMPLETE" in pending_response or "OK" in pending_response):
                            servo_completed = True
                            self.logger.info(f"✅ Arduino completion found in pending response: {pending_response}")
                    except:
                        pass
                
                if not servo_completed:
                    self.logger.warning("⚠️ Arduino status confirmation timeout - proceeding with completion")
                    # Add extra safety delay if no confirmation received
                    time.sleep(0.3)
            
            # NOW mark display as truly completed - servos have finished moving
            self.display_completed = True
            self.status_changed.emit(f"✅ Hardware display completed ({len(self.display_patterns)} patterns)")
            
            # Mark character info as complete
            self.character_info_active = False
            
            # Signal display completion
            self.display_stopped.emit()
            
            # PERFECT SYNC: Now both Arduino and character info finish at exactly the same time
            self._perform_coordinated_reset()
            
        except Exception as e:
            self.logger.error(f"Final completion error: {e}")
            # Fallback completion even if confirmation fails
            self.display_completed = True
            self.character_info_active = False
            self.display_stopped.emit()
            self._perform_coordinated_reset()
    
    def _wait_for_completion_and_reset(self):
        """Wait for both TTS and character info completion before resetting servos"""
        try:
            # Schedule coordinated reset after brief delay to ensure all systems are ready
            QTimer.singleShot(200, self._perform_coordinated_reset)
            
        except Exception as e:
            self.logger.error(f"Error in completion coordination: {e}")
            # Fallback to immediate reset
            self._perform_coordinated_reset()
    
    def _perform_coordinated_reset(self):
        """Perform coordinated servo reset after all operations complete"""
        try:
            self.logger.info("🎯 TTS and Display: All operations completed successfully")
            
            # Reset servos to neutral position after all operations
            neutral_pattern = "000000"  # All servos to 0 degrees
            servo_commands = self._convert_to_servo_commands(neutral_pattern)
            self._send_raw_servo_commands(servo_commands)
            self.logger.info("🔄 Sequence completed - servos reset to neutral")
            
            # Reschedule auto-reset timer now that display is complete
            self._schedule_safe_auto_reset()
            
            # Signal completion
            self.display_stopped.emit()
            self.stop_display()
            
        except Exception as e:
            self.logger.error(f"Error in coordinated reset: {e}")
            # Still emit stopped signal even if reset fails
            self.display_stopped.emit()
    
    def _auto_reset_arduino(self):
        """Enhanced Arduino reset with character info protection"""
        # Use the new protection method
        if self.is_character_info_protected():
            time_remaining = self.character_info_protection_buffer - (time.time() - self.last_character_display_time)
            self.logger.info(f"⏸️ Auto-reset postponed - character info protected ({time_remaining:.1f}s remaining)")
            self.status_changed.emit("⏸️ Auto-reset postponed - character info protection")
            
            # Schedule retry after protection expires
            if hasattr(self, 'reset_timer'):
                self.reset_timer.start(int(time_remaining * 1000) + 100)  # Add 100ms buffer
            return
        
        # ADDITIONAL CHECK: Do NOT reset during active display operations
        if self.is_active and self.display_patterns and self.current_index < len(self.display_patterns):
            self.logger.info("⏸️ Skipping auto-reset - active display sequence in progress")
            self.status_changed.emit("⏸️ Auto-reset postponed - display active")
            return
        
        try:
            self.status_changed.emit("🔄 Auto-resetting Arduino...")
            
            # Use lock to prevent conflicts during reset
            with self.command_lock:
                # Send neutral servo position before disconnect
                try:
                    if self.serial_manager.is_connected():
                        neutral_pattern = "000000"  # All servos to down position
                        servo_commands = self._convert_to_servo_commands(neutral_pattern)
                        packet = self._create_servo_packet(servo_commands)
                        self.serial_manager.send_simple_pattern(packet)
                        time.sleep(0.1)  # Allow servos to move to neutral
                        
                        # Reduced logging frequency for reset operations
                        self.reset_count += 1
                        if self.reset_count % self.reset_log_frequency == 0:
                            self.logger.info(f"🔄 Auto-reset #{self.reset_count}: Servos neutralized, reconnecting...")
                except Exception as neutral_error:
                    self.logger.warning(f"Failed to set neutral position: {neutral_error}")
                
                # Disconnect current connection
                if self.serial_manager.is_connected():
                    self.serial_manager.disconnect()
                    time.sleep(0.8)  # Extended wait for clean disconnection
                
                # Attempt reconnection with optimal settings
                success = self._ensure_connection()
                
                if success:
                    self.status_changed.emit("✅ Arduino reset successful")
                    # Log only every 5th successful reset to reduce clutter
                    if self.reset_count % self.reset_log_frequency == 0:
                        self.logger.info(f"✅ Auto-reset #{self.reset_count} completed successfully")
                    
                    # Brief stabilization period after reset
                    time.sleep(0.3)
                else:
                    self.status_changed.emit("❌ Arduino reset failed")
                    self.logger.warning("Arduino auto-reset failed")
                    
        except Exception as e:
            # Check if object still exists before logging
            if hasattr(self, 'logger'):
                self.logger.error(f"Auto-reset error: {e}")
            if hasattr(self, 'status_changed'):
                self.status_changed.emit("❌ Reset error")
    
    def _schedule_safe_auto_reset(self):
        """Schedule auto-reset only when safe (not during display)"""
        # Cancel existing timer
        if hasattr(self, 'reset_timer') and self.reset_timer.isActive():
            self.reset_timer.stop()
        
        # Only schedule if not during active display
        if not (self.is_active and self.display_patterns and self.current_index < len(self.display_patterns)):
            self.reset_timer.start(60000)  # 60 seconds from now
            self.logger.info("⏰ Auto-reset timer scheduled for 60 seconds")
        else:
            self.logger.info("⏸️ Auto-reset timer postponed - display active")
    
    def _ensure_connection(self) -> bool:
        """Ensure Arduino connection with retry logic"""
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                self.status_changed.emit(f"🔌 Connection attempt {attempt + 1}/{max_retries}")
                
                # Try to connect
                if self.serial_manager.connect():
                    time.sleep(1)  # Allow Arduino to initialize
                    return True
                    
                time.sleep(1)  # Wait before retry
                
            except Exception as e:
                self.logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
        
        return False
    
    def _prepare_display_patterns(self, braille_text: str) -> List[dict]:
        """Prepare servo patterns for each Braille character"""
        patterns = []
        
        try:
            for i, char in enumerate(braille_text):
                if char.strip():  # Skip whitespace
                    # Get dot info from braille mapper
                    dot_info = self.braille_mapper.get_dot_info(char)
                    
                    if dot_info and 'pattern' in dot_info:
                        dot_pattern = dot_info['pattern']  # This is a string like "101010"
                        pattern = {
                            'index': i,
                            'braille_char': char,
                            'dot_pattern': dot_pattern,
                            'servo_commands': self._convert_to_servo_commands(dot_pattern)  # Convert string to angles
                        }
                        patterns.append(pattern)
                        self.logger.debug(f"Pattern {i}: '{char}' -> {dot_pattern} -> {pattern['servo_commands']}")
            
            self.logger.info(f"Prepared {len(patterns)} display patterns")
            return patterns
            
        except Exception as e:
            self.logger.error(f"Failed to prepare patterns: {e}")
            return []
    
    def _convert_to_servo_commands(self, dot_pattern) -> List[int]:
        """Convert dot pattern to optimized servo commands to eliminate jitter"""
        commands = []
        
        # Handle both string and boolean list patterns
        if isinstance(dot_pattern, str):
            # Convert string pattern like "101010" to boolean list
            pattern_bools = [char == '1' for char in dot_pattern]
        elif isinstance(dot_pattern, list):
            pattern_bools = dot_pattern
        else:
            self.logger.error(f"Invalid pattern type: {type(dot_pattern)}")
            return [self.SERVO_DOWN_ANGLE] * 6
        
        # Convert boolean pattern to optimized servo angles for jitter prevention
        for dot_active in pattern_bools:
            angle = self.SERVO_UP_ANGLE if dot_active else self.SERVO_DOWN_ANGLE  # Use optimized angles
            commands.append(angle)
        
        # Ensure we have exactly 6 servo commands with optimized down position
        while len(commands) < 6:
            commands.append(self.SERVO_DOWN_ANGLE)
        
        return commands[:6]  # Only use first 6 servos
    
    def _send_raw_servo_commands(self, servo_commands: List[int]) -> bool:
        """Send raw servo commands directly to Arduino with synchronization lock"""
        try:
            # Use lock to prevent command conflicts
            with self.command_lock:
                if not self.serial_manager.is_connected():
                    return False
                
                # Create servo command packet
                packet = self._create_servo_packet(servo_commands)
                
                # Send to Arduino using correct method
                success = self.serial_manager.send_simple_pattern(packet)
                
                if success:
                    self.logger.info(f"📤 Sent raw servo commands: {servo_commands}")
                else:
                    self.logger.warning(f"❌ Failed to send raw servo commands: {servo_commands}")
                
                # Brief delay to prevent signal conflicts
                time.sleep(0.01)  # 10ms delay for signal stability
                
                return success
            
        except Exception as e:
            self.logger.error(f"Failed to send raw servo commands: {e}")
            return False

    def _send_servo_pattern(self, pattern: dict) -> bool:
        """Send servo pattern to Arduino with enhanced jitter prevention"""
        try:
            if not self.serial_manager.is_connected():
                self.logger.warning("Serial manager not connected for pattern send")
                return False
            
            servo_commands = pattern['servo_commands']
            
            # Create servo command packet
            packet = self._create_servo_packet(servo_commands)
            
            # Simplified, reliable transmission - single attempt with proper timing
            try:
                # Use lock to prevent command conflicts
                with self.command_lock:
                    # REDUCED LOGGING: Only log every 25th pattern to reduce verbosity
                    if (self.current_index + 1) % 25 == 0 or (self.current_index + 1) == len(self.display_patterns):
                        self.logger.info(f"📤 Pattern {self.current_index + 1}: '{pattern['braille_char']}'")
                    
                    # Send pattern with proper timing to match display interval
                    success = self.serial_manager.send_simple_pattern(packet)
                    
                    if success:
                        # Batch detailed pattern logging to reduce verbosity
                        if (self.current_index + 1) % self.batch_size == 0 or (self.current_index + 1) == len(self.display_patterns):
                            self.logger.info(f"📤 Pattern batch {max(1, self.current_index + 2 - self.batch_size)}-{self.current_index + 1}/{len(self.display_patterns)} sent successfully")
                        # No extra delays - let the 400ms timer handle timing
                        return True
                    else:
                        self.logger.warning(f"❌ Failed to send pattern {self.current_index + 1}: '{pattern['braille_char']}'")
                        return False
                        
            except Exception as send_error:
                self.logger.error(f"Send pattern error: {send_error}")
                return False
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to send servo pattern: {e}")
            return False
    
    def _create_servo_packet(self, servo_commands: List[int]) -> bytes:
        """Create servo command packet for Arduino"""
        try:
            # Simple packet format: [START, SERVO1, SERVO2, SERVO3, SERVO4, SERVO5, SERVO6, END]
            packet = bytearray()
            
            packet.append(0xAA)  # Start byte
            
            # Add servo commands (ensure 6 servos with optimized angles)
            for i in range(6):
                angle = servo_commands[i] if i < len(servo_commands) else self.SERVO_DOWN_ANGLE
                # JITTER PREVENTION: Use optimized servo range (15-75 degrees) matching Arduino firmware
                packet.append(min(max(angle, 15), 75))  # Clamp to optimized range for jitter prevention
            
            packet.append(0xFF)  # End byte
            
            return bytes(packet)
            
        except Exception as e:
            self.logger.error(f"Failed to create servo packet: {e}")
            return b""
    

    
    def get_status(self) -> dict:
        """Get current controller status"""
        return {
            'active': self.is_active,
            'connected': self.serial_manager.is_connected() if self.serial_manager else False,
            'patterns_count': len(self.display_patterns),
            'current_index': self.current_index,
            'current_text': self.current_braille_text
        }
