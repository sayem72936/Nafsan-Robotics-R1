# NAFSAN ROBOTICS R1 – 3D-printed Bluetooth 4WD robot

![NAFSAN ROBOTICS R1](STL/preview_1_finished_robot.png)

A compact 4-wheel-drive robot with a friendly "face": the HC-SR04 ultrasonic sensor is its eyes, it has a grille mouth, headlights and tail lights, and you drive it from an Android phone over Bluetooth, or with a small IR remote.

| Folder | What's inside |
|---|---|
| `STL/` | **The final print files: 2 print beds (200 × 200 mm)**, already laid out and in print orientation, plus 3 preview pictures. Load and slice. |
| `CAD/robot1_generator.py` | The parametric source. Edit numbers and run it (then `bed_layouts.py`, `shell_v2.py` and `release.py`) to rebuild the print files. Working files go to `CAD/build/`. |
| `Arduino/Robot1_BT_Car/` | Arduino Uno sketch. It compiles cleanly: 11.0 KB flash, 501 B RAM, no extra libraries. |
| `PhoneApp/Robot1_Controller.aia` | Android controller app as an MIT App Inventor project. `build_aia.py` regenerates it. |
| `R1 Add-on Packs/` | **5 bolt-on upgrades**: pan sonar head, front gripper, tank tracks, camera mast, front plate pack (bump bumper, sumo wedge, ball scoop). See [its README](R1%20Add-on%20Packs/README.md). |
| `Images/` | Rendered previews, the 2D design sheet (`robot1_2D_design_sheet.png`) and the wiring diagram. |

**2D design sheet:** top, side, front and rear views drawn to scale with the main dimensions, plus an inside view (shell removed) and the underside. Every part is numbered and listed (`CAD/design_sheet.py` regenerates it).

![2D design sheet](Images/robot1_2D_design_sheet.png)

---

## 1. Parts list

| Qty | Part | Notes |
|---|---|---|
| 1 | Arduino Uno R3 | |
| 1 | Bluetooth module: **HC-05 / HC-06** (Android only) **or HM-10** (iPhone and Android) | On its 6-pin or 4-pin breakout board |
| 1 | L298N dual H-bridge module | Red board, 43 × 43 mm |
| 4 | TT gear motors (yellow, 3–6 V, double shaft) | |
| 4 | Wheels that came with the TT motors (65 mm, rubber tyres) | Nothing to print for the wheels |
| 1 | HC-SR04 ultrasonic sensor | These are the eyes |
| 1 | 2 × 18650 battery holder + 2 × 18650 cells | 7.4 V. A 6 × AA holder also works. |
| 1 | Mini rocker switch KCD1 (cut-out 19 × 13 mm) | Fits in the roof |
| 2 + 2 | 5 mm LEDs, white (head) and red (tail), plus 4 × 220 Ω | Optional |
| 1 | Passive buzzer | Optional (horn and beeps) |
| 3 | TCRT5000 IR line-sensor modules | Optional (line follow mode) |
| 1 | IR receiver module (KY-022 or a 3-pin VS1838B board) + 17-key IR remote | Optional (drive with a remote). The usual Arduino-kit remote with arrows, OK, 0–9, * and #. |
| 1 | 1 kΩ + 2 kΩ resistor | Voltage divider for HC-05 RX (**needed**) |
| 8 | M3 × 25 **pan-head** screws + M3 nuts | Motors: 2 per motor, nuts go in the bracket nut traps. Low heads so the wheels don't rub. |
| 12 | M3 × 10 screws | 4 for the shell (from under the plate into the shell posts) and 8 for the Uno and L298N (from the top, they cut their own thread in the plate; no nuts) |
| 2 + 3 | M3 × 10 + nuts, M3 × 12 + nuts | Bumper (2 × M3 × 10) and line-sensor bracket (3 × M3 × 12) |
| 2 | 16 mm velcro straps, about 20 cm each | Hold the battery holder under the plate |
| 1 | Zip tie | Holds the HC-05 in its pocket |
| — | Jumper wires (M-F / M-M), 2-core wire for motors | |

## 2. Printing

