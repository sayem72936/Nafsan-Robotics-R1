# NAFSAN ROBOTICS R1 – 3D-printed Bluetooth 4WD robot

![Robot 1](Images/robot1_front_view.png)

A compact 4-wheel-drive robot with a friendly "face": the HC-SR04 ultrasonic sensor is its eyes, it has a grille mouth, headlights and tail lights, and you drive it from an Android phone over Bluetooth.

| Folder | What's inside |
|---|---|
| `STL/` | Printable parts. They're already in print orientation, so load and slice. |
| `CAD/robot1_generator.py` | The parametric source. Edit numbers and run `python robot1_generator.py` to rebuild every STL. |
| `Arduino/Robot1_BT_Car/` | Arduino Uno sketch. It compiles cleanly: 8.4 KB flash, 363 B RAM. |
| `PhoneApp/Robot1_Controller.aia` | Android controller app as an MIT App Inventor project. `build_aia.py` regenerates it. |
| `Images/` | Rendered previews, the 2D design sheet (`robot1_2D_design_sheet.png`) and the wiring diagram. |

**2D design sheet:** top, side, front and rear views drawn to scale with the main dimensions, plus an inside view (shell removed) and the underside. Every part is numbered and listed (`CAD/design_sheet.py` regenerates it).

![2D design sheet](Images/robot1_2D_design_sheet.png)

---

## 1. Parts list

| Qty | Part | Notes |
|---|---|---|
| 1 | Arduino Uno R3 | |
| 1 | HC-05 or HC-06 Bluetooth module | On its 6-pin or 4-pin breakout board |
| 1 | L298N dual H-bridge module | Red board, 43 × 43 mm |
| 4 | TT gear motors (yellow, 3–6 V, double shaft) | |
| 4 | Wheels that came with the TT motors (65 mm, rubber tyres) | Nothing to print for the wheels |
| 1 | HC-SR04 ultrasonic sensor | These are the eyes |
| 1 | 2 × 18650 battery holder + 2 × 18650 cells | 7.4 V. A 6 × AA holder also works. |
| 1 | Mini rocker switch KCD1 (cut-out 19 × 13 mm) | Fits in the roof |
| 2 + 2 | 5 mm LEDs, white (head) and red (tail), plus 4 × 220 Ω | Optional |
| 1 | Passive buzzer | Optional (horn and beeps) |
| 3 | TCRT5000 IR line-sensor modules | Optional (line follow mode) |
| 1 | 1 kΩ + 2 kΩ resistor | Voltage divider for HC-05 RX (**needed**) |
| 8 | M3 × 25 **pan-head** screws + M3 nuts | Motors: 2 per motor, nuts go in the bracket nut traps. Low heads so the wheels don't rub. |
| 12 | M3 × 10 screws | 4 for the shell (from under the plate into the shell posts) and 8 for the Uno and L298N (from the top, they cut their own thread in the plate; no nuts) |
| 2 + 3 | M3 × 10 + nuts, M3 × 12 + nuts | Bumper (2 × M3 × 10) and line-sensor bracket (3 × M3 × 12) |
| 2 | 16 mm velcro straps, about 20 cm each | Hold the battery holder under the plate |
| 1 | Zip tie | Holds the HC-05 in its pocket |
| — | Jumper wires (M-F / M-M), 2-core wire for motors | |

## 2. Printing

| File | Qty | Material | Settings | Supports |
|---|---|---|---|---|
| `08_FIT_TEST_print_first.stl` | 1 | PLA | 0.2 mm, 3 walls, 20 % infill, about 15–20 min. **Print this first.** | none |
| `08b_FIT_TEST_sensor_holder.stl` | 1 | PLA | 0.2 mm, 3 walls, about 30 min. Prints roof-down like the shell. **Print before the shell.** | none |
| `01_chassis_plate.stl` | 1 | PLA | 0.2 mm, 3 walls, 25 % infill | none |
| `02_body_shell.stl` | 1 | PLA (orange looks great) | 0.2 mm, 3 walls, 15 % infill. Prints roof-down. | none (all overhangs ≤ 45°, every bridge under 5 mm) |
| `05_front_bumper.stl` | 1 | PLA (dark grey looks good) | 0.2 mm, 3 walls | none |
| `06_line_sensor_bracket_optional.stl` | 1 | PLA | 0.2 mm, 3 walls | none |
| `07_board_spacers_x8.stl` | 1 | PLA | 0.2 mm, 100 % infill | none |

