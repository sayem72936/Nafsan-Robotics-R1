# R1 Add-on 5 – Front Plate Pack

Three swappable fronts. Each one replaces the standard bumper and uses the same 2 screws (M3 × 10 + nuts, outer front holes). The line-sensor bracket can stay fitted with all three.

| Bump bumper | Sumo wedge | Ball scoop |
|---|---|---|
| ![bump bumper](Images/R1_with_bump_bumper.png) | ![sumo wedge](Images/R1_with_sumo_wedge.png) | ![ball scoop](Images/R1_with_ball_scoop.png) |
| Feels what it hits | Robot-sumo pushing games | Dribbles a ping-pong ball |

## Bump bumper

A sprung bar in front of 2 micro switches. The HC-SR04 misses thin chair legs, glass, soft things and low edges; the bumper doesn't. When the bar is pushed, the robot stops (manual and line-follow modes) or backs off and turns (AUTO AVOID).

![bumper from above](Images/bump_bumper_top.png)

The springs are printed: two thin leaves (0.9 mm) hold the bar. It moves 2 mm and then the leaves rest on the frame, so a hard knock can't break them. About 160 g per mm pushes it in.

| Parts | Qty |
|---|---|
| `STL/bump_bumper.stl` (one piece: frame, springs and bar) | 1 |
| Micro switch with lever, 20 × 10 × 6.4 mm (SS-5GL / KW12-3 size) | 2 |
| M2 × 10 self-tapping screws | 4 |
| Thin wire, 2 colours | 30 cm |

**Print** flat, as saved: **PETG** is best (the springs last for years); PLA works. 0.2 mm, **0.4 mm nozzle**, 3 walls, 30 % infill. The 0.9 mm leaves are exactly 2 lines wide, so check them in the slicer preview: there must be no gap.

**Assembly**

1. Screw each switch onto the shelf behind the bar with 2 × M2 × 10, lever toward the bar. The holes are slots: slide the switch forward until its lever *just* touches the bar's pusher tab, then tighten.
2. Press the bar: each switch must click. Let go: both must click back.
3. Bolt the bumper on in place of the standard bumper.

**Wiring:** solder the 2 switches **in parallel**: both **COM** tabs to one wire, both **NO** tabs to the other.

| From | To |
|---|---|
| Switches COM | GND |
| Switches NO | Uno **D11**, on the same pin as the IR receiver's OUT (the IR remote keeps working) |

No IR receiver? Use D11 anyway. Any other free pin works too (set `BUMP_PIN` to it).

**Code:** in `Arduino/Robot1_BT_Car/Robot1_BT_Car.ino`, under *add-on packs*:

```cpp
const int8_t BUMP_PIN   = 11;
```

On D11 the sketch tells a bump from the IR remote by its length: a remote never holds the line low for more than 12 ms, so a press longer than that is a bump. (Signals from the remote are lost while the bumper is pressed.)

## Sumo wedge

A low blade that slides under the other robot and pushes it out of the ring. Its edge is 1 mm above the floor. No electronics: you drive it.

**Print** as saved (top face on the bed, the blade leans up): PLA, 0.2 mm, 4 walls, 30 % infill.

## Ball scoop

A C-shaped catcher in front of the robot. Drive into a 40 mm ping-pong ball and the robot pushes it along and can turn with it. Robot football! The opening is 42 mm wide.

**Print** as saved: PLA, 0.2 mm, 3 walls, 20 % infill.

## Fit checks (`python front_plate_pack.py`)

- Every front prints as one piece
- All three fronts and the switches are clear of the chassis plate, shell, line-sensor bracket and line sensors, motors and wheels
- The bumper's bar and springs join the frame only at the spring roots, so the bar can move
- Spring: 1.56 N/mm, stops after 2 mm, leaf strain 0.53 % (PLA is fine below about 1 %)
- Sumo wedge edge 1.0 mm above the floor; ball scoop opening 42.2 mm for a 40 mm ball
