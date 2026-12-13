# R1 Add-on 1 – Pan Sonar Head

![R1 with the pan sonar head](Images/R1_pan_head_looking_left.png)

The HC-SR04 "eyes" move out of the shell into a robot head on top of a servo. The robot can now look left and right. In **AUTO AVOID** mode it stops at an obstacle, looks both ways and turns to the side with more room, instead of guessing. From the app you can make it look around with the ◀ LOOK / LOOK ▶ buttons.

| | |
|---|---|
| ![on the robot](Images/R1_with_pan_head.png) | ![parts](Images/parts_exploded.png) |

## Parts

| Printed (`STL/`) | Qty | Notes |
|---|---|---|
| `pan_base_tower.stl` | 1 | Roof base with the servo tower |
| `pan_head.stl` | 1 | Holds the HC-SR04; sits on the servo horn |
| `eye_cap_cable_LEFT.stl` | 1 | Closes the shell's left eye hole; the wires go in through its slot |
| `eye_cap_blank_RIGHT.stl` | 1 | Closes the right eye hole |
| `BED_pan_sonar_head_all_parts.stl` | – | All 4 parts on one bed |

| Hardware | Qty |
|---|---|
| SG90 (or MG90S) micro servo, with its single-arm horn and 2 mounting screws | 1 |
| M3 × 12 screws, M3 washers, M3 nuts | 4 each |
| M2 × 8 self-tapping screw (horn screw; the one in the servo bag is too short) | 1 |
| Female–female jumper wires, 20 cm (to extend the HC-SR04) | 4 |

**Print:** PLA, 0.2 mm, 3 walls, 20 % infill. The head prints face-down, the eye caps flat. If your slicer flags an overhang, turn on supports *touching the bed only*.

## Assembly

1. **Move the HC-SR04.** Take the shell off, unclip the HC-SR04 from behind the eyes and unplug its 4 wires.
2. **Base.** Put the base on the front of the roof (the tower near the eyes, the engraved NAFSAN on top). Fit 4 × M3 × 12 from the top through the base and the roof honeycomb, with a washer and nut under the roof.
3. **Servo.** Drop the SG90 into the tower, shaft up, cable toward the front slot, and fix it with its 2 screws.
4. **Centre the servo before you fit the horn.** Set `PAN_SERVO = 13;` in the sketch (see Code below), connect the servo, upload and switch on. The servo goes to the centre position. Switch off.
5. **Head.** Clip the HC-SR04 into the head from the open back, its two transducers through the eye holes. Push the horn into the slot under the head, then press the head onto the servo shaft so it looks straight ahead. Screw the M2 × 8 through the hole in the top of the head into the shaft.
6. **Wires.** Plug the 4 jumpers onto the HC-SR04. Run them and the servo lead down through the hole in the head floor, along the groove in the base, over the front of the roof and in through the **left** eye hole. Leave a loop under the head so it can turn 90° each way.
7. **Eye caps.** Push the C-shaped cap into the left eye hole around the wires (slot toward the wires), and the blank cap into the right one. Small ribs hold them tight.
8. Wire up as below and refit the shell.

## Wiring

| From | To |
|---|---|
| HC-SR04 VCC / TRIG / ECHO / GND | Same as before: Uno 5V / A0 / A1 / GND |
| Servo signal (orange) | Uno **D13** (unplug the status LED if you fitted one) |
| Servo + (red) / − (brown) | L298N **5V** / GND |

## Code

In `Arduino/Robot1_BT_Car/Robot1_BT_Car.ino`, under *add-on packs*:

```cpp
const int8_t PAN_SERVO  = 13;
```

| Setting | Default | What it does |
|---|---|---|
| `PAN_CENTER_DEG` | 90 | Trim it (e.g. 85 or 95) until the head looks straight ahead |
| `PAN_LOOK_DEG` | 60 | How far it turns to look left / right |
| `PAN_LEFT_DIR` | 1 | Set to -1 if ◀ LOOK makes it look right |
| `PAN_SETTLE_MS` | 350 | Wait after turning before it trusts the distance |

The servo switches off 0.8 s after the head stops moving. That saves power and stops it buzzing; the gears hold the head in place. The head twitches when you upload or press reset: the Uno's bootloader blinks D13. That's normal.

## Fit checks (`python pan_sonar_head.py`)

- Every part prints as one piece
- The base is clear of the shell; the servo is clear of the tower
- The roof nuts are clear of the Uno, battery holder and L298N
- The head turns −90° … +90° without touching the servo, tower, base or screws
- The HC-SR04 sits between its stops and hooks
- The eye caps fit the shell holes (only the crush ribs overlap: 1.6 and 2.4 mm³)