All parts fit a 220 × 220 mm bed. The largest is the plate at 175 × 95 mm.
Everything prints in **PLA**. The robot uses the **wheels that came with your TT motors**, so there are no wheels to print.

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

### Combined beds: print everything in 2 jobs

`STL/Combined_beds_200x200/` holds the same parts laid out together. Each layout fits inside 190 × 190 mm, the parts are at least 10 mm apart, and every part keeps its print orientation. The single-part files above are unchanged, so use whichever you prefer.

| File | What's on the bed | Layout size | Settings |
|---|---|---|---|
| `BED_1_chassis_spacers_linebracket.stl` | Chassis plate + 8 board spacers + line-sensor bracket | 175 × 136 × 40 mm | 0.2 mm, 3 walls, 25 % infill |
| `BED_2_body_shell_bumper.stl` | Body shell (roof-down) + front bumper | 177 × 128 × 52 mm | 0.2 mm, 3 walls, 15 % infill |

- Print the fit test (`08_FIT_TEST_print_first.stl`) on its own first.
- Not using line-follow mode? In the slicer, split BED 1 into parts ("Split to objects" in Orca or Creality Print) and delete the bracket.
- The spacers get the same 25 % infill as the plate. That's fine for them. For 100 % infill, set a per-object override in the slicer.
- `CAD/bed_layouts.py` rebuilds both beds.

![Bed 1: chassis plate, spacers and line-sensor bracket](Images/bed_1_layout.png)

![Bed 2: body shell and front bumper](Images/bed_2_layout.png)

No stock wheels? Print `optional_wheel_PLA_x4_if_no_stock_wheels.stl` 4 times (PLA, 4 walls, 20 % infill, face-down). PLA alone is slippery, so stretch 2 rubber O-rings (60 mm inside diameter, 3 mm thick) or 2 wide rubber bands into the grooves of each wheel. Then set `WHEEL_STYLE = "pla"` in the generator and run it again; the robot sits 3 mm higher on these wheels.

## 3. Check your parts before printing (takes 2 minutes)

### Fit test piece (print this first)

![Fit test piece](Images/part_fit_test.png)

`STL/08_FIT_TEST_print_first.stl` is a small plate with the critical fits from the real parts. Print it in PLA with your normal settings, then check each fit:

| Feature | How to check it | If it doesn't fit |
|---|---|---|
| **3 wheel hubs** (only matters if you print the optional PLA wheels; skip with stock wheels). The small bumps in front of each hub show which is which: 1 bump is tight (−0.1 mm), 2 bumps is the default, 3 bumps is loose (+0.1 mm). | Push a TT motor's shaft into each hub. Pick the one that goes on firmly by hand and doesn't wobble. | Change `SHAFT_D` and `SHAFT_FLAT` by the same amount: −0.1 for the 1-bump hub, +0.1 for the 3-bump hub. The 2-bump hub means no change. |
| **Motor bracket.** It's the same as on the chassis. | Lay a TT motor on the flat area behind the bracket, with its top face down and its holes facing the bracket. Push an M3 screw through the motor and the slot, and an M3 nut into the hex trap. | Screw misses the slot up or down: measure your motor and set `MOTOR_HOLE_DZ` / `MOTOR_HEIGHT`. Screw misses sideways by more than 3 mm: set `MOTOR_HOLE_DX`. Nut won't go in: the 5.7 mm hex is tight on your printer. |
| **2 big holes.** These are the HC-SR04 eyes. | Push the ultrasonic sensor's two transducers through both holes. | Set `EYE_DY` (half the centre-to-centre spacing) or `EYE_HOLE_R`. |
| **M3 hole and column.** | An M3 screw should pass freely through the hole and self-tap firmly into the column. | Change `M3` or `M3_TAP` in steps of 0.1. |

### Sensor-holder test piece (print before the shell)

