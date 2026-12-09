# Talking points: progress update (2026-12)

The same bullets are in the speaker notes of `progress.pptx`. Facts: snapshot of 2026-12-08.

## 1. Title
- Who we are; the project in one line: a 1:10 RC car that we turn into an autonomous robot.
- The picture is our own CAD: printed frame (orange/blue) on a Tamiya TT-02 chassis, power board, Pi 5, LiDAR.
- Today: the parts, the circuit board, the frame, and the software (ROS 2).

## 2. Hardware at a Glance
- Base: Tamiya TT-02 1:10 touring chassis with its brushed motor; we add a THW-1060 ESC and a DS3225MG steering servo.
- Two computers: Raspberry Pi 5 (high level) and ESP32-S3 (real time). Next slide explains why two.
- Sensors: Slamtec Mapper (360° LiDAR), Garmin LIDAR-Lite v4 (one forward beam), Pi Camera Module 3 (planned).
- Pololu D36V50F5 5 V regulators feed the electronics from the 2S LiPo (7.4 V).

## 3. Two Computers
- Pi 5 = the 'brain': Linux, ROS 2 Jazzy in Docker; maps, plans, talks to the LiDAR over Wi-Fi.
- ESP32-S3 = the 'spinal cord': a microcontroller with a real-time OS; its control loop updates the PWM outputs 100 times per second.
- Failsafe lives on the ESP32: no command for 300 ms -> it disarms the motor, even if the Pi crashes.
- Industry does the same split: a computer for planning, microcontrollers (ECUs) for motors and safety.
- They talk over one USB cable (115200 baud) with micro-ROS, so the ESP32 looks like a normal ROS 2 node.

## 4. Sensors
- LiDAR (Slamtec Mapper): spins a laser, 360° ring of distances, 0.15 to 40 m, 10 scans/s; also builds a map.
- Rangefinder (Garmin LIDAR-Lite v4): one infrared beam straight ahead, 5 cm to 10 m, read by the ESP32 over I2C at 50 Hz.
- Camera (Pi Camera Module 3): planned, for object detection.
- Self-driving cars use the same three families (LiDAR, ranging, cameras) and fuse them.

## 5. PWM Signals
- How a microcontroller 'talks' to a servo or ESC: one wire, a pulse every 20 ms (50 Hz).
- Only the pulse WIDTH matters: 1.5 ms = center / stop. Wider or narrower = turn or drive.
- Our numbers (tuning.toml): steering 1.2 ms full left, 1.5 ms center, 1.8 ms full right; ESC 1.0 reverse, 1.5 stop, 2.0 forward.
- The ESP32 LEDC hardware makes the pulses with 14-bit resolution (about 1.2 µs steps), no CPU load.
- Prop: show the real servo and ESC here.

## 6. Power Architecture
- One 2S LiPo battery (6.0 to 8.4 V) feeds everything; a 15 A blade fuse (F1) protects the board.
- Regulators turn the battery voltage into steady 5 V: U1 only for the Pi 5 + ESP32, U2 for the sensors, U3 = 3.3 V for small sensors.
- Why separate rails: a sensor spike must not reset the computer. All rails share one ground.
- The motor current (up to 20 A) never goes through our board: the ESC has its own battery leads and a 6 V BEC for the servo.
- Rule: the ESP32 sends signals only; it powers nothing.

## 7. Schematic
- Drawn in KiCad, a free, open-source PCB tool; CERN engineers helped develop it, and many companies use it.
- A schematic is the circuit as symbols: here the battery input (A), ESC and servo signals (B), compute 5 V (C).
- Every wire has a net name (VBAT, +5V_CPU, I2C_SDA...). The board layout must match these nets: KiCad checks it (ERC/DRC).
- The ESP32 gets only signals through J5: throttle on GPIO5, steering on GPIO4, I2C on GPIO8/9.

## 8. Power Board
- 3D view from KiCad: the two green squares are the Pololu 5 V modules; blue cans = capacitors; green blocks = screw terminals.
- rev1 (small picture) used JST plug connectors; rev3 is changed for our lab mill: solder-wire pads and lab drill sizes.
- Right: the bottom copper. The mill cuts the outline of every trace out of a copper-clad plate.
- Wide traces carry battery current; thin ones are signals.

