/*
 * Arduino Braille Display Controller - ENHANCED WITH STATUS CONFIRMATION
 * 
 * Hardware: Arduino Mega 2560 + 6x SG90 Servo Motors
 * Purpose: Simple continuous Braille display with auto-reset support and status confirmation
 * Communication: Enhanced packet protocol with status query support
 * 
 * Servo Pin Mapping (6-dot Braille cell):
 * Pin 3  -> Servo 1 (Dot 1 - Top Left)
 * Pin 5  -> Servo 2 (Dot 2 - Middle Left) 
 * Pin 6  -> Servo 3 (Dot 3 - Bottom Left)
 * Pin 9  -> Servo 4 (Dot 4 - Top Right)
 * Pin 10 -> Servo 5 (Dot 5 - Middle Right)
 * Pin 11 -> Servo 6 (Dot 6 - Bottom Right)
 * 
 * Braille Cell Layout:
 * 1 4
 * 2 5
 * 3 6
 * 
 * Enhanced Serial Protocol:
 * Servo Command: [START, SERVO1, SERVO2, SERVO3, SERVO4, SERVO5, SERVO6, END]
 *               [0xAA,  angle1, angle2, angle3, angle4, angle5, angle6, 0xFF]
 * Status Query:  [0xAA, 0xDD, 0xBB] -> Response: "STATUS:READY\n"
 * 
 * Servo Angles: 0 = dot down, 90 = dot up (proper 0-90 degree range for SG90 servos)
 */

#include <Servo.h>

// Hardware configuration
const int NUM_SERVOS = 6;
const int SERVO_PINS[NUM_SERVOS] = {3, 5, 6, 9, 10, 11};

// OPTIMIZED SERVO ANGLES: Reduced range to eliminate jitter and improve reliability
const int SERVO_DOWN_ANGLE = 15;   // Slightly raised "down" position for mechanical stability
const int SERVO_UP_ANGLE = 75;     // Reduced "up" angle to prevent over-extension and jitter
const int SERVO_NEUTRAL_ANGLE = 45; // Safe neutral position for initialization

// Protocol constants
const byte START_BYTE = 0xAA;
const byte END_BYTE = 0xFF;
const byte STATUS_QUERY = 0xDD;
const byte STATUS_END = 0xBB;
const int PACKET_SIZE = 8;  // START + 6 servos + END
const int STATUS_PACKET_SIZE = 3;  // START + STATUS_QUERY + STATUS_END

// Global variables
Servo servos[NUM_SERVOS];
bool servos_initialized = false;
byte packet_buffer[PACKET_SIZE];
int packet_index = 0;
unsigned long last_activity = 0;
bool servo_movement_in_progress = false;
unsigned long servo_movement_start = 0;
const unsigned long SERVO_MOVEMENT_TIME = 250; // OPTIMIZED: 250ms for faster response while eliminating jitter

// JITTER PREVENTION: Power management and timing optimization
const int SERVO_PAIR_DELAY = 25;    // Reduced delay between servo pairs (25ms)
const int SERVO_SETTLE_TIME = 180;  // Optimized settling time for stable positioning
const int SERVO_INIT_DELAY = 80;    // Reduced initialization delay per servo

// Status LED
const int STATUS_LED = LED_BUILTIN;

