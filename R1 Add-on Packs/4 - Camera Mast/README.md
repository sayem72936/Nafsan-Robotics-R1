# R1 Add-on 4 – Camera Mast

| | |
|---|---|
| ![R1 with the ESP32-CAM mast](Images/R1_with_camera_mast.png) | ![R1 with the phone holder](Images/R1_with_phone_holder.png) |

A tilting mast on the back of the roof. Put an **ESP32-CAM** on it and watch live video in your phone's browser over Wi-Fi while you drive with the R1 app over Bluetooth. Or put a **phone** on it in landscape and drive it around on a video call. The mast fits together with the pan sonar head, which sits on the front of the roof.

## Parts

| Printed (`STL/`) | Qty | Notes |
|---|---|---|
| `mast_base.stl` | 1 | Back right of the roof, 3 screws; tilt hinge |
| `mast.stl` | 1 | 70 mm arm with a hinge at each end. Leave it out for a low camera, or for the phone holder |
| `esp32cam_cradle.stl` | 1 | Holds an ESP32-CAM (27 × 40.5 mm) |
| `phone_holder.stl` | 1 | Phone in landscape on a ledge, held by a rubber band (phones up to 12 mm thick, with case) |
| `BED_camera_mast_all_parts.stl` | – | All 4 parts on one bed |

| Hardware | Qty |
|---|---|
| M3 × 12 screws, washers, nuts (base to roof) | 3 each |
| M3 × 16 screws + nuts (hinges: 1 for camera on base, 2 with the mast) | 2 |
| ESP32-CAM (AI-Thinker) + ESP32-CAM-MB USB programmer board, *or* a phone | 1 |
| Small zip tie or rubber band | 1 |
| Female–female jumper wires, 20 cm (ESP32-CAM power) | 2 |

**Print:** PLA, 0.2 mm, 3 walls, 20 % infill. The mast prints on its edge; the other parts as saved. If your slicer flags an overhang, turn on supports *touching the bed only*.

## Assembly

1. **Base.** Take the shell off. Put the base on the back right corner of the roof (beside the power switch) and fit 3 × M3 × 12 from the top, with a washer and nut under the roof.
2. **Hinges.** Every hinge is a **tongue** between two **ears**. The base and the top of the mast have ears. The mast foot, the camera cradle and the phone holder have a tongue. So you can fit:
   - base → mast → camera (high view), or
   - base → camera (low view), or
   - base → phone holder.
   Push the tongue between the ears, put the M3 × 16 through and the nut into the hex pocket. Tighten until the joint holds its angle but you can still tilt it by hand. It tilts ±30°.
3. **ESP32-CAM.** Slide the board down into the cradle from the top, camera facing forward through the window. Put a zip tie or band round the notches on the back.
4. **Phone.** Stand the phone on the ledge, screen facing back (camera forward). Hook a rubber band over the 2 hooks at the top.

## Wiring (ESP32-CAM)

| From | To |
|---|---|
| ESP32-CAM **5V** | L298N **5V** terminal |
| ESP32-CAM **GND** | GND |

Run the 2 wires down through the wire hole in the base, then through the roof honeycomb. The ESP32-CAM doesn't connect to the Uno, so it uses no pins.

## Camera code

Use the **CameraWebServer** example that comes with the ESP32 board package:

1. In the Arduino IDE, install **esp32 by Espressif Systems** (Boards Manager).
2. Open **File → Examples → ESP32 → Camera → CameraWebServer**.
3. In `CameraWebServer.ino`, select `CAMERA_MODEL_AI_THINKER` and put in your Wi-Fi name and password.
4. Put the ESP32-CAM on the ESP32-CAM-MB programmer, choose the board **AI Thinker ESP32-CAM**, and upload.
5. Open the Serial Monitor (115200 baud): it prints an address like `http://192.168.1.57`. Open that on your phone (same Wi-Fi) and press **Start Stream**.

Drive with the R1 app over Bluetooth and watch the video in the browser in split screen.

## Fit checks (`python camera_mast.py`)

- Every part prints as one piece
- The base is clear of the shell and the roof switch
- The roof nuts are clear of the Uno, battery holder and L298N
- The mast tilts −30° … +30° clear of the base and the shell
- The camera cradle tilts −30° … +30° on the mast; the phone holder tilts −30° … +30° on the base, clear of the base and the shell