Print everything in **2 jobs**. Both files are in `STL/`, already laid out for a 200 × 200 mm bed (each layout fits inside 190 × 190 mm), with every part in its print orientation:

| File | What's on the bed | Layout size | Settings | Supports |
|---|---|---|---|---|
| `NAFSAN_R1_BED_1_plate_spacers_bracket.stl` | Chassis plate + 8 board spacers + line-sensor bracket | 175 × 136 × 40 mm | PLA, 0.2 mm, 3 walls, 25 % infill | none |
| `NAFSAN_R1_BED_2_shell_v2_bumper.stl` | Honeycomb body shell (roof-down) + front bumper | 177 × 127 × 52 mm | PLA, 0.2 mm, 3 walls, 15 % infill | none (all overhangs ≤ 45°, every bridge under 5 mm) |

| Finished robot | Bed 1 | Bed 2 |
|---|---|---|
| ![finished robot](STL/preview_1_finished_robot.png) | ![bed 1](STL/preview_2_BED_1_plate_spacers_bracket.png) | ![bed 2](STL/preview_3_BED_2_shell_v2_bumper.png) |

- Orange looks great for the shell, dark grey for the plate and bumper.
- Not using line-follow mode? In the slicer, split BED 1 into parts ("Split to objects" in Orca or Creality Print) and delete the bracket.
- The spacers get the same 25 % infill as the plate. That's fine for them. For 100 % infill, set a per-object override in the slicer.
- The plate prints upside down, so the roof of the HC-05 pocket is a flat 16 mm bridge. PLA bridges that fine; no supports needed.
- The robot uses the **wheels that came with your TT motors**, so there are no wheels to print.

### Studs that fit LEGO® bricks: 2 × 4 on top, 2 × 4 underneath