## 9. PCB Milling
- Instead of ordering the board, we mill it in the lab on a Makera Carvera desktop CNC.
- Steps: KiCad -> export copper outlines and drill file -> Fusion 360 CAM makes toolpaths -> the Carvera cuts.
- Subtractive manufacturing: a 0.2 mm engraving bit removes copper around each trace; then drills make the holes.
- Video: [describe what the clip shows].

## 10. Toolpaths
- These are the real toolpaths from the lab's Fusion 360 CAM file for our board, decoded and plotted by us.
- Blue lines = where the engraving bit cuts around traces (isolation). Red dots = drilled holes, orange = bored holes.
- The board is cut from both sides: the plate is flipped on two dowel pins, so the second side lines up.
- This CAM file is from a first run that failed (finding F-005 in our milling log); the log tracks the cause and the fixes.

## 11. Frame
- 3D-printed frame that holds the electronics on the TT-02: a deck (orange) on two anchors (blue).
- Designed as Python code (build123d), not by mouse: every size comes from a parameter file, and tests check fit and walls.
- Same idea as KiCad for the board: the design is text, so it is versioned in git and reviewed like code.
- Wing nuts: the frame comes off without tools, and the battery swap needs no screwdriver.

## 12. Frame Details
- Exploded view: deck, anchors, studs and wing nuts; the anchors bolt to the chassis posts.
- Rangefinder seat: the sensor slides into a pocket and a printed latch holds it (green).
- Top view: space for the Pi 5 (left), LiDAR (center) and power board (bottom).

## 13. Full System
- Everything together on a staged chassis: wheels, battery and motor are simple stand-in shapes.
- Dark box = LiDAR, light green = Pi 5 envelope, dark green = our power board (from the KiCad 3D export).
- The model checks clearances automatically, for example that the battery can lift out.

## 14. What Is ROS 2?
- ROS 2 = Robot Operating System: not an OS, but a framework that lets many small programs (nodes) work together.
- Nodes talk by publishing messages on named topics; any node can subscribe. Like a group chat per data type.
- Services = request and reply (for example 'arm the car'). Under the hood: DDS, an industrial messaging standard.
- Why it matters: you reuse drivers and tools instead of writing them; the same code runs on the car and in simulation.
- Used in industry and research: Nav2 (mobile robot navigation), MoveIt 2 (robot arms), Autoware (self-driving cars).

## 15. Software Stack
- Left: the Raspberry Pi 5. Everything runs in Docker containers, so the car and a laptop run the identical setup.
- Inside: ROS 2 Jazzy with our nodes: supervisor (safety gate), mcu_bridge (settings to the ESP32), mapper_driver (LiDAR), teleop (keyboard driving), robot_state_publisher (robot geometry).
- Right: the ESP32 runs FreeRTOS tasks: controlTask at 100 Hz (PWM + failsafe) and rangefinderTask (I2C).
- micro-ROS connects the two: a client on the ESP32, an agent container on the Pi, one USB serial link.
- The same ROS 2 nodes run unchanged in our simulator (racecar-sim).

## 16. ROS 2 Graph
- Ovals = nodes, boxes = topics. This is the graph running on the car today.
- teleop (keyboard) publishes commands; the supervisor is the ONLY node allowed to publish /rccar/mcu/drive.
- The supervisor latches a stop on brake, disarm or an ESP32 failsafe; arming needs a neutral stick first.
- The ESP32 is a node too (through micro-ROS): it subscribes to drive commands, publishes telemetry and the rangefinder.
- mapper_driver turns the Slamtec LiDAR into standard ROS messages, so any ROS 2 tool can use them.

## 17. Next: Simulation and Goals
- Next step: train and test in simulation first (racecar-sim). It replaces the ESP32 and the LiDAR with virtual devices; our ROS 2 nodes run unchanged.
- Same practice as the self-driving industry: most miles are driven in simulation before the real car.
- Goals: trajectory optimization (the fastest racing line), semantic SLAM (a map that knows what things are), obstacle avoidance.
- Also: sensor fusion (combine LiDAR, wheel speed and IMU) and object detection with the camera.

## 18. Questions?
- Leave this slide up during Q&A. The chips are topics we skipped; invite the audience to pick one.
- Safety supervisor: latch on brake/disarm/failsafe; ESP32 disarms after 300 ms without commands; the ESC switch is the hardware stop.
- Agent harness: we develop with AI coding agents under project rules, tests and review agents.

## 19. Bench Test
- Backup slide: show only if time allows.
- Video: [describe the bench test: teleop through the supervisor, steering sweep, failsafe check with the wheels off the ground].
