/*
  ============================================================================
   ROBOT 1  -  Bluetooth controlled 4WD robot
  ============================================================================
   Hardware : Arduino Uno, HC-05 (or HC-06) Bluetooth, L298N motor driver,
              4x TT gear motors, HC-SR04 ultrasonic "eyes",
              optional: 2 white LEDs (head), 2 red LEDs (tail), buzzer,
                        3x IR line sensors (TCRT5000 modules)
   Phone app: Robot1_Controller.aia (MIT App Inventor)  - or any
              "Bluetooth RC car" app that sends the characters below.

   Commands (single characters, 9600 baud):
     F forward      B back        L spin left     R spin right    S stop
     G fwd-left     I fwd-right   H back-left     J back-right
     0..9 speed (10%..90%)        q speed 100%
     W/w headlights on/off        U/u tail lights on/off
     V/v horn on/off              X/x obstacle-avoid mode on/off
     M manual mode  A obstacle-avoid mode   N line-follow mode
     D  stop everything (all modes off, lights off)
     #  "smart app" hello: enables the connection-lost failsafe and
        distance telemetry (sent by the Robot 1 app on connect)

   Wiring: see README.md in the Robot 1 folder.
  ============================================================================
*/
#include <SoftwareSerial.h>

// ---------------- pins ----------------
const uint8_t BT_RX      = 2;   // Arduino RX  <- HC-05 TXD
const uint8_t BT_TX      = 3;   // Arduino TX  -> HC-05 RXD (through 1k/2k divider!)
const uint8_t HEADLIGHTS = 4;
const uint8_t ENA        = 5;   // L298N ENA (PWM) - LEFT motors
const uint8_t ENB        = 6;   // L298N ENB (PWM) - RIGHT motors
const uint8_t IN1        = 7;
const uint8_t IN2        = 8;
const uint8_t IN3        = 9;
const uint8_t IN4        = 10;
const uint8_t BUZZER     = 12;
const uint8_t STATUS_LED = 13;
const uint8_t TRIG       = A0;
const uint8_t ECHO       = A1;
const uint8_t LINE_L     = A2;
const uint8_t LINE_C     = A3;
const uint8_t LINE_R     = A4;
const uint8_t TAILLIGHTS = A5;

// ---------------- tuning ----------------
// If a side turns the wrong way, flip its value here (no rewiring needed).
const bool  INVERT_LEFT       = false;
const bool  INVERT_RIGHT      = false;
const int   STOP_DISTANCE_CM  = 15;    // manual mode: refuses to drive into walls
const int   AVOID_DISTANCE_CM = 25;    // auto mode: start avoiding below this
const int   TURN_SPEED_PCT    = 80;    // spin speed relative to drive speed
const int   CURVE_INNER_PCT   = 35;    // inner wheels in G/I/H/J curves
const bool  LINE_ON_BLACK     = HIGH;  // most TCRT5000 modules output HIGH on black
const unsigned long FAILSAFE_MS = 700; // stop if the smart app goes silent

SoftwareSerial bt(BT_RX, BT_TX);

enum Mode { MANUAL, AVOID, LINE };
Mode mode = MANUAL;

int  speedPwm   = 200;        // 0..255
char driveCmd   = 'S';
bool hornOn     = false;
bool smartApp   = false;
unsigned long lastRx = 0, lastPing = 0, lastTelemetry = 0;
int  distanceCm = 999;

// ---------------- motors ----------------
void sideOut(uint8_t en, uint8_t a, uint8_t b, int pwm, bool inv) {
  if (inv) pwm = -pwm;
  pwm = constrain(pwm, -255, 255);
  digitalWrite(a, pwm > 0);
  digitalWrite(b, pwm < 0);
  analogWrite(en, abs(pwm));
}

void drive(int left, int right) {
  sideOut(ENA, IN1, IN2, left, INVERT_LEFT);
  sideOut(ENB, IN3, IN4, right, INVERT_RIGHT);
}

void stopMotors() { drive(0, 0); }

void applyDrive(char c) {
  int s = speedPwm;
  int t = (long)speedPwm * TURN_SPEED_PCT / 100;
  int in = (long)speedPwm * CURVE_INNER_PCT / 100;
  switch (c) {
    case 'F': drive( s,  s);  break;
    case 'B': drive(-s, -s);  break;
    case 'L': drive(-t,  t);  break;
    case 'R': drive( t, -t);  break;
    case 'G': drive( in, s);  break;
    case 'I': drive( s, in);  break;
    case 'H': drive(-in, -s); break;
    case 'J': drive(-s, -in); break;
    default:  stopMotors();   break;
  }
}

bool goesForward(char c) { return c == 'F' || c == 'G' || c == 'I'; }

// ---------------- sensors ----------------
int readDistanceCm() {
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long us = pulseIn(ECHO, HIGH, 25000UL);   // ~4 m max
  if (us == 0) return 999;                            // nothing in range
  return us / 58;
}

void beep(int hz, int ms) { tone(BUZZER, hz, ms); }

void setLights(bool on) {
  digitalWrite(HEADLIGHTS, on);
  digitalWrite(TAILLIGHTS, on);
}

// ---------------- command handling ----------------
void setMode(Mode m) {
  mode = m;
  stopMotors();
  driveCmd = 'S';
  beep(m == MANUAL ? 1500 : (m == AVOID ? 2000 : 2500), 80);
}