![Sensor-holder test piece](Images/part_fit_test_sensor_holder.png)

`STL/08b_FIT_TEST_sensor_holder.stl` is just the front of the body shell: the eye holes, the stop pads and the 2 hook fingers, on a strip of roof. It's the same in v1 and v2. Hold it roof-down, like the shell on your bench:

| Check | What should happen | If it doesn't |
|---|---|---|
| **Fit.** Put the HC-SR04 in behind the fingers, transducers facing the holes, and push it forward. | It clicks in behind both hooks. Both eyes stick out of the holes by about 2.5 mm, and the board doesn't rattle. | Eyes don't line up: set `EYE_DY`. Eyes stick out too little or too much: set `SR04_CAN` (the length of your transducers). Board front hits the wall: increase `SR04_GAP`. |
| **Hold.** Shake it gently, board side down. | The sensor stays in. | The hooks are too weak for your printer: print with 4 walls. |
| **Remove.** Press both eyes from the front with your thumbs. | The board pops out backwards; nothing breaks. | Too tight: bend the fingers outwards a little while you press. |

If everything fits, print the real parts. If you changed a value, run `python CAD/robot1_generator.py` to rebuild all STLs.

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

**Before you start:** solder 2 wires (red and black, about 15 cm) to each motor's terminals. Print and check the fit test first (section 3).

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
5. Screw each board down with 4 × M3 × 10 from the top. The screws cut their own thread in the plate's 2.6 mm holes, so no nuts are needed underneath and the battery holder sits flat. Turn them gently until the board is held; overtightening strips the PLA.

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
3. Inside, the shell has **4 screw posts** (7 mm across, each with a 2.6 mm pilot hole): 2 short ones near the front, just inside the front motors (held by a rib from the front wall), and 2 at the rear corners, where they merge into the sloped rear wall. Line them up with the 4 matching 3.4 mm holes in the plate.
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

**Command set.** Each command is one character. The set matches the common "Bluetooth RC car" apps, so those apps work too.

| Key | Action | Key | Action |
|---|---|---|---|
| F B L R S | forward, back, spin left, spin right, stop | G I H J | curves: fwd-left, fwd-right, back-left, back-right |
| 0 – 9, q | speed 10 % … 100 % | W/w, U/u | headlights, tail lights on/off |
| V/v | horn on/off | X/x | auto mode on/off |
| M, A, N | manual, avoid, line-follow mode | D | stop everything |

## 7. Phone app (Android)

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

**No App Inventor?** The robot also works with free Play-Store apps such as **"Arduino Bluetooth RC Car"** or **"Serial Bluetooth Terminal"**, because they send the same characters. With those apps the 0.7 s failsafe is off.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| The robot doesn't respond | Check that HC-05 TXD goes to D2 and RXD goes to D3 through the divider. The HC-05 LED should blink slowly once connected. |
| The robot spins instead of going forward | One side is reversed. Swap that side's wires or set `INVERT_LEFT` / `INVERT_RIGHT`. |
| The motors hum but don't turn | The speed is too low or the battery is flat. Use the slider at 5 or more, or charge the 18650s. |
| The Uno resets when the motors start | The battery is weak. Make sure grounds are common, and add a 470 µF capacitor across L298N 12V/GND. |
| The robot stops in front of nothing | The ultrasonic sensor is seeing the floor or a tilted wall. Make sure the sensor has clicked in behind both hooks, with both eyes fully in their holes. |
| A wheel is loose on the shaft | Fit the small screw that came with the wheels through the hub into the shaft. For the optional PLA wheels, reduce `SHAFT_D` / `SHAFT_FLAT` by 0.1 and reprint. |

![underside](Images/robot1_underside.png)

## Licence

© 2026 NAFSAN ROBOTICS.

- **3D designs, pictures and this guide** (`STL/`, `Images/`, the PDF, this README): [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Build it, change it and share it for non-commercial use, with credit to NAFSAN ROBOTICS R1. Selling printed parts or kits needs our permission.
- **Code** (`CAD/`, `Arduino/`, `PhoneApp/`): MIT.

See [LICENSE](LICENSE) for the full text.