- **On top: 8 studs** (2 × 4), standard 4.8 mm studs on the standard 8 mm brick grid, in the roof, at the back next to the power switch. The body shell prints roof-down, so the studs stand in a pocket 1.8 mm deep with their tops level with the roof: the roof still prints flat, without supports. Push a 2 × 4 LEGO® brick or plate into the pocket, then build as big as you like on top of it.
- **Underneath: 8 sockets** (2 × 4), under the chassis plate, behind the battery (the NAFSAN ROBOTICS R1 badge is now in front of the battery). They take the studs of a 2 × 4 brick or plate from below. (Studs pointing down can't print, because the floor lies on the print bed.)
- Eight points hold far better than two, so the mount carries bigger builds: a rider, a sensor holder, a flag, a cargo box, a trailer hitch or your own add-on.
- Too tight or too loose with your bricks? Change `STUD_D` (studs) or `SOCKET_D` (sockets) in `CAD/lego.py` and re-run the generator; the notes at the top of that file say which way to go. `check_fit.py` checks that both spots are flat and solid and that a 2 × 4 brick on them stays clear of everything that moves.

### Branding

The printed parts carry engraved **NAFSAN ROBOTICS R1** lettering. Nothing extra to do, it's in the STLs:

| Part | Text | Depth |
|---|---|---|
| Body shell, roof | NAFSAN / ROBOTICS / — R1 — (reads from behind the robot) | 0.8 mm |
| Front bumper, curved face | NAFSAN ROBOTICS | 0.6 mm |
| Chassis plate, underside behind the battery | NAFSAN / ROBOTICS R1 | 0.6 mm |
| Line-sensor bracket, back face | NAFSAN R1 | 0.6 mm |
| Board spacers (all 8), around the side | NAFSAN | 0.4 mm |

- The shell prints roof-down, so the roof lettering is on the first layer. Level the bed well and don't over-squish the first layer, or the thin gaps close up. Turn on elephant-foot compensation if your slicer has it.
- The spacer lettering is tiny (2.6 mm tall). It prints, but it's only just readable with a 0.4 mm nozzle; the spacers are hidden under the boards anyway.
- To make the letters stand out, rub white acrylic paint or a paint marker into them and wipe the surface clean straight away (the pictures show them painted).
- The text comes from `BRAND_TOP`, `BRAND_SUB` and `MODEL` at the top of `CAD/robot1_generator.py`. It uses the Windows fonts Arial Bold and Arial Black. If they're missing, the roof gets the old block "R1" instead.

## 3. Before printing: check your measurements

### Measurements in the generator

The design uses typical TT-motor and board dimensions. Measure yours with calipers and, if needed, change the numbers at the top of `CAD/robot1_generator.py`, then run it again.

| Parameter | Default | What it is |
|---|---|---|
| `MOTOR_THICK` | 18.8 | Motor body thickness, measured along the shaft |
| `MOTOR_HEIGHT` | 22.5 | Motor body height |
| `MOTOR_HOLE_DX` | 20.0 | Shaft centre to the two through-holes. The bracket slots allow ±3 mm. |
| `MOTOR_HOLE_DZ` | 8.75 | Half the spacing of the two holes (17.5 / 2) |
| `SHAFT_D`, `SHAFT_FLAT` | 5.45 / 3.75 | D-shaft fit in the wheel. Make them 0.1 smaller for a tighter press-fit. |
| `L298_HOLE` | 37.0 | L298N mounting-hole spacing |
| `EYE_DY` | 13.0 | Half the spacing of the HC-SR04 transducers |

To regenerate: `pip install manifold3d numpy` and then `python robot1_generator.py`.

## 4. Assembly

### Which part goes where

| Part | Where it goes | Fixed with |
|---|---|---|
| Chassis plate (printed) | The base. The 4 motor brackets hang underneath. | — |
| 4 × TT motor | Under the plate, one in each bracket. Shaft outward, gearbox end at the front or back, motor can towards the middle. | 2 × M3 × 25 pan-head + 2 nuts each |
| 2 × 18650 holder | Under the middle of the plate, between the motors, cells facing down | 2 velcro straps through the 4 slots |
| 8 spacers (printed) | On top of the plate, under the Uno and L298N holes | The board screws |
| Arduino Uno | Top of the plate, at the rear. USB and power jack face the two rear notches in the shell. | 4 × M3 × 10 from the top |
| L298N | Top of the plate, at the front. Heatsink at the front, motor terminals to the sides. | 4 × M3 × 10 from the top |
| HC-05 / HC-06 | The shallow pocket between the two boards | 1 zip tie through the 2 small slots |
| Front bumper (printed) | Under the front edge of the plate | 2 × M3 × 10 + nuts, outer front holes |
| Line-sensor bracket (printed, optional) | Under the front of the plate, behind the bumper | 3 × M3 × 12 + nuts, middle front holes |
| 3 × TCRT5000 (optional) | Face-down under the bracket's shelf | 1 small screw each in the slots |
| Body shell (printed) | Over everything, same outline as the plate | 4 × M3 × 10 from under the plate into its 4 posts |
| HC-SR04 | Just behind the shell's front wall. The transducers are the eyes. | Pushed in from inside; 4 stop pads and 2 snap hooks hold it |
| Rocker switch, 4 LEDs | Roof hole, headlight holes (white), tail-light holes (red) | Snap-in; a drop of glue for the LEDs |
| 4 × stock wheel | On the motor shafts | The small screw that came with each wheel |

**Tools:** small Phillips and Allen (2.5 mm) screwdrivers, pliers or a 5.5 mm nut driver, soldering iron, side cutters.

**Before you start:** solder 2 wires (red and black, about 15 cm) to each motor's terminals. Check your motor and board measurements first (section 3).

![Which part goes where](Images/guide/guide_00_parts_map.png)

### Step 1: Motors

![Step 1: motors](Images/guide/guide_01_motors.png)

1. Turn the plate upside down, so the 4 brackets point up.
2. Push an M3 nut into each of the 8 hex nut traps, on the inside face of the brackets (the side facing the middle of the robot). A nut that's tight can be pressed in with the flat of a screwdriver or a dab of heat from the soldering iron.
3. Lay each motor between the plate and its bracket: the **shaft points outward**, the **gearbox end towards the front or back** of the robot, and the **motor can towards the middle**. The top face of the motor rests on the plate.
4. Push 2 × M3 × 25 pan-head screws from the outside through the motor's holes and the bracket slot into the nuts. The slots let you slide the motor 3 mm forward or back so all 4 wheels line up. Tighten until the motor can't move.
5. Push the motor wires up through the oval hole on that side.

### Step 2: Battery holder

![Step 2: battery](Images/guide/guide_02_battery.png)

1. With the plate still upside down, put the 2 × 18650 holder in the middle, between the motors, with the open side (cells) facing **down** so you can change the cells later.
2. Thread one velcro strap through each pair of slots (front pair and rear pair) and close it around the holder. Pull it tight.
3. Route the battery leads up through an oval hole too.

### Step 3: Arduino Uno and L298N

![Step 3: boards](Images/guide/guide_03_boards.png)

1. Turn the plate right way up.
2. Put a printed spacer on each of the 8 board holes: 4 for the Uno (rear) and 4 for the L298N (front).
3. Put the **Uno** on its 4 spacers with the **USB and power jack facing the rear** edge.
4. Put the **L298N** on its 4 spacers with the **heatsink at the front** and the blue motor terminals facing left and right.
5. Screw each board down with 4 × M3 × 10 from the top. The screws cut their own thread in the plate's 2.9 mm holes, so no nuts are needed underneath and the battery holder sits flat. Turn them gently until the board is held; overtightening strips the PLA.

### Step 4: HC-05 and motor wires

![Step 4: HC-05 and wires](Images/guide/guide_04_hc05_wires.png)

1. Lay the HC-05 (or HC-06) in the shallow pocket between the two boards, with its pins pointing to the **right** side of the robot.
2. Loop a zip tie down through one small slot, under the plate and up through the other, then over the module. Pull it snug and cut the tail.
3. Connect the motor wires: both **left** motors to **OUT1 / OUT2**, both **right** motors to **OUT3 / OUT4** (front and rear motor in parallel on each side). If a side turns the wrong way later, swap its two wires.

### Step 5: Bumper and line sensors

![Step 5: bumper and line sensors](Images/guide/guide_05_bumper_line_sensors.png)

1. Turn the plate upside down again.
2. **Bumper:** put it under the front edge, with its two tabs on the two **outer** front holes. Push 2 × M3 × 10 up through the tabs (the heads sit in the round recesses) and put a nut on each on top of the plate.
3. **Line-sensor bracket (optional):** put its top flange on the 3 **middle** front holes, with the shelf pointing forward. Fix it with 3 × M3 × 12 from below and nuts on top.
4. Screw the 3 TCRT5000 modules face-down under the shelf, one in each slot, with the sensor at the front end. Slide them so the sensors are about 3 mm above the floor. Their wires go up through the window in the bracket's wall.

### Step 6: Prepare the shell

![Step 6: shell](Images/guide/guide_06_shell_prep.png)

1. Turn the shell upside down.
2. Fit the HC-SR04 **from inside**, transducers facing the front and the pins at the bottom edge (towards the open bottom):
   - Lower it in behind the 2 short front screw posts, until its top edge is level with the roof.
   - Push it straight forward. The 2 transducers go through the eye holes, and the board's ends slide between the 2 hook fingers.
   - Press until it **clicks** behind both hooks. The board then rests on 4 small pads 5 mm behind the front wall, with the eyes poking out of the holes.
   - **To take it out** (to swap the sensor, or reach the wires): unplug its 4 wires, then press both eyes from the front of the shell with your thumbs. The board pops out backwards past the hooks. It goes back in the same way, as often as you like.
3. Press the rocker switch into the roof hole from outside until it clicks.
4. Push the white LEDs into the 2 headlight holes and the red LEDs into the 2 tail-light holes, from inside. A drop of glue holds them. Solder a 220 Ω resistor to one leg of each LED pair.

### Step 7: Wiring, then fit the shell

![Step 7: fit the shell](Images/guide/guide_07_shell_fix.png)

1. Do all the wiring in section 5 now. Wire the switch, LEDs and HC-SR04 with long enough leads (about 20 cm) that the shell can sit beside the chassis while you work.
2. Check that no wire is pinched, then lower the shell onto the plate. It has the same outline as the plate and sits flat on top, with no lip or clips.
3. Inside, the shell has **4 screw posts** (7 mm across, each with a 2.9 mm pilot hole): 2 short ones near the front, just inside the front motors (held by a rib from the front wall), and 2 at the rear corners, where they merge into the sloped rear wall. Line them up with the 4 matching 3.4 mm holes in the plate.
4. From under the plate, screw an M3 × 10 into each post. The first time, the screws cut their own thread in the PLA. Stop as soon as it's snug. You can take the shell off and refit it many times.

### Step 8: Wheels

![Step 8: wheels](Images/guide/guide_08_wheels.png)

1. Push each stock wheel onto its motor shaft. The flats on the shaft line up with the hole.
2. Leave a 2–3 mm gap between the wheel and the motor, so the wheel doesn't rub the motor screw heads. Spin each wheel by hand to check.
3. Fix each wheel with the small screw that came with it.

![Finished robot](Images/guide/guide_09_finished.png)

## 5. Wiring

![Wiring diagram](Images/robot1_wiring_diagram.png)

For a sharp version that you can zoom or print, open `Images/robot1_wiring_diagram.svg` (it's regenerated by `CAD/wiring_diagram.py`).

```
 BATTERY 7.4V (+) ──► roof SWITCH ──► L298N "12V"  ──► also Uno VIN
 BATTERY (–) ─────────────────────► L298N "GND"  ──► also Uno GND   (common ground!)
 L298N 5V-EN jumper: leave ON
```

| From | To | Note |
|---|---|---|
| L298N **OUT1 / OUT2** | **Left** front + left rear motors (in parallel) | |
| L298N **OUT3 / OUT4** | **Right** front + right rear motors (in parallel) | |
| L298N **ENA** | Uno **D5** | Remove the ENA jumper |
| L298N **IN1 / IN2** | Uno **D7 / D8** | |
| L298N **IN3 / IN4** | Uno **D9 / D10** | |
| L298N **ENB** | Uno **D6** | Remove the ENB jumper |
| HC-05 **VCC / GND** | Uno **5V / GND** | |
| HC-05 **TXD** | Uno **D2** | |
| HC-05 **RXD** | Uno **D3 through a divider** | D3 → 1 kΩ → RXD → 2 kΩ → GND (5 V → 3.3 V) |
| HC-SR04 **VCC / GND** | Uno **5V / GND** | |
| HC-SR04 **TRIG / ECHO** | Uno **A0 / A1** | |
| Headlights (2 white LEDs + 220 Ω) | Uno **D4** | Optional |
| Tail lights (2 red LEDs + 220 Ω) | Uno **A5** | Optional |
| Buzzer (+) | Uno **D12** | Optional |
| Line sensors **OUT** (left / centre / right) | Uno **A2 / A3 / A4** | Optional. VCC to 5V, GND to GND. |
| IR receiver **OUT** (S) | Uno **D11** | Optional. VCC (+) to the L298N **5V** terminal, GND (−) to GND. The pin order differs between boards, so go by the labels on yours. |

**HM-10 instead of the HC-05 (for iPhones):** connect it exactly the same way: the same four wires on the same pins, with the same divider on RXD, at the same 9600 baud. The Arduino code doesn't change. Choose an HM-10 (or a BT05 / JDY-08 clone) on a breakout board marked VCC 3.6–6 V, so it can run from 5 V.


**Where the IR receiver goes:** it needs to see the remote. Hot-glue it under one of the honeycomb holes in the roof, dome facing up through the hole. Indoors the signal bounces off walls and the ceiling, so it works from almost any direction. Use jumper wires long enough to lift the shell off.

Wire both motors on one side the same way round. If a side drives backwards, swap its two wires at the L298N, or set `INVERT_LEFT` / `INVERT_RIGHT` to `true` in the sketch.

## 6. Arduino code

1. Open `Arduino/Robot1_BT_Car/Robot1_BT_Car.ino` in the Arduino IDE.
2. Select board **Arduino Uno** and the right COM port, then click **Upload**. The HC-05 uses pins 2 and 3, so you don't need to unplug it to upload.
3. At power-on the robot chirps twice and blinks its lights.

You can also test from the Arduino IDE's **Serial Monitor** at 9600 baud by typing `F`, `B`, `L`, `R` and `S`.

**Behaviour**

- **Manual:** drive with the D-pad. The robot refuses to drive forward into anything closer than 15 cm and beeps.
- **Auto Avoid:** it drives on its own. When something is closer than 25 cm it backs up, turns a random way and carries on.
- **Line Follow:** it follows a black line (about 15–25 mm wide tape) using the 3 IR sensors.
- **Failsafe:** the Robot 1 app repeats the held button every 200 ms. If the phone disconnects, the robot stops within 0.7 s.
- **Telemetry:** the robot sends the distance it measures back to the app, where it shows live.
- **IR remote:** works alongside the app. Hold an arrow to drive and let go to stop; the obstacle stop works the same as with the app.

**Command set.** Each command is one character. The set matches the common "Bluetooth RC car" apps, so those apps work too.

| Key | Action | Key | Action |
|---|---|---|---|
| F B L R S | forward, back, spin left, spin right, stop | G I H J | curves: fwd-left, fwd-right, back-left, back-right |
| 0 – 9, q | speed 10 % … 100 % | W/w, U/u | headlights, tail lights on/off |
| V/v | horn on/off | X/x | auto mode on/off |
| M, A, N | manual, avoid, line-follow mode | D | stop everything |

**IR remote keys** (the common 17-key remote):

| Key | Action | Key | Action |
|---|---|---|---|
| ▲ ▼ ◀ ▶ | drive while held | OK | stop |
| 1 3 7 9 | curves: fwd-left, fwd-right, back-left, back-right | 2 / 8 | faster / slower |
| 4 / 6 / 0 | avoid / line-follow / manual mode | 5 | horn while held |
| * | lights on/off | # | stop everything |

**A different remote?** Open the Serial Monitor at 9600 baud. Every key press prints its code, for example `IR address 0x0  code 0x46`. Put your remote's codes in the `IR_KEYS` table near the top of the sketch. If its address isn't 0, set `IR_ADDRESS` to it, or to `-1` to accept any remote. The robot understands NEC remotes, which most cheap remotes are.

## 7. Phone app (Android, or iPhone with an HM-10)

1. Go to **https://ai2.appinventor.mit.edu** (free, sign in with a Google account).
2. Choose **Projects → Import project (.aia) from my computer** and pick `PhoneApp/Robot1_Controller.aia`.
3. Choose **Build → Android App (.apk)**, then scan the QR code with your phone to install it.
   Or install the **MIT AI2 Companion** app to test it live without building.
4. Pair the HC-05 first in the phone's **Settings → Bluetooth**. The PIN is **1234** (or 0000).
5. Open **Robot 1 Controller**, tap **CONNECT** and pick your HC-05. The status turns green.
   On Android 12 or newer, allow the "Nearby devices" permission when the phone asks. If the device list is empty, open App info → Permissions and allow it there.

The app layout:

- A big D-pad with 8 directions and a red STOP. Holding a button drives; releasing it stops.
- A speed slider (1–10).
- **MANUAL**, **AUTO AVOID** and **LINE FOLLOW** buttons.
- **LIGHTS** toggle and a **HORN** button you hold.
- Live distance from the robot's ultrasonic eyes.
- **ADD-ONS**: CLAW and ARM for the front gripper, ◀ LOOK / LOOK ▶ for the pan sonar head (they do nothing when the add-on isn't fitted).

**No App Inventor?** The robot also works with free Play-Store apps such as **"Arduino Bluetooth RC Car"** or **"Serial Bluetooth Terminal"**, because they send the same characters. With those apps the 0.7 s failsafe is off.

### iPhone, or Android with an HM-10: the NAFSAN Robots app

iPhones can't talk to an HC-05 / HC-06; Apple only lets apps use Bluetooth LE. Fit an **HM-10** module instead
(see Wiring) and use the free **NAFSAN Robots** app (coming to the App Store and Google Play). It also works on
Android.

1. Switch the robot on. **Don't** pair the HM-10 in the phone's Bluetooth settings, because the app connects to
   it directly.
2. Open **NAFSAN Robots**. Pick **Robot 1** as the robot and **Arduino** as the brain, then pick
   **HM-10** as the Bluetooth module.
3. Tap **CONNECT**, wait a few seconds and tap **HMSoft** (or **BT05**) in the list. The status turns green,
   and the HM-10's LED stops blinking.

The robot's controls are the same as in the Android app above.

## Add-on packs

The `R1 Add-on Packs/` folder has 5 upgrades that bolt on through the roof honeycomb, the bumper screws or the wheel shafts. Nothing on the R1 needs reprinting.

| | | | | |
|---|---|---|---|---|
| ![pan head](R1%20Add-on%20Packs/1%20-%20Pan%20Sonar%20Head/Images/R1_with_pan_head.png) | ![gripper](R1%20Add-on%20Packs/2%20-%20Front%20Gripper/Images/R1_gripper_lifted.png) | ![tracks](R1%20Add-on%20Packs/3%20-%20Tank%20Tracks/Images/R1_with_tank_tracks.png) | ![camera mast](R1%20Add-on%20Packs/4%20-%20Camera%20Mast/Images/R1_with_camera_mast.png) | ![bump bumper](R1%20Add-on%20Packs/5%20-%20Front%20Plate%20Pack/Images/R1_with_bump_bumper.png) |
| Pan sonar head | Front gripper | Tank tracks | Camera mast | Front plate pack |

The sketch already supports them: set the add-on's pin under *add-on packs* at the top of `Robot1_BT_Car.ino` (each one is `-1`, off, until you do).

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| The robot doesn't respond | Check that HC-05 TXD goes to D2 and RXD goes to D3 through the divider. The HC-05 LED blinks fast while waiting and blinks twice every 2 s once connected. |
| The phone can't find the HC-05 | iPhones can't use it (Android only); use an HM-10 instead. On Android, also look under *Paired devices*, and turn on *Developer options → Show Bluetooth devices without names*. If a scanner app such as nRF Connect doesn't show it either, it's set to master mode: in AT mode, send `AT+ROLE=0`. |
| The IR remote does nothing | Open the Serial Monitor (9600). No `IR ...` line when you press a key: check OUT → D11 and the receiver's VCC/GND, and that the L298N 5V-EN jumper is on and the roof switch is on. Lines appear but say `(not used)`: put those codes in `IR_KEYS`. |
| The robot spins instead of going forward | One side is reversed. Swap that side's wires or set `INVERT_LEFT` / `INVERT_RIGHT`. |
| The motors hum but don't turn | The speed is too low or the battery is flat. Use the slider at 5 or more, or charge the 18650s. |
| The Uno resets when the motors start | The battery is weak. Make sure grounds are common, and add a 470 µF capacitor across L298N 12V/GND. |
| The robot stops in front of nothing | The ultrasonic sensor is seeing the floor or a tilted wall. Make sure the sensor has clicked in behind both hooks, with both eyes fully in their holes. |
| A wheel is loose on the shaft | Fit the small screw that came with the wheels through the hub into the shaft. |
| The app can't find the HM-10 | Turn Bluetooth on, and on Android also allow "Nearby devices" (on older phones, Location). The module shows as **HMSoft**, **BT05** or **JDY-08**; don't pair it in Settings. Its LED blinks while waiting and stays on once connected. |

![underside](Images/robot1_underside.png)

## Licence

© 2026 NAFSAN ROBOTICS.

- **3D designs, pictures and this guide** (`STL/`, `Images/`, the PDF, this README): [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Build it, change it and share it for non-commercial use, with credit to NAFSAN ROBOTICS R1. Selling printed parts or kits needs our permission.
- **Code** (`CAD/`, `Arduino/`, `PhoneApp/`): MIT.

See [LICENSE](LICENSE) for the full text.

Arduino is a trademark of Arduino SA. NAFSAN ROBOTICS is not connected with or endorsed by Arduino. LEGO® is a trademark of the LEGO Group, which does not sponsor or endorse this project.