void setup() {
  // Initialize serial communication
  Serial.begin(115200);
  // Wait for serial with timeout to prevent hanging
  unsigned long start_time = millis();
  while (!Serial && (millis() - start_time < 3000)) {
    delay(10);
  }
  
  // Enhanced startup indication for debugging
  Serial.println("====================================");
  Serial.println("Arduino Braille Display Controller");
  Serial.println("SIMPLIFIED AUTO-RESET VERSION v2.0");
  Serial.println("====================================");
  Serial.println("Hardware: Arduino Mega 2560 + 6x SG90 Servos");
  Serial.println("Protocol: [0xAA, angle1-6, 0xFF]");
  Serial.println("Power Management: Sequential servo movement");
  Serial.println("====================================");
  
  // Initialize status LED
  pinMode(STATUS_LED, OUTPUT);
  digitalWrite(STATUS_LED, LOW);
  
  // Initialize servos
  initializeServos();
  
  // Signal ready
  blinkReady();
  
  Serial.println("✅ System ready - waiting for commands...");
  Serial.print("Expected packet format: [0x");
  Serial.print(START_BYTE, HEX);
  Serial.print(", angle1, angle2, angle3, angle4, angle5, angle6, 0x");
  Serial.print(END_BYTE, HEX);
  Serial.println("]");
  
  last_activity = millis();
}

void loop() {
  // Check for incoming data
  if (Serial.available() > 0) {
    handleSerialData();
    last_activity = millis();
  }
  
  // Update status LED
  updateStatusLED();
  
  // Auto-reset after 30 seconds of inactivity
  if (millis() - last_activity > 30000) {
    resetAllServos();
    last_activity = millis();
  }
}

void initializeServos() {
  Serial.println("🔧 Initializing servos with anti-jitter configuration...");
  
  for (int i = 0; i < NUM_SERVOS; i++) {
    servos[i].attach(SERVO_PINS[i]);
    
    // JITTER PREVENTION: Initialize to neutral position first, then move to down
    servos[i].write(SERVO_NEUTRAL_ANGLE);  // Start at safe neutral position
    delay(SERVO_INIT_DELAY);               // Allow servo to reach neutral
    
    servos[i].write(SERVO_DOWN_ANGLE);     // Move to optimized down position
    delay(SERVO_INIT_DELAY);               // Allow time to reach down position
    
    Serial.print("✓ Servo ");
    Serial.print(i + 1);
    Serial.print(" (Pin ");
    Serial.print(SERVO_PINS[i]);
    Serial.println(") initialized");
  }
  
  servos_initialized = true;
  Serial.println("✅ All servos initialized with anti-jitter angles");
}

void handleSerialData() {
  byte incoming_byte = Serial.read();
  
  // Check for status query packet: [0xAA, 0xDD, 0xBB]
  if (packet_index == 0 && incoming_byte == START_BYTE) {
    packet_buffer[packet_index] = incoming_byte;
    packet_index++;
  } else if (packet_index == 1) {
    packet_buffer[packet_index] = incoming_byte;
    if (incoming_byte == STATUS_QUERY) {
      // This might be a status query
      packet_index++;
    } else {
      // Regular servo command
      packet_index++;
    }
  } else if (packet_index == 2) {
    packet_buffer[packet_index] = incoming_byte;
    
    // Check if this is a status query completion
    if (packet_buffer[1] == STATUS_QUERY && incoming_byte == STATUS_END) {
      // Handle status query
      handleStatusQuery();
      packet_index = 0;  // Reset
      return;
    } else {
      // Continue with regular packet
      packet_index++;
    }
  } else if (packet_index > 2 && packet_index < PACKET_SIZE - 1) {
    // Servo angle data (positions 1-6 in packet)
    packet_buffer[packet_index] = incoming_byte;
    packet_index++;
  } else if (packet_index == PACKET_SIZE - 1 && incoming_byte == END_BYTE) {
    // End of servo packet - execute servo commands
    packet_buffer[packet_index] = incoming_byte;
    executeServoCommands();
    packet_index = 0;  // Reset for next packet
  } else {
    // Invalid packet - reset
    packet_index = 0;
  }
}

void handleStatusQuery() {
  // Check if servos are ready (movement completed)
  if (servo_movement_in_progress) {
    if (millis() - servo_movement_start >= SERVO_MOVEMENT_TIME) {
      servo_movement_in_progress = false;
    }
  }
  
  if (!servo_movement_in_progress) {
    Serial.println("STATUS:READY");
  } else {
    Serial.println("STATUS:MOVING");
  }
}

