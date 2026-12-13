# R1 Add-on 3 – Tank Tracks

![R1 with tank tracks](Images/R1_with_tank_tracks.png)

Printed tracks instead of the 4 wheels. Every TT motor gets its own sprocket, so all 4 motors still drive. The links hinge on pins cut from **1.75 mm filament**, so the only other part you need is the spool you already have. Tracks grip on carpet, grass, gravel and small steps, and the robot spins on the spot like a tank.

No code changes and no rewiring: it drives exactly like the wheeled R1. Spins are slower on grippy floors, so turn the speed up if it hesitates.

![sprocket and link](Images/sprocket_and_link.png)

## Parts

| Printed (`STL/`) | Qty | Notes |
|---|---|---|
| `sprocket_print_x4.stl` | 4 | Fits the TT motor shaft like the stock wheel |
| `track_link_print_x70.stl` | 70 | 35 per side |
| `BED_sprockets_x4.stl` | – | The 4 sprockets on one bed |
| `BED_track_links_x35_print_twice.stl` | – | One side's 35 links on one bed; print it twice |

| Hardware | Qty |
|---|---|
| 1.75 mm PLA or PETG filament, for the pins (26 mm each) | about 2 m |
| The 4 wheel screws from the stock wheels (M2 × 10 reaches into the shaft best) | reuse |

**Print:** PLA or PETG, 0.2 mm, 3 walls. Links: 30 % infill. Sprockets: 25 % infill, outer face on the bed. Print a few links first and check the pin fit (below) before you print all 70.

## Pin fit

Each link has a single knuckle in the middle at one end, and two knuckles at the outer edges at the other end. The holes in the **outer** knuckles are tight on 1.75 mm filament, and the hole in the **centre** knuckle is free. So the pin is held by one link and the next link turns on it.

- **Too tight to push through:** run a 2 mm drill bit through the outer holes by hand.
- **The pin falls out:** flatten one end of the pin slightly with pliers, or touch it with a warm soldering iron, before you push it in.
- **Links feel stiff:** run a 2.5 mm drill through the centre knuckle.

## Assembly

1. **Pins.** Cut 70 pins, each 26 mm long (the width of a link), with side cutters. Cut at a slant so the tip pushes in easily.
2. **Track.** Line up two links so the centre knuckle of one sits between the outer knuckles of the next, all guide horns on the same side. Push a pin through. Repeat until you have 35 links in a loop, then join the two ends. Make the second track the same way.
3. **Sprockets.** Pull off the 4 wheels and keep their screws. Push a sprocket onto each motor shaft, flat side of the D-hole matching the shaft, and screw it in with the wheel screw.
4. **Loosen the motors.** Loosen the 2 screws of each front and rear motor a little; the motor holes in the chassis plate are slots.
5. **Fit the tracks.** Lay each track around its 2 sprockets, guide horns in the sprocket grooves. Slide the front and rear motors apart until the track is **snug** (the middle of the top run lifts about 5 mm when you pull it), then tighten the motor screws. Each motor moves out about 1 mm.

Back to wheels: loosen the motors, take the tracks off, slide the motors back and refit the wheels.

## Fit checks (`python tank_tracks.py`)

- One link prints as one piece (1.5 cm³); one sprocket as one piece (32 cm³)
- 35 links at 12 mm pitch round 14-tooth sprockets need 126 mm between the axles (the slots allow 118–130 mm)
- The sprockets and tracks clear the motors (slid out 1 mm), their screws, the chassis plate, the shell and the line sensors
- The teeth mesh with the links all the way round, without overlap
- On tracks the robot sits 1.9 mm higher; the line sensors are 5 mm above the floor, so line-follow still works
