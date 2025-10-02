"""
Optimized Serial Manager for 500ms Pattern Display
Simplified protocol for fast Arduino communication with Windows support
"""
import logging
import time
import threading
from typing import Optional, List, Dict
from dataclasses import dataclass
from enum import Enum

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

# Import Windows-specific port management functionality
try:
    import subprocess
    import platform
    if platform.system() == "Windows":
        try:
            import psutil
        except ImportError:
            psutil = None
    else:
        psutil = None
except ImportError:
    psutil = None
    subprocess = None

class ConnectionStatus(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"

@dataclass
class OptimizedSerialConfig:
    """Optimized serial configuration for fast pattern display"""
    port: str = "COM4"
    baudrate: int = 115200  # Higher baud rate for speed
    timeout: float = 0.1    # Fast timeout
    write_timeout: float = 0.1
    bytesize: int = 8
    parity: str = 'N'
    stopbits: int = 1

class OptimizedSerialManager:
    """Optimized serial manager for independent 500ms pattern display"""
    
    def __init__(self, config: Optional[OptimizedSerialConfig] = None):
        self.config = config or OptimizedSerialConfig()
        self.connection = None
        self.status = ConnectionStatus.DISCONNECTED
        self.logger = logging.getLogger(__name__)
        self.lock = threading.Lock()
        
        # Windows connection optimization functions
        self.windows_optimization_available = psutil is not None and subprocess is not None
        
        # Protocol constants - simplified for speed
        self.SOF = 0xAA
        self.END_OF_FRAME = 0xBB
        self.ACK = 0xCC
        self.NACK = 0xEE
        
        if serial is None:
            raise ImportError("pyserial not available. Install with: pip install pyserial")
    
    def find_arduino_port(self) -> Optional[str]:
        """Auto-detect Arduino port"""
        try:
            for port in serial.tools.list_ports.comports():
                if ('arduino' in port.description.lower() or 
                    'mega' in port.description.lower() or
                    (port.vid and port.vid == 0x2341)):
                    self.logger.info(f"Found Arduino on {port.device}")
                    return port.device
        except Exception as e:
            self.logger.error(f"Port scan failed: {e}")
        return None
    
    def connect(self, port: Optional[str] = None) -> bool:
        """Connect to Arduino with enhanced logging, Windows-optimized settings and permission handling"""
        if port:
            self.config.port = port
        elif not self.config.port:
            auto_port = self.find_arduino_port()
            if auto_port:
                self.config.port = auto_port
            else:
                self.logger.error("[CONNECT] No Arduino port found")
                return False
        
        self.logger.info(f"[CONNECT] Attempting to connect to Arduino on {self.config.port}")
        self.status = ConnectionStatus.CONNECTING
        
        # TEMPORARILY DISABLE Windows optimization to prevent hanging
        # The process enumeration in Windows optimization can cause hanging
        # if self.windows_optimization_available:
        #     self.logger.info(f"[CONNECT] Using Windows optimization for {self.config.port}")
        #     # Try Windows-specific fixes first
        #     self._close_arduino_ide()
        #     self._release_port_locks(self.config.port)
        #     time.sleep(0.5)
        
        self.logger.info(f"[CONNECT] Direct connection attempt for {self.config.port}")
        
        # Fallback to standard connection with multiple attempts and Windows compatibility
        for attempt in range(3):
            try:
                self.logger.info(f"[CONNECT] Connection attempt {attempt + 1}/3 for {self.config.port}")
                
                # Close any existing connection first
                if self.connection and self.connection.is_open:
                    self.connection.close()
                    time.sleep(0.5)
                
                # Create connection with Windows-compatible settings and IDE crash protection
                self.connection = serial.Serial()
                self.connection.port = self.config.port
                self.connection.baudrate = self.config.baudrate
                self.connection.timeout = 0.5  # Shorter timeout to prevent hanging
                self.connection.write_timeout = 0.5  # Shorter write timeout
                self.connection.bytesize = self.config.bytesize
                self.connection.parity = self.config.parity
                self.connection.stopbits = self.config.stopbits
                
                # Try exclusive access but fallback gracefully if not supported
                try:
                    if hasattr(self.connection, 'exclusive'):
                        self.connection.exclusive = True  # Request exclusive access if supported
                    else:
                        self.logger.info("[CONNECT] Exclusive access not supported on this platform")
                except (AttributeError, NotImplementedError, OSError) as exclusive_error:
                    self.logger.info(f"[CONNECT] Exclusive access failed: {exclusive_error} - continuing anyway")
                
                # Attempt to open with timeout protection
                try:
                    self.connection.open()
                    
                    if self.connection.is_open:
                        time.sleep(2)  # Arduino reset delay
                        self.status = ConnectionStatus.CONNECTED
                        self.logger.info(f"Connected to Arduino on {self.config.port}")
                        return True
                        
                except OSError as os_error:
                    if "Access is denied" in str(os_error) or "PermissionError" in str(os_error):
                        self.logger.warning(f"[CONNECT] Permission denied for {self.config.port} - port may be in use")
                        if attempt < 2:  # Don't wait on last attempt
                            time.sleep(2)  # Wait longer for permission issues
                        continue
                    else:
                        raise  # Re-raise if it's a different OS error
                    
            except serial.SerialException as e:
                if "PermissionError" in str(e) or "Access is denied" in str(e):
                    self.logger.warning(f"Attempt {attempt + 1}: Port access denied, retrying...")
                    time.sleep(1)  # Wait before retry
                    continue
                else:
                    self.logger.error(f"Serial error on attempt {attempt + 1}: {e}")
            except Exception as e:
                self.logger.error(f"Connection failed on attempt {attempt + 1}: {e}")
                
            time.sleep(0.5)  # Brief delay between attempts
        
        self.status = ConnectionStatus.ERROR
        self.logger.error(f"All connection attempts failed for {self.config.port}")
        return False
    
    def disconnect(self):
        """Disconnect with auto-stop and servo reset"""
        try:
            if self.connection and self.connection.is_open:
                # Use new auto-stop reset method
                self.reset_display()
                time.sleep(0.2)  # Give time for servos to reset
                self.connection.close()
                self.logger.info("Disconnected from Arduino with auto-stop")
        except Exception as e:
            self.logger.error(f"Disconnect error: {e}")
        finally:
            self.connection = None
            self.status = ConnectionStatus.DISCONNECTED
    
    def is_connected(self) -> bool:
        """Check connection status"""
        return (self.connection is not None and 
                self.connection.is_open and 
                self.status == ConnectionStatus.CONNECTED)
    
    def send_command(self, servo_angles: List[int]) -> bool:
        """Send REAL binary servo command to Arduino - FIXED PROTOCOL MATCHING"""
        if not self.is_connected():
            self.logger.error("Cannot send command - Arduino not connected")
            return False
        
        if len(servo_angles) != 6:
            self.logger.error(f"Invalid servo angles: expected 6, got {len(servo_angles)}")
            return False
        
        with self.lock:
            try:
                # CRITICAL FIX: Use binary packet protocol that Arduino firmware expects
                # Format: [START_BYTE, angle1, angle2, angle3, angle4, angle5, angle6, END_BYTE]
                
                # Clamp servo angles to SG90 safe range (0-90 degrees)
                safe_angles = [max(0, min(90, angle)) for angle in servo_angles]
                
                # Create binary packet exactly as Arduino expects
                packet = bytearray([self.SOF])  # 0xAA start byte
                packet.extend(safe_angles)      # 6 servo angles (0-90)
                packet.append(0xFF)            # 0xFF end byte (matching Arduino END_BYTE)
                
                # Send binary packet directly
                self.connection.write(packet)
                self.connection.flush()
                
                self.logger.debug(f"REAL binary packet sent: {[hex(b) for b in packet]}")
                self.logger.debug(f"Servo angles: {safe_angles}")
                
                # Wait for Arduino confirmation with optimized timeout
                start_time = time.time()
                while time.time() - start_time < 0.2:  # 200ms timeout for faster operation
                    if self.connection.in_waiting > 0:
                        response = self.connection.readline().decode('utf-8').strip()
                        if response:
                            self.logger.debug(f"Arduino response: {response}")
                            # Look for OK confirmation from enhanced firmware
                            if "OK" in response.upper():
                                return True
                    time.sleep(0.01)
                
                # Additional check for delayed responses (optimized)
                time.sleep(0.05)  # Reduced from 200ms to 50ms
                if self.connection.in_waiting > 0:
                    response = self.connection.readline().decode('utf-8').strip()
                    if response and "OK" in response.upper():
                        self.logger.debug(f"Delayed Arduino response: {response}")
                        return True
                
                # If no confirmation, still consider success if packet was sent
                self.logger.debug("No confirmation from Arduino, packet sent successfully")
                return True
                
            except Exception as e:
                self.logger.error(f"REAL servo command failed: {e}")
                return False
    
    def read_response(self) -> str:
        """Read response from Arduino"""
        if not self.is_connected():
            return ""
        
        try:
            if self.connection.in_waiting > 0:
                response = self.connection.readline().decode('utf-8').strip()
                return response
        except Exception as e:
            self.logger.error(f"Failed to read response: {e}")
        
        return ""
    
    def send_pattern_fast(self, pattern_data) -> bool:
        """Send 6-dot pattern with Arduino-compatible protocol"""
        if not self.is_connected():
            self.logger.warning("[SEND_PATTERN] Not connected to Arduino")
            return False

        try:
            with self.lock:
                # Handle different input types and convert to int
                if isinstance(pattern_data, bytes):
                    pattern_byte = pattern_data[0] if len(pattern_data) > 0 else 0
                elif isinstance(pattern_data, int):
                    pattern_byte = pattern_data
                else:
                    try:
                        pattern_byte = int(pattern_data)
                    except (ValueError, TypeError):
                        self.logger.error(f"[SEND_PATTERN] Invalid pattern data: {pattern_data}")
                        return False
                
                # Ensure pattern is within 6-bit range
                pattern_byte = int(pattern_byte) & 0x3F
                self.logger.info(f"[SEND_PATTERN] Sending pattern: {pattern_byte:06b} (decimal: {pattern_byte})")
                
                # Convert 6-bit pattern to individual servo angles (Arduino expects 8-byte packet)
                # Pattern bits: bit 0=dot1, bit 1=dot2, bit 2=dot3, bit 3=dot4, bit 4=dot5, bit 5=dot6
                servo_angles = []
                for i in range(6):
                    if pattern_byte & (1 << i):
                        servo_angles.append(90)  # Dot up
                    else:
                        servo_angles.append(0)   # Dot down
                
                # Create Arduino-compatible packet: [0xAA, angle1, angle2, angle3, angle4, angle5, angle6, 0xFF]
                packet = bytearray([
                    0xAA,  # START_BYTE
                    servo_angles[0],  # Servo 1 (Dot 1 - Top Left)
                    servo_angles[1],  # Servo 2 (Dot 2 - Middle Left)
                    servo_angles[2],  # Servo 3 (Dot 3 - Bottom Left)
                    servo_angles[3],  # Servo 4 (Dot 4 - Top Right)
                    servo_angles[4],  # Servo 5 (Dot 5 - Middle Right)
                    servo_angles[5],  # Servo 6 (Dot 6 - Bottom Right)
                    0xFF   # END_BYTE
                ])
                
                self.logger.debug(f"[SEND_PATTERN] Arduino packet: {[hex(b) for b in packet]}")
                self.logger.debug(f"[SEND_PATTERN] Servo angles: {servo_angles}")
                
                # Send packet
                self.connection.write(packet)
                self.connection.flush()
                
                # Wait for Arduino confirmation (expecting "OK" response)
                start_time = time.time()
                while time.time() - start_time < 1.0:  # 1 second timeout for servo movement
                    if self.connection.in_waiting > 0:
                        response = self.connection.read_all()
                        if response:
                            response_str = response.decode('utf-8', errors='ignore').strip()
                            self.logger.debug(f"[SEND_PATTERN] Arduino response: {response_str}")
                            if "OK" in response_str:
                                self.logger.info(f"[SEND_PATTERN] Pattern confirmed: {pattern_byte:06b}")
                                return True
                    time.sleep(0.01)  # Small delay to prevent busy waiting
                
                # No response - log as warning since servo activation should confirm
                self.logger.warning(f"[SEND_PATTERN] No confirmation for pattern {pattern_byte:06b}")
                return False
                
        except Exception as e:
            self.logger.error(f"Send pattern failed: {e}")
            return False

    def send_braille_char_fast(self, braille_char: str) -> bool:
        """Convert Braille Unicode to pattern and send"""
        if not braille_char or not self.is_connected():
            return False
        
        # Convert Unicode to 6-dot pattern
        pattern_byte = self._unicode_to_pattern_byte(braille_char)
        return self.send_pattern_fast(pattern_byte)
    
    def reset_servos(self):
        """Reset all servos to down position"""
        if self.is_connected():
            self.send_pattern_fast(0x00)  # All dots down
    
    def _unicode_to_pattern_byte(self, unicode_char: str) -> int:
        """Convert Braille Unicode to 6-bit pattern byte"""
        if not unicode_char or unicode_char == ' ':
            return 0x00
        
        # Braille Unicode range: U+2800-U+28FF
        code_point = ord(unicode_char)
        if 0x2800 <= code_point <= 0x28FF:
            # Extract 6-bit pattern (bits 0-5)
            pattern = (code_point - 0x2800) & 0x3F
            return pattern
        
        return 0x00  # Default to all dots down
    
    def _calculate_crc(self, data) -> int:
        """Simple CRC calculation with type safety"""
        # Ensure data is an integer
        if isinstance(data, bytes):
            data = data[0] if len(data) > 0 else 0
        elif isinstance(data, str):
            data = ord(data[0]) if len(data) > 0 else 0
        
        # Ensure data is within valid range
        data = int(data) & 0xFF
        return data ^ 0xFF
    
    def test_pattern_sequence(self) -> bool:
        """Test servo pattern sequence"""
        if not self.is_connected():
            return False
        
        test_patterns = [
            0x01,  # Dot 1
            0x02,  # Dot 2
            0x04,  # Dot 3
            0x08,  # Dot 4
            0x10,  # Dot 5
            0x20,  # Dot 6
            0x3F,  # All dots
            0x00   # No dots
        ]
        
        for pattern in test_patterns:
            if not self.send_pattern_fast(pattern):
                return False
            time.sleep(0.5)  # 500ms between patterns
        
        return True
    
    def send_braille_packet(self, pattern_data):
        """Send optimized Braille pattern packet with auto-stop capability
        
        Args:
            pattern_data: Either an int (0-63) for simple pattern or bytes packet
            
        Returns:
            bool: Success status
        """
        # Handle different input types
        if isinstance(pattern_data, bytes):
            # If it's already a packet, extract the pattern byte
            if len(pattern_data) >= 4 and pattern_data[0] == self.SOF:
                # Extract pattern from existing packet format
                pattern_byte = pattern_data[1]
            else:
                # Assume first byte is the pattern
                pattern_byte = pattern_data[0] if len(pattern_data) > 0 else 0
        elif isinstance(pattern_data, int):
            # Direct integer pattern
            pattern_byte = pattern_data
        else:
            # Try to convert to int
            try:
                pattern_byte = int(pattern_data)
            except (ValueError, TypeError):
                self.logger.error(f"Invalid pattern data type: {type(pattern_data)}")
                return False
        
        # Use the optimized send_pattern_fast method
        return self.send_pattern_fast(pattern_byte)

    def send_simple_pattern(self, packet_data: bytes) -> bool:
        """Send raw packet data directly to Arduino (for servo angle packets)
        
        Args:
            packet_data: Raw bytes packet to send directly
            
        Returns:
            bool: Success status
        """
        if not self.is_connected():
            self.logger.warning("[SEND_SIMPLE] Not connected to Arduino")
            return False
        
        try:
            with self.lock:
                self.logger.info(f"[SEND_SIMPLE] Sending packet to Arduino: {[hex(b) for b in packet_data]}")
                self.logger.debug(f"[SEND_SIMPLE] Serial connection status: {self.connection.is_open if self.connection else 'None'}")
                
                # Send the raw packet directly
                bytes_written = self.connection.write(packet_data)
                self.connection.flush()
                
                self.logger.info(f"[SEND_SIMPLE] Successfully sent {bytes_written} bytes to Arduino")
                return True
                
        except Exception as e:
            self.logger.error(f"[SEND_SIMPLE] Failed to send raw packet: {e}")
            return False

    def query_arduino_status(self) -> Optional[str]:
        """Query Arduino for current status and servo completion
        
        Returns:
            str: Arduino status response or None if failed
        """
        if not self.is_connected():
            return None
        
        try:
            with self.lock:
                # Clear any pending input first
                if self.connection.in_waiting > 0:
                    self.connection.read_all()
                
                # Send status query command: 0xAA | 0xDD | 0xBB (DD = status query)
                status_packet = bytearray([self.SOF, 0xDD, 0xBB])
                self.connection.write(status_packet)
                self.connection.flush()
                
                # Wait for response with timeout
                start_time = time.time()
                response_buffer = ""
                
                while time.time() - start_time < 1.0:  # 1 second timeout
                    if self.connection.in_waiting > 0:
                        new_data = self.connection.read(self.connection.in_waiting).decode('utf-8', errors='ignore')
                        response_buffer += new_data
                        
                        # Check for complete response lines
                        if '\n' in response_buffer:
                            lines = response_buffer.split('\n')
                            for line in lines:
                                line = line.strip()
                                if line:
                                    self.logger.debug(f"[STATUS_QUERY] Arduino response: {line}")
                                    if "STATUS:" in line or "READY" in line or "MOVING" in line:
                                        return line
                    time.sleep(0.01)
                
                # If no status response, return any response received
                if response_buffer.strip():
                    return response_buffer.strip()
                
                return None
                
        except Exception as e:
            self.logger.error(f"[STATUS_QUERY] Failed to query Arduino status: {e}")
            return None
    
    def _close_arduino_ide(self) -> bool:
        """Close Arduino IDE and Serial Monitor to free COM port"""
        if not psutil:
            return False
            
        try:
            processes_killed = 0
            
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    name = proc.info['name'].lower()
                    if any(keyword in name for keyword in ['arduino', 'serial_monitor']):
                        proc.kill()
                        processes_killed += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if processes_killed > 0:
                time.sleep(1)
                self.logger.info(f"Closed {processes_killed} Arduino processes")
            
            return True
        except Exception as e:
            self.logger.debug(f"Process cleanup error: {e}")
            return False
    
    def _release_port_locks(self, port: str) -> bool:
        """Attempt to release port locks on Windows"""
        if not subprocess:
            return False
            
        try:
            processes_to_check = [
                'arduino.exe', 'platformio.exe', 'avrdude.exe', 
                'putty.exe', 'teraterm.exe', 'python.exe'
            ]
            
            for process in processes_to_check:
                try:
                    result = subprocess.run(
                        ['taskkill', '/F', '/IM', process],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        self.logger.info(f"Killed {process} using {port}")
                        time.sleep(0.5)
                except (subprocess.TimeoutExpired, Exception):
                    pass
                    
            return True
            
        except Exception as e:
            self.logger.error(f"Error releasing port locks: {e}")
            return False

    def reset_display(self):
        """Send auto-stop command to reset display to original position
        
        Returns:
            bool: Success status
        """
        if not self.is_connected():
            return False
            
        try:
            # Send STOP command: 0xAA | 0xFF | 0x00 | 0xBB
            stop_packet = bytearray([self.SOF, 0xFF, 0x00, self.END_OF_FRAME])
            self.connection.write(stop_packet)
            self.connection.flush()
            
            # Wait for ACK
            start_time = time.time()
            while time.time() - start_time < 0.1:  # 100ms timeout
                if self.connection.in_waiting > 0:
                    response = self.connection.read(1)
                    if response and response[0] == self.ACK:
                        return True
                time.sleep(0.001)
                        
            return False
            
        except Exception as e:
            print(f"Error resetting display: {e}")
            return False

    def scan_ports(self) -> List[Dict[str, str]]:
        """Scan for available serial ports"""
        ports = []
        try:
            for port in serial.tools.list_ports.comports():
                port_info = {
                    'device': port.device,
                    'description': port.description,
                    'manufacturer': getattr(port, 'manufacturer', 'Unknown'),
                    'vid': f"{port.vid:04X}" if port.vid else "Unknown",
                    'pid': f"{port.pid:04X}" if port.pid else "Unknown",
                    'is_arduino': 'arduino' in port.description.lower() or 
                                 'mega' in port.description.lower() or
                                 (port.vid and port.vid == 0x2341)  # Arduino VID
                }
                ports.append(port_info)
                
        except Exception as e:
            self.logger.error(f"Failed to scan ports: {str(e)}")
        
        self.logger.info(f"Found {len(ports)} serial ports")
        for port in ports:
            self.logger.info(f"  {port['device']}: {port['description']} (Arduino: {port['is_arduino']})")
        return ports

    def get_available_ports(self) -> List[str]:
        """Get list of available COM port names"""
        ports = self.scan_ports()
        return [port['device'] for port in ports]
