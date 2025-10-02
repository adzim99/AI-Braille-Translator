"""
Independent Arduino Servo Display Controller
Completely separate system for displaying full Braille patterns on Arduino servos
Features:
- 0.3s per pattern timing with real-time GUI sync (optimized operation)
- Full Braille pattern display with immediate GUI coordination
- Direct servo control with enhanced activation
- Real-time synchronization with character info display
"""
import logging
import time
import threading
from typing import List, Optional
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

class IndependentServoController(QObject):
    """Independent controller for Arduino servo display - completely separate system"""
    
    # Signals for status updates
    pattern_displayed = pyqtSignal(int, str)  # pattern_index, braille_char
    sequence_completed = pyqtSignal()
    servo_status_changed = pyqtSignal(str)  # status message
    
    def __init__(self, serial_manager, braille_mapper):
        super().__init__()
        self.serial_manager = serial_manager
        self.braille_mapper = braille_mapper
        self.logger = logging.getLogger(__name__)
        
        # Independent state variables
        self.is_active = False
        self.current_patterns = []
        self.current_index = 0
        self.sequence_id = 0
        
        # Coordination with character info display - FIXED TIMING
        self.character_info_complete_flag = False
        self.waiting_for_char_info = False
        self.character_info_callback = None  # Callback from GUI
        
        # Enhanced timing constants for servo sync coordination
        self.PATTERN_DISPLAY_INTERVAL = 280  # 280ms = optimized timing for jitter-free operation
        self.CHARACTER_INFO_DISPLAY_TIME = 280  # 280ms for character info display (matches servo timing)
        self.COORDINATION_TOLERANCE = 40  # 40ms tolerance for synchronization
        
        # Enhanced timing constants for synchronized 280ms/pattern display (jitter-free sync)
        self.PATTERN_DISPLAY_INTERVAL = 280  # 280ms = optimized timing for jitter-free operation
        self.TIMING_PRECISION_MODE = True     # Enable high-precision timing
        
        # INDEPENDENT timer for exact 280ms pattern display (synchronized with GUI)
        self.pattern_timer = QTimer()
        self.pattern_timer.timeout.connect(self._display_next_pattern)
        self.pattern_timer.setSingleShot(False)
        
        # Control thread for non-blocking operation
        self.control_thread = None
        self.stop_event = threading.Event()
        
        self.logger.info("✓ Independent servo controller initialized")
    
    def start_pattern_sequence(self, braille_text: str) -> bool:
        """Start independent pattern display sequence with 0.4s timing"""
        if not braille_text or not self.serial_manager.is_connected():
            self.logger.warning("Cannot start servo display - no text or connection")
            self.servo_status_changed.emit("❌ No connection or empty text")
            return False
        
        try:
            # Stop any existing sequence
            self.stop_pattern_sequence()
            
            # Prepare patterns for FULL Braille display
            self.current_patterns = []
            for i, char in enumerate(braille_text):
                if char and char.strip():  # Include spaces and all characters
                    pattern_data = {
                        'index': i,
                        'char': char,
                        'unicode': f"U+{ord(char):04X}",
                        'pattern': self.braille_mapper.unicode_to_pattern(char),
                        'packet': self._create_servo_packet(char)
                    }
                    self.current_patterns.append(pattern_data)
            
            if not self.current_patterns:
                self.logger.warning("No valid patterns to display")
                self.servo_status_changed.emit("❌ No valid patterns")
                return False
            
            # Start independent sequence
            self.is_active = True
            self.current_index = 0
            self.stop_event.clear()
            self.sequence_id += 1
            
            self.logger.info(f"✓ Starting independent servo sequence: {len(self.current_patterns)} patterns")
            self.servo_status_changed.emit(f"🔄 Displaying {len(self.current_patterns)} patterns at 280ms each")
            
            # Display first pattern immediately
            self._display_next_pattern()
            
            # Start timer for subsequent patterns (EXACT 280ms for jitter-free operation)
            self.pattern_timer.start(self.PATTERN_DISPLAY_INTERVAL)  # Perfect synchronization
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start servo sequence: {e}")
            self.servo_status_changed.emit(f"❌ Start failed: {str(e)}")
            return False
    
    def _display_next_pattern(self):
        """Display next pattern in sequence - COORDINATED with character info"""
        if not self.is_active or self.current_index >= len(self.current_patterns):
            self._complete_sequence()
            return
        
        try:
            # Get current pattern
            pattern_data = self.current_patterns[self.current_index]
            
            # Send to Arduino with ENHANCED servo activation
            success = self._send_pattern_to_arduino(pattern_data)
            
            if success:
                self.logger.info(f"✓ Pattern {self.current_index + 1}/{len(self.current_patterns)}: '{pattern_data['char']}'")
                
                # Signal that pattern is displayed and wait for character info completion
                self.waiting_for_char_info = True
                self.character_info_complete = False
                self.pattern_displayed.emit(self.current_index, pattern_data['char'])
                self.servo_status_changed.emit(f"✓ Pattern {self.current_index + 1}: {pattern_data['char']} - displaying")
                
                # DO NOT advance to next pattern yet - wait for character_info_complete callback
                
            else:
                self.logger.warning(f"⚠️ Failed to send pattern {self.current_index + 1}")
                self.servo_status_changed.emit(f"⚠️ Pattern {self.current_index + 1} failed")
                # On failure, advance to next pattern
                self.current_index += 1
            
        except Exception as e:
            self.logger.error(f"Error displaying pattern: {e}")
            self.servo_status_changed.emit(f"❌ Display error: {str(e)}")
            
    def character_info_complete(self, pattern_index: int):
        """Called by GUI when character info display is complete - FIXED COORDINATION"""
        if self.waiting_for_char_info and pattern_index == self.current_index:
            self.waiting_for_char_info = False
            
            # CRITICAL FIX: Reset Arduino servos AFTER character info completion
            self._reset_servos_for_next_pattern()
            
            # Advance to next pattern only after reset
            self.current_index += 1
            self.logger.info(f"✓ Character info complete for pattern {pattern_index + 1} - servos reset, advancing to next")
            
            # Emit status update for GUI coordination
            self.servo_status_changed.emit(f"✓ Pattern {pattern_index + 1} complete - Ready for next")
        else:
            self.logger.warning(f"Coordination mismatch: waiting={self.waiting_for_char_info}, pattern={pattern_index}, current={self.current_index}")
            
    def _reset_servos_for_next_pattern(self):
        """Reset Arduino servos to neutral position before next pattern - ENHANCED"""
        try:
            # Create proper reset packet with all servos to neutral
            reset_angles = [0, 0, 0, 0, 0, 0]  # All servos to 0 degrees
            
            # Use braille mapper to create proper servo packet
            reset_packet = self.braille_mapper.create_serial_packet(
                self.braille_mapper.pattern_to_servo_commands("000000"),  # All dots lowered
                sequence_id=255  # Special reset sequence ID
            )
            
            if reset_packet and self.serial_manager:
                self.serial_manager.send_braille_packet(reset_packet, retry_count=1)
                time.sleep(0.15)  # Allow sufficient time for servo movement
                self.logger.info("✓ Servos reset to neutral position")
            else:
                self.logger.warning("Reset packet creation failed")
                
        except Exception as e:
            self.logger.warning(f"Servo reset failed: {e}")
            # Continue operation even if reset fails
    
    def _send_pattern_to_arduino(self, pattern_data: dict) -> bool:
        """Send pattern to Arduino with ENHANCED servo activation"""
        try:
            packet = pattern_data['packet']
            
            # ENHANCED transmission for servo activation
            success = self.serial_manager.send_braille_packet(packet, retry_count=2)
            
            if success:
                # Additional delay for complete servo movement (0.4s timing)
                time.sleep(0.1)  # Extra settling time
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to send pattern to Arduino: {e}")
            return False
    
    def _create_servo_packet(self, braille_char: str) -> bytes:
        """Create enhanced servo packet for Arduino"""
        try:
            return self.braille_mapper.braille_char_to_packet(braille_char, self.sequence_id)
        except Exception as e:
            self.logger.error(f"Failed to create servo packet: {e}")
            # Fallback packet (all servos down)
            return bytes([0xAA, 0x00, 0xFF, 0xBB])
    
    def stop_pattern_sequence(self):
        """Stop independent pattern sequence immediately"""
        if self.is_active:
            self.logger.info("🛑 Stopping independent servo sequence")
            
        self.is_active = False
        self.stop_event.set()
        
        if self.pattern_timer.isActive():
            self.pattern_timer.stop()
        
        # Send stop command to Arduino
        try:
            if self.serial_manager.is_connected():
                stop_packet = bytes([0xAA, 0xFF, 0x00, 0xBB])
                self.serial_manager.send_braille_packet(stop_packet)
                self.logger.info("✓ Stop command sent to Arduino")
        except Exception as e:
            self.logger.warning(f"Failed to send stop command: {e}")
        
        self.servo_status_changed.emit("🛑 Servo sequence stopped")
    
    def _complete_sequence(self):
        """Complete the pattern sequence"""
        self.is_active = False
        if self.pattern_timer.isActive():
            self.pattern_timer.stop()
        
        self.logger.info(f"✅ Servo sequence completed: {len(self.current_patterns)} patterns displayed")
        self.servo_status_changed.emit(f"✅ Sequence complete: {len(self.current_patterns)} patterns")
        self.sequence_completed.emit()
    
    def get_status(self) -> dict:
        """Get current controller status"""
        return {
            'active': self.is_active,
            'total_patterns': len(self.current_patterns),
            'current_index': self.current_index,
            'sequence_id': self.sequence_id,
            'timer_active': self.pattern_timer.isActive(),
            'connected': self.serial_manager.is_connected() if self.serial_manager else False
        }
    
    def is_displaying(self) -> bool:
        """Check if currently displaying patterns"""
        return self.is_active and self.pattern_timer.isActive()
    
    def test_servo_activation(self) -> bool:
        """Test servo activation by sending all dots up pattern"""
        try:
            self.logger.info("🔧 Testing servo activation with all dots UP pattern...")
            
            # Test pattern: all dots up (⠿ = 0x283F)
            test_pattern = "⠿"  # All 6 dots raised
            
            # Create and send test packet
            packet = self.braille_mapper.braille_char_to_packet(test_pattern, 999)  # Special test ID
            success = self.serial_manager.send_braille_packet(packet, retry_count=3)
            
            if success:
                self.logger.info("✅ Servo activation test successful - all dots should be UP")
                self.servo_status_changed.emit("✅ Servo test: All dots UP")
                
                # Wait 2 seconds then send all dots down
                time.sleep(2.0)
                
                # Send all dots down pattern
                down_pattern = "⠀"  # All dots down (space character)
                down_packet = self.braille_mapper.braille_char_to_packet(down_pattern, 998)
                down_success = self.serial_manager.send_braille_packet(down_packet, retry_count=3)
                
                if down_success:
                    self.logger.info("✅ Servo test complete - all dots should be DOWN")
                    self.servo_status_changed.emit("✅ Servo test complete: All dots DOWN")
                    return True
                else:
                    self.logger.warning("⚠️ Servo test partial - UP worked, DOWN failed")
                    return False
            else:
                self.logger.warning("❌ Servo activation test failed")
                self.servo_status_changed.emit("❌ Servo test failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Servo test error: {e}")
            self.servo_status_changed.emit(f"❌ Test error: {str(e)}")
            return False
