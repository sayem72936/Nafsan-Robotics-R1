/*
  ============================================================================
   ROBOT 1  -  Bluetooth + IR remote controlled 4WD robot
  ============================================================================
   Hardware : Arduino Uno, HC-05 (or HC-06) Bluetooth, L298N motor driver,
              4x TT gear motors, HC-SR04 ultrasonic "eyes",
              optional: 2 white LEDs (head), 2 red LEDs (tail), buzzer,
                        3x IR line sensors (TCRT5000 modules),
                        IR receiver (VS1838B / KY-022) + 17-key IR remote,
                        R1 add-on packs (pan sonar head, front gripper, bump bumper)
   Phone app: Robot1_Controller.aia (MIT App Inventor)  - or any
              "Bluetooth RC car" app that sends the characters below.
   No extra libraries needed (the IR decoder and the servo driver are built in).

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
   Add-on packs (switch them on under "add-on packs" below):
     O / C  gripper claw open / close      E / e  gripper arm up / down
     < > ^  pan head: look left / look right / look ahead
     With the pan head, avoid mode looks both ways and turns to the clearer side.
     With the bump bumper, every mode stops (or backs off) when the bumper is hit.

   IR remote (the common 17-key remote: arrows, OK, 0-9, * and #):
     arrows  drive while held (releasing the key stops)    OK  stop
     1 3 7 9 curves (fwd-left, fwd-right, back-left, back-right)
     2 / 8   faster / slower       5  horn (while held)    *  lights on/off
     4 avoid mode   6 line-follow mode   0 manual mode     #  stop everything
   With the gripper fitted:  5 = claw open/close,  * = arm up/down.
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

// ---------------- add-on packs ----------------
// Every Uno pin is in use, so each add-on borrows the pin of an optional extra.
// Fitted an add-on? Change its -1 to the pin shown. The extra on that pin then switches off.
const int8_t PAN_SERVO  = -1;   // pan sonar head servo        -> 13 (status LED goes off)
const int8_t CLAW_SERVO = -1;   // front gripper claw servo    -> A5 (no tail lights)
const int8_t LIFT_SERVO = -1;   // front gripper lift servo    -> 4  (no headlights)
const int8_t BUMP_PIN   = -1;   // bump bumper switches to GND -> 11 (shared with the IR receiver, both work)
                                //                                or any pin you freed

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

// add-on servo angles (0..180). Fit each servo horn with the part in its start position:
// power up the robot (the servos go to PAN_CENTER / CLAW_OPEN / LIFT_DOWN), then fit the horn.
// A servo turns the wrong way? Mirror its angle around 90 (e.g. 150 -> 30).
const int   PAN_CENTER_DEG  = 90;      // trim this until the head looks straight ahead
const int   PAN_LOOK_DEG    = 60;      // how far the head turns to look left / right
const int   PAN_LEFT_DIR    = 1;       // -1 if '<' makes the head look right
const unsigned long PAN_SETTLE_MS  = 350;   // wait this long after turning the head before using the distance
const unsigned long PAN_RELEASE_MS = 800;   // head servo off after this long still (saves power, no buzz)
const int   CLAW_OPEN_DEG   = 90;
const int   CLAW_CLOSED_DEG = 150;     // less = gentler grip
const int   LIFT_DOWN_DEG   = 90;
const int   LIFT_UP_DEG     = 140;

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
bool lightsOn   = false;
bool clawClosed = false, liftUp = false;
bool smartApp   = false;
unsigned long lastRx = 0, lastPing = 0, lastTelemetry = 0;
int  distanceCm = 999;

// IR decoder state (filled in by the Timer1 interrupt, see "IR remote" below)
volatile uint8_t  irState = 0, irBitCount = 0, irTicks = 0;
volatile bool     irMark = false;                // true while the receiver sees IR (its OUT is LOW)
volatile uint32_t irBits = 0;
volatile uint8_t  irCode = 0, irAddr = 0;
volatile bool     irGotCode = false, irGotRepeat = false;


// pins lent to add-ons are left alone by the lights and the status LED
bool pinBorrowed(uint8_t p) {
  int8_t q = p;
  return q == PAN_SERVO || q == CLAW_SERVO || q == LIFT_SERVO || q == BUMP_PIN;
}
void outPin(uint8_t p, bool v) { if (!pinBorrowed(p)) digitalWrite(p, v); }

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
  lightsOn = on;
  outPin(HEADLIGHTS, on);
  outPin(TAILLIGHTS, on);
}

// ---------------- add-on servos ----------------
// Timer1 also makes the servo pulses (COMPB interrupt): one servo after the other, then a pause,
// every 20 ms. No Servo library: it wants Timer1 for itself, and the IR decoder uses it too.
const uint8_t  SV_PAN = 0, SV_CLAW = 1, SV_LIFT = 2, SV_COUNT = 3;
const int8_t   SV_PIN[SV_COUNT]  = {PAN_SERVO, CLAW_SERVO, LIFT_SERVO};
const int      SV_STEP[SV_COUNT] = {8, 2, 2};      // degrees per 15 ms: the head turns fast, the gripper gently
const uint16_t SV_FRAME = 40000;                   // 20 ms in timer counts (0.5 us each)
volatile uint8_t  svDummy;                         // servos that are not fitted "pulse" this byte
volatile uint8_t *svPort[SV_COUNT];
uint8_t           svMask[SV_COUNT];
volatile uint16_t svTicks[SV_COUNT];
volatile bool     svOn[SV_COUNT];
volatile uint8_t  svIdx = 0;
int  svDeg[SV_COUNT], svTarget[SV_COUNT];
unsigned long svLastMove[SV_COUNT];

bool anyServo() { return PAN_SERVO >= 0 || CLAW_SERVO >= 0 || LIFT_SERVO >= 0; }

ISR(TIMER1_COMPB_vect) {
  static uint16_t used = 0;
  uint8_t i = svIdx;
  if (i > 0) *svPort[i - 1] &= ~svMask[i - 1];     // the previous servo's pulse ends
  if (i < SV_COUNT) {
    uint16_t t = svTicks[i];
    if (svOn[i]) *svPort[i] |= svMask[i];         // this servo's pulse starts
    OCR1B += t; used += t; svIdx = i + 1;
  } else {
    OCR1B += SV_FRAME - used; used = 0; svIdx = 0;   // the rest of the 20 ms
  }
}

void setTicks(uint8_t i, int deg) {
  uint16_t t = (544 + (long)deg * (2400 - 544) / 180) * 2;   // 544..2400 us, like the Servo library
  noInterrupts(); svTicks[i] = t; interrupts();
}

void servoBegin(uint8_t i, int deg) {
  svPort[i] = &svDummy; svMask[i] = 0; svOn[i] = false;
  svDeg[i] = svTarget[i] = deg; setTicks(i, deg);
  if (SV_PIN[i] < 0) return;
  pinMode(SV_PIN[i], OUTPUT); digitalWrite(SV_PIN[i], LOW);
  svPort[i] = portOutputRegister(digitalPinToPort(SV_PIN[i]));
  svMask[i] = digitalPinToBitMask(SV_PIN[i]);
  svOn[i] = true; svLastMove[i] = millis();
}

void servoTo(uint8_t i, int deg) {
  if (SV_PIN[i] < 0) return;
  svTarget[i] = constrain(deg, 0, 180);
  svOn[i] = true; svLastMove[i] = millis();
}

void servoUpdate(unsigned long now) {              // moves each servo a step towards its target
  static unsigned long last = 0;
  if (now - last < 15) return;
  last = now;
  for (uint8_t i = 0; i < SV_COUNT; i++) {
    if (SV_PIN[i] < 0) continue;
    int d = svTarget[i] - svDeg[i];
    if (d) { svDeg[i] += constrain(d, -SV_STEP[i], SV_STEP[i]); setTicks(i, svDeg[i]); svLastMove[i] = now; }
    else if (i == SV_PAN && now - svLastMove[i] > PAN_RELEASE_MS) svOn[i] = false;
  }
}

// Sending over Bluetooth holds off interrupts for ~1 ms a byte, which would stretch a servo pulse
// (a twitch). So telemetry waits for the pause between pulse trains.
bool servoQuiet(uint16_t counts) {
  if (!(svOn[0] || svOn[1] || svOn[2])) return true;
  noInterrupts(); uint8_t i = svIdx; uint16_t left = OCR1B - TCNT1; interrupts();
  return i == 0 && left > counts;
}

bool lookingAhead() {
  return PAN_SERVO < 0 || (svTarget[SV_PAN] == PAN_CENTER_DEG && svDeg[SV_PAN] == PAN_CENTER_DEG);
}

bool tooClose() { return distanceCm < STOP_DISTANCE_CM && lookingAhead(); }

// bump bumper: switches pull the pin LOW. On D11 it shares the IR receiver's line: an IR "signal"
// longer than 12 ms (no remote sends that) is the bumper.
bool bumped() {
  if (BUMP_PIN < 0) return false;
  if (BUMP_PIN == IR_PIN) return irMark && irTicks == 255;
  return digitalRead(BUMP_PIN) == LOW;
}

// ---------------- command handling ----------------
void setMode(Mode m) {
  mode = m;
  stopMotors();
  driveCmd = 'S';
  servoTo(SV_PAN, PAN_CENTER_DEG);
  beep(m == MANUAL ? 1500 : (m == AVOID ? 2000 : 2500), 80);
}

void handle(char c) {
  if (c >= '0' && c <= '9') { speedPwm = map(c - '0', 0, 9, 90, 235); return; }
  switch (c) {
    case 'q': speedPwm = 255; return;
    case 'W': outPin(HEADLIGHTS, HIGH); return;
    case 'w': outPin(HEADLIGHTS, LOW);  return;
    case 'U': outPin(TAILLIGHTS, HIGH); return;
    case 'u': outPin(TAILLIGHTS, LOW);  return;
    case 'O': servoTo(SV_CLAW, CLAW_OPEN_DEG);   clawClosed = false; return;
    case 'C': servoTo(SV_CLAW, CLAW_CLOSED_DEG); clawClosed = true;  return;
    case 'E': servoTo(SV_LIFT, LIFT_UP_DEG);     liftUp = true;      return;
    case 'e': servoTo(SV_LIFT, LIFT_DOWN_DEG);   liftUp = false;     return;
    case '<': servoTo(SV_PAN, PAN_CENTER_DEG + PAN_LEFT_DIR * PAN_LOOK_DEG); return;
    case '>': servoTo(SV_PAN, PAN_CENTER_DEG - PAN_LEFT_DIR * PAN_LOOK_DEG); return;
    case '^': servoTo(SV_PAN, PAN_CENTER_DEG); return;
    case 'V': hornOn = true;  tone(BUZZER, 880); return;
    case 'v': hornOn = false; noTone(BUZZER);    return;
    case 'X': case 'A': setMode(AVOID);  return;
    case 'N': setMode(LINE);   return;
    case 'x': case 'M': setMode(MANUAL); return;
    case 'D': setMode(MANUAL); setLights(false); noTone(BUZZER); return;   // (setMode centres the pan head)
    case '#': smartApp = true; beep(2600, 60); return;
    case 'F': case 'B': case 'L': case 'R': case 'S':
    case 'G': case 'I': case 'H': case 'J':
      if (mode != MANUAL) setMode(MANUAL);   // touching the D-pad takes over
      driveCmd = c;
      if (goesForward(c) && (tooClose() || bumped())) { stopMotors(); beep(400, 120); return; }
      applyDrive(c);
      return;
    default: return;   // ignore \r \n and unknown characters
  }
}

// ---------------- IR remote (NEC protocol) ----------------
// Timer1 samples the receiver every 50 us and decodes NEC frames in the background.
// No library: IRremote would take Timer2, which tone() needs for the buzzer.
// (Timer1 normally does PWM on D9/D10; here those pins are plain on/off IN3/IN4.)
ISR(TIMER1_COMPA_vect) {
  OCR1A += 100;                                  // next sample in 100 counts = 50 us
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

void timer1Begin() {                             // IR sampling (COMPA) + servo pulses (COMPB)
  pinMode(IR_PIN, INPUT_PULLUP);
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = _BV(CS11);                            // normal mode, 16 MHz / 8 = 2 MHz (0.5 us per count)
  TCNT1  = 0;
  OCR1A  = 100;
  OCR1B  = 1000;
  TIFR1  = _BV(OCF1A) | _BV(OCF1B);
  TIMSK1 = _BV(OCIE1A) | (anyServo() ? _BV(OCIE1B) : 0);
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
    case 'T':                                    // *: lights, or the gripper arm when it is fitted
      if (!repeat) { if (LIFT_SERVO >= 0) handle(liftUp ? 'e' : 'E'); else setLights(!lightsOn); }
      return;
    case 'V':                                    // 5: horn, or the gripper claw when it is fitted
      if (CLAW_SERVO >= 0) { if (!repeat) handle(clawClosed ? 'O' : 'C'); return; }
      if (!repeat) handle(c);
      return;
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
  static uint8_t step = 0;            // 0 cruise, 1 reverse, 2 turn, 3 look left, 4 look right
  static bool turnLeft = true;
  static int leftCm = 0;
  unsigned long now = millis();
  int cruise = min(speedPwm, 190);
  bool blocked = distanceCm < AVOID_DISTANCE_CM || bumped();

  switch (step) {
    case 0:
      if (blocked) {
        stopMotors(); beep(1000, 60);
        step = 1; until = now + 350;
        drive(-cruise, -cruise);
      } else {
        drive(cruise, cruise);
      }
      break;
    case 1:
      if (now > until) {
        if (PAN_SERVO >= 0) {                     // pan head: look both ways first
          stopMotors();
          servoTo(SV_PAN, PAN_CENTER_DEG + PAN_LEFT_DIR * PAN_LOOK_DEG);
          step = 3; until = now + PAN_SETTLE_MS;
        } else {                                  // no pan head: pick a side at random
          turnLeft = random(0, 2);
          step = 2; until = now + 300 + random(0, 400);
          if (turnLeft) drive(-cruise, cruise); else drive(cruise, -cruise);
        }
      }
      break;
    case 3:
      if (now > until) {
        leftCm = distanceCm;
        servoTo(SV_PAN, PAN_CENTER_DEG - PAN_LEFT_DIR * PAN_LOOK_DEG);
        step = 4; until = now + 2 * PAN_SETTLE_MS;
      }
      break;
    case 4:
      if (now > until) {                          // turn towards the side with more room
        turnLeft = leftCm >= distanceCm;
        servoTo(SV_PAN, PAN_CENTER_DEG);
        step = 2; until = now + 450;
        if (turnLeft) drive(-cruise, cruise); else drive(cruise, -cruise);
      }
      break;
    case 2:
      if (now > until) {
        if (blocked) { step = 1; until = now + 250; drive(-cruise, -cruise); }
        else step = 0;
      }
      break;
  }
}

void lineFollow() {
  static int8_t lastSeen = 0;          // -1 left, 0 centre, 1 right
  bool l = digitalRead(LINE_L) == LINE_ON_BLACK;
  bool c = digitalRead(LINE_C) == LINE_ON_BLACK;
  bool r = digitalRead(LINE_R) == LINE_ON_BLACK;
  int s = min(speedPwm, 170);          // slower is more reliable

  if (tooClose() || bumped()) { stopMotors(); return; }          // something on the track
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
  for (uint8_t p : outs) if (!pinBorrowed(p)) pinMode(p, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(LINE_L, INPUT);
  pinMode(LINE_C, INPUT);
  pinMode(LINE_R, INPUT);
  stopMotors();

  Serial.begin(9600);       // USB debug
  bt.begin(9600);           // HC-05 / HC-06 default baud rate
  randomSeed(analogRead(LINE_L) + micros());
  servoBegin(SV_PAN, PAN_CENTER_DEG);
  servoBegin(SV_CLAW, CLAW_OPEN_DEG);
  servoBegin(SV_LIFT, LIFT_DOWN_DEG);
  if (BUMP_PIN >= 0 && BUMP_PIN != IR_PIN) pinMode(BUMP_PIN, INPUT_PULLUP);
  timer1Begin();

  // hello: lights blink + two-tone chirp
  setLights(true);  beep(1800, 90); delay(120); beep(2400, 90); delay(150);
  setLights(false);
  Serial.println(F("Robot 1 ready - waiting for Bluetooth or IR remote commands"));
  if (PAN_SERVO >= 0)  Serial.println(F("Add-on: pan sonar head"));
  if (CLAW_SERVO >= 0) Serial.println(F("Add-on: gripper claw"));
  if (LIFT_SERVO >= 0) Serial.println(F("Add-on: gripper lift"));
  if (BUMP_PIN >= 0)   Serial.println(F("Add-on: bump bumper"));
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
  servoUpdate(now);                                   // add-on servos

  // 2) measure distance every 60 ms
  if (now - lastPing >= 60) {
    lastPing = now;
    distanceCm = readDistanceCm();
  }
  if (mode == MANUAL && goesForward(driveCmd) && (tooClose() || bumped())) {
    stopMotors();
    driveCmd = 'S';
    beep(400, 120);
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

  // 5) telemetry to the app (distance in cm, one line). Not while an IR signal is coming in,
  //    nor while servo pulses are due: sending a byte holds off interrupts for ~1 ms.
  if (smartApp && now - lastTelemetry >= 400 && irState == 0 && !irMark && servoQuiet(12000)) {
    lastTelemetry = now;
    bt.println(distanceCm >= 999 ? 0 : distanceCm);
  }

  outPin(STATUS_LED, (mode != MANUAL) || ((now / 500) % 2 && driveCmd != 'S'));
}
