# R1 Add-on 2 – Front Gripper

![R1 lifting a ping-pong ball](Images/R1_gripper_lifted.png)

A lifting claw in place of the front bumper. One servo opens and closes the claw, a second one lifts the arm. It grips things **15–42 mm wide** (a ping-pong ball, a small can, a foam cube, a LEGO® brick) and lifts them about **40 mm**. The line-sensor bracket can stay fitted, so line-follow still works.

![R1 with the gripper](Images/R1_with_gripper.png)

## Parts

| Printed (`STL/`) | Qty | Notes |
|---|---|---|
| `gripper_base.stl` | 1 | Bolts on with the 2 bumper screws; holds the LIFT servo on its side |
| `gripper_arm.stl` | 1 | U-shaped lift arm with the claw frame and the fixed finger |
| `claw_jaw.stl` | 1 | The moving finger, on the CLAW servo |
| `pivot_spacer.stl` | 1 | Spacer for the arm's free pivot |
| `BED_front_gripper_all_parts.stl` | – | All 4 parts on one bed |

| Hardware | Qty |
|---|---|
| SG90 or MG90S micro servos (MG90S metal gears recommended for the lift) with single-arm horns and mounting screws | 2 |
| M2 × 8 self-tapping screws (horn screws) | 2 |
| M3 × 12 pan-head screw (arm pivot) | 1 |
| Servo extension lead, 15–20 cm (for the claw servo) | 1 |
| 5 V buck converter, 1 A or more (mini-360, LM2596 module…) | 1 |
| The 2 bumper screws (M3 × 10 + nuts) | reuse |

**Print:** PLA or PETG, 0.2 mm, 3 walls, 30 % infill. Each part is saved in its print orientation (the arm stands on its claw end). If your slicer flags an overhang, turn on supports *touching the bed only*.

## Assembly

1. **Centre both servos first.** Set `CLAW_SERVO = A5;` and `LIFT_SERVO = 4;` in the sketch, connect both servos, upload and switch on. The claw servo goes to *open* and the lift servo to *down*. Switch off. Fit every horn in this position.
2. **Base.** Unbolt the front bumper. Bolt the gripper base on in its place with the same 2 × M3 × 10 screws and nuts.
3. **Lift servo.** Lay the lift servo on its side in the cage in the middle of the base, shaft pointing to the robot's right, and fix it with its 2 screws.
4. **Claw servo.** Fix the claw servo in the frame at the front of the arm, shaft down.
5. **Jaw.** Push a horn into the slot under the jaw. Press the jaw onto the claw servo's shaft, **fully open**. Fix it with an M2 × 8.
6. **Arm.** Put a horn into the slot on the right arm. Fit the right arm onto the lift servo shaft with the arm **down**, and fix it with an M2 × 8. Put the spacer between the left arm and the base and screw the M3 × 12 through the left arm and spacer into the base. Tighten it until it touches, then back it off a quarter turn so the arm swings freely.
7. **Wires.** Plug the extension lead onto the claw servo and run it along the arm, leaving a loop at the pivot so the arm can lift. Run both servo leads under the plate and up through a wire hole into the body.

## Wiring

| From | To |
|---|---|
| Claw servo signal (orange) | Uno **A5** (instead of the tail lights) |
| Lift servo signal (orange) | Uno **D4** (instead of the headlights) |
| Both servos + / − | 5 V buck converter output. Feed the converter from the battery **after the roof switch**, and join its − to the Uno GND |

Two servos that grip hard can draw more current than the L298N's 5 V regulator gives, so use the buck converter. If the Uno resets when the claw closes, add a 470 µF capacitor across the servo + and −.

## Code

In `Arduino/Robot1_BT_Car/Robot1_BT_Car.ino`, under *add-on packs*:

```cpp
const int8_t CLAW_SERVO = A5;
const int8_t LIFT_SERVO = 4;
```

| Setting | Default | What it does |
|---|---|---|
| `CLAW_OPEN_DEG` / `CLAW_CLOSED_DEG` | 90 / 150 | Make `CLAW_CLOSED_DEG` smaller for a gentler grip. If the claw opens instead of closing, use 30 |
| `LIFT_DOWN_DEG` / `LIFT_UP_DEG` | 90 / 140 | If the arm goes down instead of up, use 40 |

The servos move slowly (about 130° a second) so the claw doesn't throw what it holds.

**Driving it:** app buttons CLAW and ARM, or the IR remote's **5** (claw) and **\*** (arm), or send `O`/`C` (open/close) and `E`/`e` (up/down).

## Fit checks (`python front_gripper.py`)

- Every part prints as one piece
- The arm lifts 0 … 55° clear of the base, the robot and the line-sensor bracket
- The jaw closes 0 … 70° clear of the arm and the claw servo
- The claw opens 42.5 mm; the fingers stay 2 mm above the floor; lift about 44 mm
- The lift servo is clear of the base (a notch takes its rear mounting tab)
