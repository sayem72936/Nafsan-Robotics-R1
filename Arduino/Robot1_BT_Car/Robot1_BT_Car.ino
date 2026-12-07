/*
  ============================================================================
   ROBOT 1  -  Bluetooth + IR remote controlled 4WD robot
  ============================================================================
   Hardware : Arduino Uno, HC-05 (or HC-06) Bluetooth, L298N motor driver,
              4x TT gear motors, HC-SR04 ultrasonic "eyes",
              optional: 2 white LEDs (head), 2 red LEDs (tail), buzzer,
                        3x IR line sensors (TCRT5000 modules),
                        IR receiver (VS1838B / KY-022) + 17-key IR remote
   Phone app: Robot1_Controller.aia (MIT App Inventor)  - or any
              "Bluetooth RC car" app that sends the characters below.
   No extra libraries needed (the IR decoder is built in).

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

   IR remote (the common 17-key remote: arrows, OK, 0-9, * and #):
     arrows  drive while held (releasing the key stops)    OK  stop
     1 3 7 9 curves (fwd-left, fwd-right, back-left, back-right)
     2 / 8   faster / slower       5  horn (while held)    *  lights on/off
     4 avoid mode   6 line-follow mode   0 manual mode     #  stop everything
   Another remote? Open the Serial Monitor (9600 baud): every key prints its
   code. Put your codes in IR_KEYS below.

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
const uint8_t IR_PIN     = 11;  // IR receiver OUT (must stay on D11: the decoder reads PB3 directly)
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

// IR remote: NEC command codes of the common 17-key remote.
// Different remote? Watch the Serial Monitor while pressing its keys and change the codes here.
struct IrKey { uint8_t code; char cmd; };
const IrKey IR_KEYS[] = {
  {0x46, 'F'}, {0x15, 'B'}, {0x44, 'L'}, {0x43, 'R'}, {0x40, 'S'},   // up down left right OK
  {0x16, 'G'}, {0x0D, 'I'}, {0x08, 'H'}, {0x5A, 'J'},                // 1 3 7 9: curves
  {0x19, '+'}, {0x1C, '-'},                                          // 2 faster, 8 slower
  {0x0C, 'A'}, {0x5E, 'N'}, {0x52, 'M'},                             // 4 avoid, 6 line, 0 manual
  {0x18, 'V'}, {0x42, 'T'}, {0x4A, 'D'},                             // 5 horn, * lights, # stop all
};
const int  IR_ADDRESS     = 0x00;      // remote's address byte; -1 = obey any NEC remote
const unsigned long IR_RELEASE_MS = 250;   // no repeat signal for this long = key released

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
bool isDrive(char c) { return c && strchr("FBLRSGIHJ", c) != NULL; }

// ---------------- sensors ----------------
int readDistanceCm() {
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  // pulseInLong times with micros(), so the IR timer interrupt doesn't make it read short
  unsigned long us = pulseInLong(ECHO, HIGH, 25000UL);   // ~4 m max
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

// ---------------- IR remote (NEC protocol) ----------------
// Timer1 samples the receiver every 50 us and decodes NEC frames in the background.
// No library: IRremote would take Timer2, which tone() needs for the buzzer.
// (Timer1 normally does PWM on D9/D10; here those pins are plain on/off IN3/IN4.)
volatile uint8_t  irState = 0, irBitCount = 0, irTicks = 0;
volatile bool     irMark = false;                // true while the receiver sees IR (its OUT is LOW)
volatile uint32_t irBits = 0;
volatile uint8_t  irCode = 0, irAddr = 0;
volatile bool     irGotCode = false, irGotRepeat = false;

ISR(TIMER1_COMPA_vect) {
  bool mark = !(PINB & _BV(PB3));                // D11
  if (mark == irMark) { if (irTicks < 255) irTicks++; return; }
  uint8_t t = irTicks;                           // length of the pulse that just ended (x 50 us)
  irMark = mark;
  irTicks = 1;
  if (!mark) {                                   // an IR burst just ended
    if (t >= 150 && t <= 210) irState = 1;       // 9 ms leader
    else if (t > 20) irState = 0;                // too long for a data bit: start again
  } else if (irState == 1) {                     // the gap after the leader
    if (t >= 70 && t <= 110) { irState = 2; irBitCount = 0; irBits = 0; }   // 4.5 ms: 32 bits follow
    else { if (t >= 35 && t <= 56) irGotRepeat = true; irState = 0; }      // 2.25 ms: key still held
  } else if (irState == 2) {                     // the gap after a data bit: 0.56 ms = 0, 1.69 ms = 1
    if (t > 50) { irState = 0; return; }
    if (t > 22) irBits |= 1UL << irBitCount;
    if (++irBitCount == 32) {
      uint8_t cmd = irBits >> 16;
      if ((uint8_t)(cmd ^ (irBits >> 24)) == 0xFF) { irCode = cmd; irAddr = irBits; irGotCode = true; }
      irState = 0;
    }
  }
}

void irBegin() {
  pinMode(IR_PIN, INPUT_PULLUP);
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = _BV(WGM12) | _BV(CS11);               // CTC mode, 16 MHz / 8 = 2 MHz
  OCR1A  = 99;                                   // 100 counts = 50 us
  TCNT1  = 0;
  TIMSK1 = _BV(OCIE1A);
  interrupts();
}

char irLookup(uint8_t code) {
  for (const IrKey &k : IR_KEYS) if (k.code == code) return k.cmd;
  return 0;
}

void irKey(char c, bool repeat) {
  lastRx = millis();                             // IR driving must not trip the phone-app failsafe
  switch (c) {
    case '+': if (!repeat) { speedPwm = min(speedPwm + 25, 255); beep(2200, 40); } return;
    case '-': if (!repeat) { speedPwm = max(speedPwm - 25, 90);  beep(1200, 40); } return;
    case 'T': if (!repeat) setLights(!digitalRead(HEADLIGHTS)); return;
    default:
      if (isDrive(c)) handle(c);                 // repeats keep the robot moving
      else if (!repeat) handle(c);               // V horn, A N M modes, D stop all
  }
}

void irPoll(unsigned long now) {
  static char held = 0;                          // command of the key being held, 0 = none
  static unsigned long lastSeen = 0;

  noInterrupts();
  bool gotCode = irGotCode, gotRepeat = irGotRepeat;
  uint8_t code = irCode, addr = irAddr;
  irGotCode = irGotRepeat = false;
  interrupts();

  if (gotCode) {
    char c = (IR_ADDRESS < 0 || addr == IR_ADDRESS) ? irLookup(code) : 0;
    Serial.print(F("IR address 0x")); Serial.print(addr, HEX);
    Serial.print(F("  code 0x"));     Serial.print(code, HEX);
    Serial.println(c ? "" : "  (not used)");
    if (c) {
      // some remotes resend the whole code instead of a repeat signal: treat that as held too
      irKey(c, c == held && now - lastSeen < IR_RELEASE_MS);
      held = c;
      lastSeen = now;
    }
  } else if (gotRepeat && held && now - lastSeen < IR_RELEASE_MS) {
    irKey(held, true);
    lastSeen = now;
  }

  if (held && now - lastSeen > IR_RELEASE_MS) {  // key released
    if (isDrive(held) && mode == MANUAL) { stopMotors(); driveCmd = 'S'; }
    if (held == 'V') handle('v');
    held = 0;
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
  irBegin();

  // hello: lights blink + two-tone chirp
  setLights(true);  beep(1800, 90); delay(120); beep(2400, 90); delay(150);
  setLights(false);
  Serial.println(F("Robot 1 ready - waiting for Bluetooth or IR remote commands"));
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
  irPoll(now);                                        // IR remote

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

  // 5) telemetry to the app (distance in cm, one line). Not while an IR signal is coming in:
  //    sending a byte holds off interrupts for ~1 ms, which would spoil the IR timing.
  if (smartApp && now - lastTelemetry >= 400 && irState == 0 && !irMark) {
    lastTelemetry = now;
    bt.println(distanceCm >= 999 ? 0 : distanceCm);
  }

  digitalWrite(STATUS_LED, (mode != MANUAL) || ((now / 500) % 2 && driveCmd != 'S'));
}
