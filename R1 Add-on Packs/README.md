# NAFSAN ROBOTICS R1 – Add-on Packs

Bolt-on upgrades for the [NAFSAN ROBOTICS R1](../README.md). Each pack has its own folder with print-ready STL files, pictures, a build guide and the Python script that generates it.

| Pack | What it does | Electronics | Uno pin it borrows |
|---|---|---|---|
| [1 – Pan Sonar Head](1%20-%20Pan%20Sonar%20Head/README.md) | The HC-SR04 moves into a robot head on a servo, so the robot looks left and right before it turns | 1 × SG90 servo | D13 (status LED) |
| [2 – Front Gripper](2%20-%20Front%20Gripper/README.md) | A claw that grabs and lifts a ping-pong ball, a small can or a foam cube | 2 × SG90 / MG90S servos | A5 (tail lights) + D4 (headlights) |
| [3 – Tank Tracks](3%20-%20Tank%20Tracks/README.md) | Printed tracks instead of the wheels, all 4 motors still drive | none | none |
| [4 – Camera Mast](4%20-%20Camera%20Mast/README.md) | A tilting mast for an ESP32-CAM (live video on your phone), or a phone holder | ESP32-CAM (optional) | none |
| [5 – Front Plate Pack](5%20-%20Front%20Plate%20Pack/README.md) | 3 swappable fronts: a bump-switch bumper, a sumo wedge, a ball scoop | 2 micro switches (bumper only) | D11 (shared with the IR receiver) |

| | | |
|---|---|---|
| ![pan head](1%20-%20Pan%20Sonar%20Head/Images/R1_with_pan_head.png) | ![gripper](2%20-%20Front%20Gripper/Images/R1_gripper_lifted.png) | ![tank tracks](3%20-%20Tank%20Tracks/Images/R1_with_tank_tracks.png) |
| ![camera mast](4%20-%20Camera%20Mast/Images/R1_with_camera_mast.png) | ![bump bumper](5%20-%20Front%20Plate%20Pack/Images/R1_with_bump_bumper.png) | ![ball scoop](5%20-%20Front%20Plate%20Pack/Images/R1_with_ball_scoop.png) |

Packs that fit together: the pan head (front of the roof) and the camera mast (back of the roof) fit at the same time. Pack 3 works with any of the others. Packs 2 and 5 both replace the front bumper, so fit one at a time.

---

## How the add-ons mount

Nothing on the R1 needs drilling or reprinting.

- **Roof:** the honeycomb shell's hex holes take **M3 × 12 screws** from the top, with a **washer and nut under the roof**. Take the shell off to fit the nuts. The pan head and the camera mast mount this way. The add-on scripts check that the nuts stay clear of the Uno, the battery holder and the L298N.
- **Front:** the 2 bumper screws (**M3 × 10**, outer front holes at y = ±30 mm) hold the gripper or any front from pack 5 instead of the bumper. The line-sensor bracket can stay fitted.
- **Wheels:** the tank-track sprockets fit the TT motor shafts like the stock wheels, using the same wheel screws.

## Pins: what each add-on borrows

Every pin on the Uno is already in use, so each add-on takes over the pin of an optional extra. Set the pin in the sketch and that extra turns itself off; you don't need to change anything else.

| Add-on | Setting in `Robot1_BT_Car.ino` | Pin | What you lose |
|---|---|---|---|
| Pan head servo | `PAN_SERVO = 13;` | D13 | The status LED (the Uno's on-board "L" LED flickers dimly with the servo signal; that's normal) |
| Gripper claw servo | `CLAW_SERVO = A5;` | A5 | Tail lights |
| Gripper lift servo | `LIFT_SERVO = 4;` | D4 | Headlights |
| Bump bumper | `BUMP_PIN = 11;` | D11 | Nothing. The IR receiver keeps working: a press longer than 12 ms (no remote sends that) counts as a bump |

All four can be on at the same time (the sketch is tested with all of them set: 11.1 KB flash, 502 B RAM). Leave a setting at `-1` when the add-on is not fitted.

**Servo signal:** the sketch drives the servos itself on Timer1, together with the IR decoder (the Servo library would clash with it). No library to install.

## Power for servos

- **1 servo (pan head):** take + and − from the L298N **5V** terminal (the 5V-EN jumper stays on).
- **2 servos (gripper):** a servo that grips something hard can draw 0.6 A, more than the L298N's 5 V regulator gives. Use a small **5 V buck converter** (mini-360, LM2596 module, or similar, set to 5.0–5.5 V) fed from the battery after the roof switch. Connect its − to the Uno GND. Add a 470 µF capacitor across the servo supply if the Uno resets when the claw closes.

## Phone app and IR remote

The R1 app (v1.1, `PhoneApp/build_aia.py`) has an **ADD-ONS** section: CLAW open/close, ARM up/down, and ◀ LOOK / LOOK ▶ (the pan head looks while you hold the button). With the gripper fitted, the IR remote's **5** opens/closes the claw and **\*** raises/lowers the arm. Any Bluetooth terminal app works as well. Send these characters:

| Command | Action |
|---|---|
| `O` / `C` | Claw open / close |
| `E` / `e` | Arm up / down |
| `<` / `>` / `^` | Head looks left / right / ahead |

In **AUTO AVOID** mode the robot uses the pan head without being told: it stops, looks left, looks right, and turns to the side with more room. The bump bumper stops the robot in every mode (in AUTO AVOID it backs off and turns).

## Printing

Every pack prints on a 200 × 200 mm bed. Every STL is saved in the orientation it should print in, and each folder has a `BED_..._all_parts.stl` with everything laid out. Unless a pack's README says otherwise: **PLA, 0.2 mm layers, 3 walls, 20 % infill.** If your slicer flags an overhang, turn on supports *touching the bed only*.

## Rebuilding the files

Each pack has a Python script (needs `manifold3d` and `numpy`, like the R1 generator in `../CAD/`). Run it from the pack's folder:

```powershell
python pan_sonar_head.py
```

The script runs fit checks (every part in one piece, nothing collides with the robot, moving parts are clear across their full travel), then writes `STL/` and `Images/`. Shared code is in `addon_common.py`. Expect 2–5 minutes per pack, most of it rendering the pictures.

## Licence

© 2026 NAFSAN ROBOTICS. Same terms as the R1:

- **3D designs, pictures and guides** (`STL/`, `Images/`, the README files): [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Build them, change them and share them for non-commercial use, with credit to NAFSAN ROBOTICS. Selling printed parts or kits needs our permission.
- **Code** (the `.py` scripts): MIT.

See [LICENSE](../LICENSE) for the full text.