void handle(char c) {
  if (c >= '0' && c <= '9') { speedPwm = map(c - '0', 0, 9, 90, 235); return; }
  switch (c) {
    case 'q': speedPwm = 255; return;
    case 'W': digitalWrite(HEADLIGHTS, HIGH); return;
    case 'w': digitalWrite(HEADLIGHTS, LOW);  return;
    case 'U': digitalWrite(TAILLIGHTS, HIGH); return;
    case 'u': digitalWrite(TAILLIGHTS, LOW);  return;
    case 'V': hornOn = true;  tone(BUZZER, 880); return;
    case 'v': hornOn = false; noTone(BUZZER);    return;
    case 'X': case 'A': setMode(AVOID);  return;
    case 'N': setMode(LINE);   return;
    case 'x': case 'M': setMode(MANUAL); return;
    case 'D': setMode(MANUAL); setLights(false); noTone(BUZZER); return;
    case '#': smartApp = true; beep(2600, 60); return;
    case 'F': case 'B': case 'L': case 'R': case 'S':
    case 'G': case 'I': case 'H': case 'J':
      if (mode != MANUAL) setMode(MANUAL);   // touching the D-pad takes over
      driveCmd = c;
      if (goesForward(c) && distanceCm < STOP_DISTANCE_CM) { stopMotors(); beep(400, 120); return; }
      applyDrive(c);
      return;
    default: return;   // ignore \r \n and unknown characters
  }
}

// ---------------- autonomous behaviours ----------------
void obstacleAvoid() {
  static unsigned long until = 0;
  static uint8_t step = 0;            // 0 cruise, 1 reverse, 2 turn
  static bool turnLeft = true;
  unsigned long now = millis();
  int cruise = min(speedPwm, 190);

  switch (step) {
    case 0:
      if (distanceCm < AVOID_DISTANCE_CM) {
        stopMotors(); beep(1000, 60);
        step = 1; until = now + 350;
        drive(-cruise, -cruise);
      } else {
        drive(cruise, cruise);
      }
      break;
    case 1:
      if (now > until) {
        step = 2; until = now + 300 + random(0, 400);
        turnLeft = random(0, 2);
        if (turnLeft) drive(-cruise, cruise); else drive(cruise, -cruise);
      }
      break;
    case 2:
      if (now > until) step = (distanceCm < AVOID_DISTANCE_CM) ? 1 : 0;
      if (step == 1) { until = now + 250; drive(-cruise, -cruise); }
      break;
  }
}

void lineFollow() {
  static int8_t lastSeen = 0;          // -1 left, 0 centre, 1 right
  bool l = digitalRead(LINE_L) == LINE_ON_BLACK;
  bool c = digitalRead(LINE_C) == LINE_ON_BLACK;
  bool r = digitalRead(LINE_R) == LINE_ON_BLACK;
  int s = min(speedPwm, 170);          // slower is more reliable

  if (distanceCm < STOP_DISTANCE_CM) { stopMotors(); return; }   // something on the track
  if (c && !l && !r)      { drive(s, s);              lastSeen = 0; }
  else if (l && !r)       { drive(s / 4, s);          lastSeen = -1; }
  else if (r && !l)       { drive(s, s / 4);          lastSeen = 1; }
  else if (l && c && r)   { drive(s, s); }            // crossing / thick line
  else {                                              // line lost: search
    if (lastSeen < 0)      drive(-s / 2, s);
    else if (lastSeen > 0) drive(s, -s / 2);
    else                   drive(s / 2, s / 2);
  }
}

// ---------------- setup / loop ----------------
void setup() {
  uint8_t outs[] = {ENA, ENB, IN1, IN2, IN3, IN4, HEADLIGHTS, TAILLIGHTS, BUZZER, STATUS_LED, TRIG};
  for (uint8_t p : outs) pinMode(p, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(LINE_L, INPUT);
  pinMode(LINE_C, INPUT);
  pinMode(LINE_R, INPUT);
  stopMotors();

  Serial.begin(9600);       // USB debug
  bt.begin(9600);           // HC-05 / HC-06 default baud rate
  randomSeed(analogRead(LINE_L) + micros());

  // hello: lights blink + two-tone chirp
  setLights(true);  beep(1800, 90); delay(120); beep(2400, 90); delay(150);
  setLights(false);
  Serial.println(F("Robot 1 ready - waiting for Bluetooth commands"));
}

void loop() {
  unsigned long now = millis();

  // 1) read every waiting command character
  while (bt.available()) {
    char c = bt.read();
    lastRx = now;
    handle(c);
  }
  while (Serial.available()) handle(Serial.read());   // drive from Serial Monitor too

  // 2) measure distance every 60 ms
  if (now - lastPing >= 60) {
    lastPing = now;
    distanceCm = readDistanceCm();
    if (mode == MANUAL && goesForward(driveCmd) && distanceCm < STOP_DISTANCE_CM) {
      stopMotors();
      driveCmd = 'S';
      beep(400, 120);
    }
  }

  // 3) failsafe: the Robot 1 app repeats the held button every 200 ms,
  //    so silence means the phone disconnected -> stop.
  if (smartApp && mode == MANUAL && driveCmd != 'S' && now - lastRx > FAILSAFE_MS) {
    stopMotors();
    driveCmd = 'S';
  }

  // 4) autonomous modes
  if (mode == AVOID) obstacleAvoid();
  else if (mode == LINE) lineFollow();

  // 5) telemetry to the app (distance in cm, one line)
  if (smartApp && now - lastTelemetry >= 400) {
    lastTelemetry = now;
    bt.println(distanceCm >= 999 ? 0 : distanceCm);
  }

  digitalWrite(STATUS_LED, (mode != MANUAL) || ((now / 500) % 2 && driveCmd != 'S'));
}