void executeServoCommands() {
  if (!servos_initialized) return;
  
  // Enhanced servo control with OPTIMIZED STAGGERED movement to eliminate jitter
  Serial.print("SERVO_START:");
  for (int i = 0; i < NUM_SERVOS; i++) {
    Serial.print(packet_buffer[i + 1]);
    if (i < NUM_SERVOS - 1) Serial.print(",");
  }
  Serial.println("");
  
  // Mark servo movement as in progress
  servo_movement_in_progress = true;
  servo_movement_start = millis();
  
  // ANTI-JITTER OPTIMIZATION: Sequential servo movement with optimized angles
  // Move servos one by one to prevent power spikes and mechanical interference
  for (int i = 0; i < NUM_SERVOS; i++) {
    byte raw_angle = packet_buffer[i + 1];  // Skip START_BYTE
    
    // JITTER PREVENTION: Map raw angles (0-90) to optimized servo range (15-75)
    int optimized_angle;
    if (raw_angle <= 45) {
      // Map 0-45 to down position (15 degrees)
      optimized_angle = SERVO_DOWN_ANGLE;
    } else {
      // Map 46-90 to up position (75 degrees)
      optimized_angle = SERVO_UP_ANGLE;
    }
    
    // Move servo to optimized position
    servos[i].write(optimized_angle);
    
    // TIMING OPTIMIZATION: Shorter delay between individual servos
    delay(SERVO_PAIR_DELAY);  // 25ms between servos for smooth sequential movement
    
    // Brief status indicator for debugging
    digitalWrite(STATUS_LED, HIGH);
    delay(3);  // Ultra-brief flash
    digitalWrite(STATUS_LED, LOW);
  }
  
  // STABILITY OPTIMIZATION: Reduced settling time while maintaining reliability
  delay(SERVO_SETTLE_TIME);  // 180ms settling time for mechanical stability
  
  // Mark movement as completed earlier for faster response
  servo_movement_in_progress = false;
  
  // Signal completion with minimal delay
  digitalWrite(STATUS_LED, HIGH);
  delay(20);  // Brief completion signal
  digitalWrite(STATUS_LED, LOW);
  
  // Send completion acknowledgment
  Serial.println("SERVO_COMPLETE:OK");
  Serial.flush();
}

void resetAllServos() {
  if (!servos_initialized) return;
  
  Serial.println("SERVO_RESET:START");
  
  // Mark movement as in progress
  servo_movement_in_progress = true;
  servo_movement_start = millis();
  
  // ANTI-JITTER RESET: Sequential movement to down position
  for (int i = 0; i < NUM_SERVOS; i++) {
    servos[i].write(SERVO_DOWN_ANGLE);  // Use optimized down position
    delay(20);  // Brief delay between servos for smooth movement
  }
  
  // OPTIMIZED: Reduced settle time for faster reset while maintaining stability
  delay(SERVO_SETTLE_TIME);  // Use same settling time as normal commands
  
  // Mark movement as completed
  servo_movement_in_progress = false;
  
  // Signal reset completion with clear visual indicator
  for (int i = 0; i < 2; i++) {
    digitalWrite(STATUS_LED, HIGH);
    delay(80);  // Slightly shorter blink
    digitalWrite(STATUS_LED, LOW);
    delay(80);
  }
  
  Serial.println("SERVO_RESET:COMPLETE");
  Serial.flush();
}

void updateStatusLED() {
  // Slow pulse to show Arduino is running
  static unsigned long led_timer = 0;
  static bool led_state = false;
  
  if (millis() - led_timer > 1000) {
    led_state = !led_state;
    digitalWrite(STATUS_LED, led_state);
    led_timer = millis();
  }
}

void blinkReady() {
  // Fast blinks to signal ready
  for (int i = 0; i < 3; i++) {
    digitalWrite(STATUS_LED, HIGH);
    delay(100);
    digitalWrite(STATUS_LED, LOW);
    delay(100);
  }
}
