# ECE 4760 Lab 3 Report: 1D Helicopter (PID Control)

*Blue highlight = text already in the earlier draft; plain black = new or rewritten. Delete this line before submitting.*

By Ashee B Bansaal, Xinrong Zhu and Nina Drummond

## Introduction

The objective of this lab was to build and control a one-degree-of-freedom helicopter: a ducted fan at the end of a hinged arm, whose angle is set by changing the fan's thrust [1]. Open-loop motor control applies a fixed command without looking at the arm. Our system instead measures the arm's motion with an MPU6050 inertial measurement unit (IMU), estimates its angle with a complementary filter, and adjusts the motor's pulse-width modulation (PWM) with a proportional–integral–derivative (PID) feedback controller. A Raspberry Pi Pico 2 (RP2350) handles sensing, control, input and display. An external motor-driver board powers the fan, a serial interface accepts new targets and gains, and a VGA monitor plots the measured angle, the target and the motor command.

A 1 kHz PWM-wrap interrupt samples the IMU and updates the controller, while protothreads handle serial commands, a debounced demonstration button and VGA drawing. Beyond plain PID, the code adds accelerometer calibration and smoothing, the IMU's built-in low-pass filter, derivative feedback from the measured gyro rate, a gravity-dependent feedforward term, integral anti-windup, output saturation and a startup ramp. Releasing the button runs the required sequence of targets (0°, +30°, −30° and 0° at 0, 5, 10 and 15 s) without resetting the microcontroller. With one set of gains (Kp 150, Ki 200, Kd 30) every step of that sequence settles within 2° in 1.8 s or less with at most 1.1° of overshoot, and the arm holds any target we tried from −60° to +60°.

## Design and Testing Methods

### Physics and control model

#### 1D helicopter dynamics

The ducted fan pushes up on the end of a hinged arm. The hinge allows one rotational degree of freedom, so the controlled variable is the arm angle θ: 0° is level and −90° is hanging straight down. The fan can push the arm up but cannot pull it down; gravity supplies the downward torque, and hinge friction and the motor's response also affect the motion. A qualitative torque balance, with positive torque raising the arm, is:

J·θ̈ = τ_fan(u, θ) − mgℓ·cos θ − τ_damping(θ̇) − τ_friction

J is the arm's rotational inertia, u the PWM motor command, and mgℓ cos θ the gravity torque of a centre of mass at distance ℓ from the hinge. The cos θ term explains why holding the arm takes the most power near level and less above or below it. We did not measure J, m, ℓ or the fan's thrust constant, so this model guides the design rather than predicting settling times.

The system is one-sided: the motor command can't go below zero, and at the top it is limited by the PWM range and our cap. When the controller asks for more than the motor can give, the integral term keeps growing for nothing. These limits are why the code clamps the command, uses integral anti-windup and starts with a gradual ramp.

#### Angle from accelerometer and gyroscope

The accelerometer measures the direction of gravity but also picks up vibration and the arm's own acceleration. The gyroscope measures angular velocity smoothly but drifts when integrated. A complementary filter combines the two so that each covers the other's weakness [5].

With our mounting, let a_x and a_z be the accelerometer readings in g along the arm and "up" axes. After removing measured offsets, arm = −(a_x − 0.07) and up = a_z + 0.22. Each is then smoothed every sample with a[k] = a[k−1] + 0.05·(a_now[k] − a[k−1]), a time constant of about 20 ms. The handout suggests this smoothing for the helicopter, because the fan shakes the accelerometer [5]. The gravity angle is θ_acc = atan2(arm, up)·180/π. The y-axis gyro reading ω_y in degrees per second is positive when the arm rises. With Δt = 0.001 s:

θ̂[k] = 0.99·(θ̂[k−1] + ω_y[k]·Δt) + 0.01·θ_acc[k]

The 0.99/0.01 weights are the starting values the course recommends [5]; they worked on our rig without change.

#### Feedback, feedforward and saturation

The error is e[k] = θ_set[k] − θ̂[k]. The derivative term uses the measured gyro rate rather than the change in error. While the setpoint is constant, de/dt = −dθ̂/dt, so −Kd·ω_y is the same damping, but it does not kick when the target jumps and it does not amplify the angle estimate's noise. The command before limits is:

u*[k] = Kp·e[k] + I[k] − Kd·ω_y[k] + F(θ_set[k]),   with   I[k] = I[k−1] + Ki·e[k]·Δt

I is held during the startup ramp and limited to the range −ff_gain to 6000. The motor command is u[k] = min(cap, max(0, u*[k])), with Kp = 150, Ki = 200, Kd = 30 and cap = 5800.

The feedforward term is F(θ_set) = ff_gain·cos(θ_set)^1.8 when cos θ_set > 0, with ff_gain = 4700. It supplies most of the holding power directly, so the integral term only corrects what's left. The cosine follows the gravity torque. The exponent 1.8 and the gain are fits to holding commands we measured (Results), not a model of the fan's thrust. F uses the setpoint, not the measured angle, so it adds no extra feedback loop.

Conditional anti-windup stops the integral from growing while the motor is saturated: if u* > cap with e > 0, or u* < 0 with e < 0, that sample's Ki·e·Δt is taken back out of I. When PID is switched on from rest, the setpoint starts at the measured angle and ramps to the target at 60°/s, with I frozen until it arrives.

#### Motor PWM and display time scales

With a 150 MHz clock, PWM divider 25 and wrap 6000, the PWM period is (6000 + 1)·25 / 150 MHz = 1.00017 ms, or 999.83 Hz. The handout sets about 1 kHz because the 4N35 optoisolator can't switch much faster [1]. The interrupt therefore runs at about 1 kHz and uses Δt = 1 ms, an error of 0.017% per step. GPIO 14 toggles once per interrupt, so it shows a 500 Hz square wave.

The plotted motor command is smoothed with the handout's display filter [1], motor_disp ← motor_disp + ((motor_cmd − motor_disp) >> 4). This is a first-order low-pass with coefficient 1/16, time constant −Δt/ln(15/16) ≈ 15.5 ms. The motor itself is driven by the raw motor_cmd; the filtered value only makes the plot readable.

### Software

The program starts from the course's MPU6050_IMU_Demo [2], which already provides the VGA driver, the Cornell protothreads, the MPU6050 driver and the 1 kHz PWM interrupt. Sensing and motor control run in the PWM-wrap interrupt on core 0, so they happen at an exact 1 kHz whatever else is running, as the handout recommends [1]. Core 0 also runs the button and serial protothreads; core 1 runs only the VGA drawing thread. Slow drawing and human input therefore never delay the control arithmetic.

![](lab3-figures/fig01-group-architecture.png){6.0}

Figure 1. Implemented two-core software architecture and physical feedback path.

| Execution unit | Core / trigger | Purpose and timing |
| --- | --- | --- |
| on_pwm_wrap() | Core 0; PWM slice 2 wrap interrupt | Reads the IMU, updates the angle, runs PID, writes the PWM level; every 1.00017 ms |
| protothread_button() | Core 0; polls every 10 ms | Debounces the button; stops the motor while held, runs the four-angle sequence on release |
| protothread_serial() | Core 0; waits on UART input | Target angle, Kp/Ki/Kd, manual PWM, cap, feedforward, plot speed and stop commands |
| protothread_draw() | Core 1; VGA draw-start signal | Draws angle, target, low-passed motor command and the status text |
| core1_entry() | Core 1 start-up | Starts the core 1 scheduler with the draw thread |
| main() | Core 0 start-up | Clock, VGA, IMU start-up and I²C, PWM and its interrupt, core 1, button, protothreads |

Table 1. Every interrupt, thread and start-up function.

#### Each control interrupt

on_pwm_wrap() does the same work every period, in this order:

1. Clear the PWM slice's interrupt flag and toggle GPIO 14 (scope marker).
2. Read the six IMU values over I²C (15.16 fixed point; accelerometer in g, gyro in °/s).
3. Remove the offsets, smooth the accelerometer, compute θ_acc with atan2f, then blend it with the gyro-integrated angle (Physics, above). On the very first sample the angle starts at θ_acc rather than at a guess.
4. If PID is on: step the startup ramp, compute the error, update I (unless ramping), add P, −Kd·ω_y and the feedforward, apply anti-windup, clamp to 0…cap.
5. Write motor_cmd to PWM channel A (GPIO 4) with pwm_set_chan_level().
6. Update the display low-pass, and every 40 interrupts store angle, target and motor_disp in the 530-point circular buffers the VGA thread reads.

![](lab3-figures/fig02-isr-sequence.png){3.6}

Figure 2. Sequence of calculations performed in each PWM-wrap interrupt; graphics and user input run separately.

#### IMU set-up, calibration and the built-in filter

The MPU6050 is read over I²C0 at 400 kHz, SDA on GPIO 12 and SCL on GPIO 13. We found the axes by holding the arm hanging, level and straight up and reading the raw accelerometer (Table 6, Testing): x runs along the arm and points toward the hinge (sign −1), z is "up" when level, and y is the hinge axis, so the gyro's y reading is the arm's turn rate. The same readings gave the offsets: x reads +0.07 g too high and z −0.22 g too low; without removing them the angle was off by up to about 12°. A reversed sign would make the controller push the wrong way, so each sign was checked by moving the arm by hand.

The course driver never sets the MPU6050's digital low-pass filter. We added two register writes to mpu6050_reset(): register 0x1A = 3 turns the filter on at about 44 Hz with a 4.9 ms delay, and register 0x19 = 0 keeps the sample rate at 1 kHz [6]. The filter removes the fan's vibration inside the IMU, before our 1 kHz sampling can fold it into slow false angles. It was the largest single improvement in the project (Testing, problem 7).

![](lab3-figures/fig03-sensor-fusion.png){6.0}

Figure 3. Sensor-fusion computation with the exact axes, coefficients and equations used by the program.

![](lab3-figures/fig04-pid-feedforward.png){6.0}

Figure 4. PID feedback and target-dependent feedforward; the actuator is limited to nonnegative PWM command.

#### Display

The interrupt fills three 530-point circular arrays: angle_hist[] (measured angle), target_hist[] (target) and motor_hist[] (low-passed command). One point is stored every 40 ms, so the screen holds 530 × 40 ms = 21.2 s and the whole 20 s demo fits. On core 1, protothread_draw() waits for the frame signal, clears the back buffer, draws both axes and plots the buffers oldest to newest: target in yellow and angle in white from −90° to +90° on top, motor command in green from 0 to 6000 below. A header line prints the mode, target, gains, feedforward and current command. The buffers are shared without a lock, so a frame could show one point half-updated; that is a one-pixel glitch at worst, while a lock could delay the control interrupt. GPIO 15 toggles once per frame.

![](lab3-figures/fig05-vga-plot.png){5.5}

Figure 5. VGA plot showing measured angle and low-passed motor command during a target-change sequence.

#### Button and four-angle sequence

The button connects GPIO 11 to ground and uses the Pico's internal pull-up, so it reads 0 when pressed. protothread_button() samples it every 10 ms and accepts a new state only after three samples in a row agree, about 30 ms of debounce. A confirmed press cancels any sequence, turns PID off and sets the motor command to 0, so the arm hangs down; while the button is held, the thread keeps it that way. On release it records time_us_32(), restarts PID with a fresh startup ramp and steps the target: 0° at 0 s, +30° at 5 s, −30° at 10 s and 0° at 15 s. Elapsed time comes from the microsecond clock, not from counting thread passes, so scheduler jitter can't build up over the 15 s. After 15 s the sequence ends with PID still holding level. Pressing again restarts it; no reset is ever needed.

![](lab3-figures/fig06-button-schedule.png){6.0}

Figure 6. Button-controlled demonstration schedule; target values are commands, not measured arm angles.

#### Serial commands

protothread_serial() reads a letter, then a number where one is needed, over UART0 at 115200 baud. The gains and target are volatile globals that the interrupt reads every period, so a change takes effect within 1 ms.

| Command | Value | Action |
| --- | --- | --- |
| a | angle in degrees | Set the target and start PID (with the ramp if PID was off); cancels a running sequence |
| p / i / d | number | Set Kp, Ki or Kd |
| f | 0 or more | Feedforward gain; 0 = plain PID |
| x | 0–6000 | Motor cap |
| m | 0–6000 | PID off, motor at this command (not capped) |
| t | whole number > 0 | Plot one point every t interrupts (default 40) |
| s | none | Stop: sequence cancelled, PID off, motor off |

Table 2. Serial commands.

#### Start-up

main() sets the 150 MHz clock and initialises UART and VGA. A teammate added an IMU restart: the IMU's 3.3 V comes from GPIO 10, so main() holds SDA and SCL low, turns the IMU off for 500 ms, then on for 100 ms before starting I²C. It then sends nine SCL clocks by hand to free the bus in case the Pico was reset in the middle of a read and the IMU is still holding SDA low. Only then are GPIO 12 and 13 handed to I²C and the IMU configured. main() then sets up PWM on GPIO 4 and 5 (slice 2) with both outputs at 0, attaches on_pwm_wrap(), starts core 1, configures the scope pins and the button, and starts the core 0 protothreads.

#### Design decisions

| What we did | Simpler alternative | Why, and the cost |
| --- | --- | --- |
| Complementary filter + accelerometer smoothing + IMU low-pass | Accelerometer angle alone | Smooth short-term angle with no drift; adds about 5 ms (IMU filter) and 20 ms (smoothing) of lag on the accelerometer side |
| D from the gyro rate | Difference of successive angles | No noise amplification and no kick when the target jumps |
| Feedforward 4700·cos^1.8 | PID only | Gives most of the holding power at once; plain PID overshot upward steps by 13–21° (Testing, problem 4). Fitted, not derived |
| Conditional anti-windup | Unlimited integral | Stops I growing while the motor can't respond; removed a 2.6–4.5° overshoot on the +30° step |
| 60°/s startup ramp, I frozen during it | Step straight from hanging to level | Take-off overshoot fell from 20–54° to 0.2–1.1°; costs about 1.4 s on the first step by design |
| Cap 5800 | Full 6000 | The climb to +30° needs about 5700; a lower cap (5600) stalled at +26.3°, and the cap limits how far I can wind up |
| Core 1 only draws | Drawing inside the interrupt | Hundreds of pixel writes never delay the 1 ms control step |
| Low-passed, decimated motor trace | Raw command every sample | Readable shape on screen; the plot lags the real command by about 15 ms |
| IMU power-cycle + I²C bus recovery | Reset the Pico only | Recovers an IMU left holding the bus after a reset mid-read |
| Fixed Δt = 1 ms | Measure Δt every sample | Simple, and exact as long as the interrupt is regular (PWM-driven) |

Table 3. Design decisions.

### Hardware

The hardware is a Raspberry Pi Pico 2 on a breadboard, a ducted fan glued to the end of a PCB arm hinged to a wooden base, an MPU6050 breakout on the arm near the hinge, the course motor-driver PCB, a VGA monitor through the course VGA adapter, a pushbutton and a Raspberry Pi Debug Probe [1]. The Pico reads the IMU over I²C, runs the controller and drives the motor board with PWM. The motor side has its own supplies (12 V for the gate drive, 5 V through the barrel jack for the fan) and its own ground; the only link between the two sides is the light inside the 4N35 optoisolator.

![](lab3-figures/bench-photo-6.jpg){3.0}

Photo 1. The rig: the arm hangs from a hinge on the end of the wooden base, with the IMU near the hinge and the ducted fan at the tip.

![](lab3-figures/bench-photo-5.jpg){3.0}

Photo 2. The breadboard from above: Pico 2, VGA adapter on GPIO 16–21, and the wires to the IMU, button and motor board.

![](lab3-figures/bench-photo-1.jpg){5.0}

Photo 3. The bench during testing: the arm hangs off the table edge, with the breadboard, motor board and laptop behind it.

| Component | Job and connections |
| --- | --- |
| Raspberry Pi Pico 2 (RP2350) | Runs everything. I²C to the IMU on GPIO 12/13, IMU power from GPIO 10, PWM out on GPIO 4, UART on GPIO 0/1, VGA on GPIO 16–21, button on GPIO 11, scope markers on GPIO 14/15 |
| MPU6050 IMU (breakout) | 3-axis accelerometer (±2 g) and gyro (±250 °/s). I²C address 0x68, powered from GPIO 10 so the code can restart it |
| Motor-driver PCB | 4N35 optoisolator, power MOSFET, 1N4001 flyback diode across the motor, 0.1 µF ceramic capacitor across the motor, kill switch on the 12 V gate supply, a 10 kΩ gate pull-down and the "extra" 10 kΩ bleed resistor [1]. Built on the PCB, not a breadboard, as required |
| Power MOSFET | Originally an IRLB8721 (logic-level). It failed on 23 Oct and was replaced with an IRF520, which needs about 10 V on its gate; this board drives the gate from the 12 V supply through the 4N35 |
| Ducted fan motor | Lifts the arm. Winding resistance measured 1.2 Ω, so it can draw about 4 A when starting from 5 V |
| VGA adapter + monitor | HSYNC GPIO 16, VSYNC GPIO 17, green GPIO 18/19, blue GPIO 20, red GPIO 21, through the adapter's resistors |
| Pushbutton | GPIO 11 to ground, internal pull-up. Held = motor off; release = start the sequence |
| Raspberry Pi Debug Probe | UART to GPIO 0/1 for serial commands; SWD to the Pico's debug port for flashing and live variable reads |

Table 4. Components.

![](lab3-figures/fig07-circuit.png){6.0}

Figure 7. The whole circuit as built: every Pico pin used, and the motor board's isolated side.

![](lab3-figures/fig08-motor-driver-schematic.png){5.5}

Figure 8. Motor Driver PCB schematic (the course circuit [1]; our board has an IRF520 in place of the IRLB8721).

![](lab3-figures/fig09-block-diagram.png){6.0}

Figure 9. Block diagram of built circuit.

The motor board works like this. A PWM high on GPIO 4 lights the 4N35's LED (pins 1–2); its phototransistor then connects the 12 V gate supply, through the kill switch, to the MOSFET gate, and the MOSFET switches the fan's low side to ground. The 10 kΩ resistor from gate to ground turns the MOSFET off quickly when the opto stops conducting. The diode carries the motor's current when the MOSFET opens, so the inductive spike can't damage the MOSFET, and the capacitor shorts the brush noise [1]. Because only light crosses the 4N35, motor noise and ground bounce never reach the Pico. Its switching speed is what limits the PWM to about 1 kHz [1].

### Development setup and tools

We built with the Raspberry Pi Pico VS Code extension's toolchain: Pico SDK 2.3.1, ARM GNU toolchain 15.2, CMake and Ninja, board pico2. Each week's folder in our group repository [9] starts from a course demo [2]: week 1 from PWM_Demo, weeks 2 and 3 from MPU6050_IMU_Demo. We added the extension's header block to each CMakeLists.txt so a folder opened on its own gets the Compile and Run buttons. From a terminal: `mkdir build && cd build && cmake .. -DPICO_BOARD=pico2 && make`. At first we flashed by holding BOOTSEL while plugging in USB and copying Helicopter.uf2 to the drive. From 4 November we flashed through the Debug Probe's SWD port with OpenOCD (`program Helicopter.elf verify reset`), so the Pico never left the rig.

| Tool | What we used it for |
| --- | --- |
| Debug Probe, UART side (GPIO 0/1, 115200 baud) | The serial commands (Table 2), and during tuning a 20 Hz text stream of angle, target and command from a test build. Only one program may hold the port: two terminals open at once split the bytes and scrambled every reading |
| Debug Probe, SWD side, with OpenOCD | Flashing, and reading angle, target, command and PID state straight from the Pico's RAM while it flew, without changing the firmware. Every 4 November number in Results was logged this way |
| Python test scripts (pid-trial.py, then a tuning script) | Each run: motor off, wait for the arm to hang still, send gains and a list of targets, log every sample, motor off, then print overshoot, settling time, final angle and hold command per step. Safety stops: motor off past a set angle, or after 2.5–3 s at the cap without the arm rising |
| Hover-test build (week2_hover_test) | Type a duty, read the settled angle twice a second (Table 7) |
| I²C check build | Prints the SDA/SCL levels and the IMU's WHO_AM_I once a second (problem 1) |
| VGA plot | The main visual check: angle, target and low-passed command over 21 s, with the gains printed above |
| Digital multimeter | Motor-board checks before powering up: kill switch, gate and bleed resistors, motor winding |
| GPIO 14 and 15 | Toggle once per interrupt and once per VGA frame, for a scope |

Table 5. Tools.

### Testing methods

We built the system in the order of the weekly checkpoints and tested each piece alone before adding the next. Before every powered test the arm was clear and one of us kept a hand on the kill switch; every scripted run started and ended with the motor off.

1. **Open loop (week 1).** We changed the week 1 demo to start the PWM at 0 instead of 3000, so the fan doesn't spin at boot, then typed duty cycles over serial and watched the fan speed follow.
2. **Angle only, motor off (week 2).** We printed the raw accelerometer with the arm hanging, level and straight up (Table 6), chose the axes and signs, and measured the offsets. We checked the gyro sign by watching it read positive while lifting the arm by hand.
3. **Open-loop holding power.** With the hover-test build we stepped the duty and recorded where the arm settled (Table 7). This gave the first Kp guess and later the feedforward curve. It also showed hysteresis: duty 2000 settled at −47° coming up but −36° coming down.
4. **Closed loop: P, then D, then I.** A scripted grid of Kp 20–80 and Kd 0–10 with Ki = 0 showed the textbook behaviour. P alone sags below the target (Kp 80, Kd 6 held about −34° for a 0° target), more Kp sags less, and any Kd ≥ 3 removed the wobble and cut settling from about 8 s to 1–2 s. Adding I removed the sag. After that we tuned one run at a time, choosing each run from the last result, and kept every log.
5. **The demo sequence, over serial and then on the button.** For tuning, a script sent 0, +30, −30 and 0° at 5 s intervals, so nobody's hand was near the arm. The button was tested first by forcing GPIO 11 low from the Debug Probe, then with the real button: held = motor off and arm down; release = the sequence on time; no reset between runs.

| Arm pose | a_x (g) | a_y (g) | a_z (g) |
| --- | --- | --- | --- |
| Hanging | +1.08 | −0.06 | −0.24 |
| Level | +0.10 | +0.04 | +0.81 |
| Straight up | −0.94 | −0.01 | −0.21 |

Table 6. Raw accelerometer at three poses (23 Oct). x is along the arm, pointing toward the hinge; z reads about −0.2 g whenever the arm is vertical, which gave the z offset.

| Duty (of 6000) | 0 | 1000 | 2000 | 2500 | 2900 | 3100 | 3300 | 3500 | 3600 | 4000 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Settled angle | −76° | −62° | −47° up / −36° down | −28° | −20° | −15° | −11° | −4° | −0.5 ± 1.5° | ran away to +67° |

Table 7. Open-loop hover test with the original IRLB8721 (23 Oct). Above level a little more duty runs the arm away upward, because gravity's torque falls as cos θ, so open loop can't hold any angle above level.

#### Problems we found and how we found them

| # | Symptom | How we found the cause | Fix |
| --- | --- | --- | --- |
| 1 | After flashing, VGA black and serial silent | The I²C check build showed the IMU not answering: a loose wire. The code was stuck in IMU start-up | Re-seated the wires; added I²C bus recovery; a teammate added the IMU power-cycle |
| 2 | Angle read +5 to +17° hanging with the motor off | Raw readings were all zero; our offsets turn zeros into about +17° | Same loose wire |
| 3 | Controller at full command, arm stuck near the bottom | Open loop, 4000–4500 flung the arm up but 5000 couldn't lift it (gyro at its ±250 °/s limit while the arm shook). We blamed the supply sagging at high duty | Capped the command at 4500. These runs were before the IMU filter (problem 7), so we no longer rely on this explanation |
| 4 | Upward steps overshot 13–21° (0 → +30 peaked near +47°) | Holding takes most power at level, less above; the integral carries the old angle's power into the new step, about 900 too much. A target ramp made it worse (20.7°); an integral band broke control | Feedforward from the setpoint: +30 overshoot 1.2° on the first try |
| 5 | From rest the arm flew 20–54° past the first target | Full PID error plus full feedforward at once; the gyro saturated, so D couldn't brake | 60°/s startup ramp: 3.0–3.2° |
| 6 | Fan kept spinning at command 0, even with the kill switch off | The kill switch only removes gate drive, so the MOSFET was conducting by itself. The run log shows it failed while a loose motor cable was being reconnected | Replaced with an IRF520. Holding level went from about 3560 to about 4760 (it needs ~10 V of gate), so the cap rose to 5500, later 5800 |
| 7 | Same capped command ended at +17°, +31.5° or never lifted; gyro read ±200 °/s while the arm barely moved | The IMU's low-pass filter register (0x1A) was never set, so fan vibration reached our 1 kHz samples and aliased into slow false angles | DLPF on at 44 Hz: hold noise 19 → 0.7 °/s; the next flight went rest → +30° in 2.0 s with 0.2° overshoot |
| 8 | +30° step ended 2.6–4.5° high, command at the cap 78–91% of the step | The integral kept growing at the cap, then took seconds to unwind | Anti-windup; it showed cap 5600 was too low (stalled at +26.3°), so cap 5800: +29.9°, peak 30.1° |
| 9 | Take-off still overshot level by 3–7.5° | During the ramp the arm lags the moving setpoint and the integral stored that lag | I frozen during the ramp: 0.2–1.1° |
| 10 | After a sequence, kill switch off then on made the arm leap and swing | PID stays on at the end; with the fan unpowered the arm drops and the command climbs to the cap, so re-enabling the fan applies 5800 at once | Procedure: press the button or type s before switching the motor back on. A code fix is in Conclusions |

Table 8. Problems in the order we met them. Results from before problem 7 are kept because they explain decisions made at the time; their in-flight angles are not reliable.

### Use of AI

We used Claude (Anthropic, through Claude Code) in all three weeks. Appendix B is the prompt log, with the words exchanged and the edits suggested and accepted in each session. AI-written code is marked in Appendix A with the course's BEGIN/END AI-GENERATED CODE markers [8].

- **Code.** Claude co-wrote most of what we added to the course demo: the angle calculation and calibration constants, the VGA plots, PID and the serial commands (week 2), the button sequence, feedforward and startup ramp (week 3), and the IMU low-pass setting and anti-windup. Every one of those commits carries a Co-Authored-By: Claude line in our repository [9]. The IMU power-cycle and the move of I²C to GPIO 12/13 are a teammate's commit with no AI. Hunter Adams' demos supplied the VGA driver, protothreads, MPU6050 driver and the program structure [2].
- **How we used its suggestions.** Every change was built and flown on our rig before we kept it. Several suggestions were tried and dropped after testing: a target ramp and an integral band (problem 4), and an automatic "no lift" stop that we reverted before a powered test.
- **Testing.** Claude wrote the trial and tuning scripts and ran the scripted bench runs over the Debug Probe while we watched the arm and held the kill switch, choosing each next run from the last result. All measured values in this report come from those logs, our meter readings or the VGA screen.
- **Debugging.** Claude suggested the I²C check build, the explanation for the failed MOSFET, the IMU filter register and anti-windup, and walked us through the meter checks of the motor board.
- **This report.** Claude drafted the Development setup, Testing, Results, Conclusions, References and Appendix B sections from our data and code, revised the Design sections, and drew Figures 7, 13 and 14 from our wiring and logged numbers. We checked every number against the logs.

### Week-by-week development

| Week (dates from git) | Software | Hardware | How we checked it |
| --- | --- | --- | --- |
| 3 (4 Nov) | Week 2 checkoff build (IMU power-cycle, I²C on GPIO 12/13); IRF520 cap; IMU low-pass filter; anti-windup; I frozen in the ramp; final gains 150/200/30, cap 5800 | Board metered; hinge re-hung; button on GPIO 11 | 8 gain sets on the demo sequence (Figure 13); 3 repeat sequences (Table 10); ±45° run; real button test; VGA photos |
| 2–3 (23–30 Oct) | Feedforward and startup-ramp trials; week 3 code: button sequence, gains set at boot, 40 ms plot | IRLB8721 failed; IRF520 fitted | Step overshoot with and without each change (problems 4–6) |
| 2 (23 Oct) | Angle from the complementary filter with our axes and offsets; VGA angle and low-passed motor plots; P/I/D over serial; I²C recovery; cap 4500 | IMU wired; Debug Probe on UART | Raw readings at 3 poses (Table 6); hover test (Table 7); Kp/Kd grid; 0 → +30 → −30 → 0 held within 1° at Kp 100, Ki 80, Kd 12 |
| 1 (to 23 Oct) | PWM demo starting at 0; replies with the duty set | Arm, hinge and fan assembled; motor circuit soldered on the PCB | Fan speed followed typed duty; motor off at boot |

Table 9. Development steps, newest first.

## Results

With one set of gains (Kp 150, Ki 200, Kd 30, feedforward 4700, cap 5800) the arm runs the four-angle sequence with every step settled within 2° in 1.8 s or less and at most 1.1° of overshoot, the same within 0.1 s over three runs, and holds every target we tried from −60° to +60°.

### How we measured

Each 4 November number comes from logging the Pico's angle and motor command over SWD during a run, with the target changed every 5 s (the demo timing). For each step:

- **Within 5°**: time from the target change until the angle first comes within 5° of the target.
- **Settling time**: time after which the angle stays within 2° of the target until the step ends.
- **Overshoot**: how far the angle went past the target in the direction it was moving.
- **Final angle** and **hold command**: mean angle and mean motor command over the last 1.2 s of the step.

To repeat a test, flash the week 3 code, open a serial terminal, type `a` and a target, and change the target every 5 s; or press the button.

### The four-angle demo sequence

![](lab3-figures/fig10-vga-demo-sequence.jpg){5.5}

Figure 10. VGA during the button sequence with the final settings. Top: target (yellow) and measured angle (white), −90° to +90°. Bottom: low-passed motor command, 0 to 6000. The header reads angle 0.1°, target 0.0, motor 4258 at the end.

Figure 10 shows every feature the handout asks for. At the far left the arm is still holding an earlier target. Pressing the button drops the command to 0 and the arm falls toward rest. On release the white trace climbs along a straight line, the 60°/s ramp, and meets level with no visible overshoot, while the motor trace rises to about 4500 and stays flat. At 5 s the arm climbs to +30° in about a second and the command barely changes: the feedforward falls above level, but our arm needs more power there (Figure 14), so the integral term makes up the difference. At 10 s the command drops to 0 for a moment, because only gravity can pull the arm down, then levels near 3000 while the angle dips a few degrees below −30° and recovers. At 15 s the arm returns to level. Each target is held as a flat line, and the motor trace shows the shape of the control signal at every step, as the handout requires [1].

### Settling times at different angles

| Step | Within 5° | Settling time (2°) | Overshoot | Final angle | Hold command |
| --- | --- | --- | --- | --- | --- |
| Rest (about −82°) → 0° | 1.62–1.68 s | 1.78–1.81 s | 0.2–1.1° | +0.10 to +0.39° | 4883–5068 |
| 0° → +30° | 0.77–0.79 s | 1.03–1.11 s | 0.1–0.3° | +30.01 to +30.15° | 5363–5384 |
| +30° → −30° | 0.69–0.72 s | 1.25–1.31 s | 0.1–0.2° | −30.04 to −30.10° | 2830–2893 |
| −30° → 0° | 0.45–0.48 s | 0.53–0.56 s | 0.4–0.7° | −0.2 to 0.0° | 4606–4628 |

Table 10. Three demo sequences in a row with the final settings, each from rest (4 Nov). Ranges are min–max over the runs (two runs for the last hold command).

| Step | Within 5° | Settling time (2°) | Overshoot | Final angle | Hold command |
| --- | --- | --- | --- | --- | --- |
| Rest → +45° | 3.19 s | 3.56 s | 0.5° | +44.95° | 5385 |
| +45° → −45° | 0.72 s | 2.22 s | 13.5° | −44.62° | 2320 |
| −45° → +15° | 0.56 s | not within 2° by 5 s | 2.7° | +14.64°, still creeping | 4683 |
| Hold +60° (VGA, Figure 11) | | | | 60.0° | 4626 |
| Hold −60° (VGA, Figure 12) | | | | −60.0° | about 1030 |

Table 11. Other angles with the same settings. The ±60° rows are read off the VGA header.

Every demo step settles within 2° in 1.8 s or less, and the three runs agree to within 0.1 s. The first step is slowest only because of the deliberate ramp: from −82° at 60°/s the setpoint alone needs 1.37 s to reach level, so the controller adds about 0.4 s. Small steps settle fastest (−30 → 0° in 0.55 s). Large downward steps are the weak spot: +45 → −45° overshot 13.5°, because the fan can only push up, so on a big drop the command hits 0 and only the D term brakes the fall. The climb from rest to +45° took 3.6 s because the command spends longer near the cap. Final angles are within 0.4° of the target on every demo step, about the size of the angle's own noise (0.07–0.39° of movement in the last 1.2 s of these steps).

### Stable range

![](lab3-figures/fig11-vga-hold-plus60.jpg){4.6}

![](lab3-figures/fig12-vga-step-minus60.jpg){4.6}

Figure 11. Holding +60° (target 60.0, motor 4626). Figure 12. A step from about +60° down to −60° (target −60.0, motor about 1030): the arm falls past the target, bounces once, then holds.

The arm was stable at every target we tried from −60° to +60° with one set of gains: −60, −45, −30, 0, +15, +30, +45 and +60° (Tables 10–11, Figures 11–12). None oscillated; +15°, reached by a 60° climb, was still creeping toward the target when its 5 s step ended. We did not try beyond ±60°, so the true limits may be wider. Below −60° there is little left to control: with the motor off the arm rests anywhere from about −64° to −82° (the hinge and the wire bundle stop it short of −90°). At +60° the hold command is 4626, 1174 below the cap, so the arm had power to spare; the cap matters more during climbs, since 0 → +30° needed about 5700. On 23 Oct, with the old MOSFET and Kp 100, Ki 80, Kd 12, the arm held every target from −70° to +50° within about 1°.

### How we chose the three gains

We tuned in the order the course PID pages suggest [4]: P first, then D to damp it, then I to remove the steady error. The rig changed twice during the lab (new MOSFET, IMU filter), and each change meant tuning again.

1. **Starting point.** Open loop, about 3600 held the arm level (Table 7). With P alone the controller can only supply that power from an error: at Kp 80 the arm sagged to about −34° (80 × 34 ≈ 2700). P alone can't hold level without a large error, which is why I is needed.
2. **D from the grid.** With Ki = 0, Kd = 0 left a ±1.3–1.5° wobble and 8 s settling; Kd 3–10 removed it.
3. **Week 2 gains, Kp 100, Ki 80, Kd 12** (old MOSFET): 2.5° overshoot from rest, settled in 3.9 s, held within 0.5°.
4. **Final gains, after the IRF520 and the IMU filter.** We flew the full demo sequence with eight gain sets (Figure 13). Kd mattered most for the downward step: at Kp 200, Ki 200, raising Kd from 20 to 30 to 40 cut the +30 → −30° overshoot from 24.1° to 9.7° to 0°. At Kd 30, lowering Kp from 200 to 150 also removed it (0.1°), and the −30° step settled faster (1.44 s against 1.72 s for Kp 200, Kd 40). Lower Ki left the arm short: with Ki 80 the −30° step stopped at −27.95° and +30° at +29.2°. We chose Kp 150, Ki 200, Kd 30. Its one weakness, 7.5° overshoot at take-off, was fixed by freezing the integral during the ramp rather than by changing gains (Table 10: 0.2–1.1°).

![](lab3-figures/fig13-gain-overshoot.png){6.0}

Figure 13. Overshoot on take-off (rest to 0°) and on the downward step (+30° to −30°) for the eight gain sets we flew, one demo sequence each (cap 5800, 4 Nov, before I was frozen during the ramp). A missing bar means no overshoot; with Ki 80 and Ki 120 the −30° step stopped short of the target instead.

### Holding power and the feedforward model

![](lab3-figures/fig14-hold-command.png){6.0}

Figure 14. Motor command needed to hold each angle with the final settings (mean of the last 1.2 s of each step, Tables 10–11), against the feedforward term 4700·cos(θ)^1.8. The gap at each angle is what the integral term supplies.

The feedforward assumes holding power is greatest at level and falls off the same way above and below. Below level our arm roughly follows it: at −45° and −60° the measured holds (2320 and about 1030) are within 300 of the curve. Above level it doesn't: +30° and +45° need about 5370–5385 against 3630 and 2470 from the curve, so the integral term supplies 1700–2900 there. Holding level also depends on how the arm got there: 4606–4628 after coming up from −30°, 4883–5068 after take-off. On 23 Oct the open-loop holds also fit the curve below level and scattered above it. We did not find the cause; hinge friction, the six-wire bundle pulling harder as the arm rises, and thrust changing with angle are all possible. In practice the feedforward does the job it was added for (removing the upward overshoot of problem 4), while the integral term and anti-windup still carry a large share above level. This is also why a climb from level to +30° needs about 5700 and the cap had to be 5800.

### Speed

- **Control rate.** The PWM period is (6000 + 1) × 25 / 150 MHz = 1.00017 ms, so the controller runs at 999.8 Hz: 150,000 clock cycles per update.
- **Where the time goes.** The biggest cost in the interrupt is the I²C read. At 400 kHz, reading 14 bytes takes about 155 bit times (register write, repeated start, 14 bytes with acknowledges), roughly 0.39 ms or 39% of the period. This is calculated from the bus timing, not measured. The float maths (one atan2f, cosf and powf) runs on the RP2350's single-precision FPU [7]. GPIO 14 toggles once per interrupt, so a scope shows the period (500 Hz) but not the interrupt's length; setting it high at the start and low at the end would measure that. Our logs sample far slower than 1 kHz, so they can't prove that no interrupt ran late, though they show no gaps or stalls.
- **Sensor delay.** The IMU's 44 Hz filter adds about 4.9 ms [6] and the accelerometer smoothing has a time constant of about 20 ms. The gyro, which drives the D term and most of the angle, is not smoothed by our code.

### Accuracy and error ranges

- **Steady angle:** final angles within 0.4° of target on every demo step (Table 10); ±45° within 0.4°; +15° within 0.4° but still moving.
- **Repeatability:** across three demo runs, settling times varied by at most 0.08 s and final angles by at most 0.3°.
- **Angle estimate:** at rest the angle moved less than 0.1° over 6 s (−81.07° to −80.96°); during a hold the gyro noise was about 0.7 °/s with the IMU filter on. The absolute angle depends on the offsets, which we checked at three poses (Table 6) but not against an independent angle reference.

### Requirements

| Requirement [1] | Result and evidence |
| --- | --- |
| Angle measured and shown on VGA; a noisy signal investigated | Met (Figures 10–12); noise traced to the IMU filter and fixed (problem 7) |
| Low-passed motor command shown, shape visible | Met: >> 4 low-pass, visible steps in Figures 10–12 |
| Set angle and gains shown on VGA or serial | Met: VGA header shows target, Kp, Ki, Kd, ff, motor command |
| Serial commands at any time for angle, Kp, Ki, Kd, effective immediately | Met: read by the next interrupt; gains changed and restored read back correctly |
| One set of gains stable over the hover range | Met from −60° to +60° (Tables 10–11) |
| Quick and accurate, without excessive oscillation | Demo steps settle within 2° in ≤ 1.8 s with ≤ 1.1° overshoot |
| Button: motor off while held; 0, +30, −30, 0° at 0, 5, 10, 15 s; no reset | Met with the real button; no reset needed between any runs |

Table 12. Handout requirements and the evidence for each.

### Lab question: what is the "extra" 10 kΩ resistor for?

Our reading of the circuit, from meter checks rather than a schematic: it runs from the kill switch's "off" side (the 4N35 collector, pin 5) to the motor-side ground. We measured 9.7 kΩ from pin 5 to the supply ground with the switch off, next to the 9.68 kΩ gate pull-down. When the kill switch disconnects 12 V, the 4N35 collector would otherwise float; the bleed resistor holds it at ground so leftover charge drains away and the MOSFET turns fully off. Without it the gate could sit partly on, the state that heats a MOSFET.

settling times varied by at most 0.08 s

## Conclusions

We built a one-degree-of-freedom helicopter that holds any angle we tried from −60° to +60° with one set of gains (Kp 150, Ki 200, Kd 30). It runs the handout's four-angle sequence from the button with every step settled within 2° in under 1.8 s and less than 1.2° of overshoot, repeatably, and the VGA shows the angle, target and low-passed motor command clearly enough to read the controller's behaviour at each step. It is easy to use: the gains are set at power-up, the button restarts the demo without a reset, and every setting can be changed over serial while it flies.

**What we learned.** Most of the improvement came from fixing what the controller was given, not from changing gains. The biggest single fix was one register: with the MPU6050's low-pass filter off, fan vibration aliased into false angles and no gain set worked reliably; with it on, the first flight held +30° to within 0.2°. Plain PID handles a load that changes with angle badly, because the integral is slow to learn a new holding power; feedforward supplies most of it directly. A motor that can only push, with a command that saturates, needs anti-windup and a gentle start: freezing and limiting the integral did more for overshoot than any gain change in Figure 13. Logging every run turned tuning from guessing into comparing numbers, and showed us when an earlier conclusion (the "supply limit" of problem 3) rested on bad data.

**Problems and debugging.** The hardest problems were hardware: a loose IMU wire that froze the program at start-up, a MOSFET that failed and kept the fan running with the kill switch off, and the replacement MOSFET that changed every power number. We found each by isolating one part at a time: a build that only tested the I²C bus, the fact that the kill switch removes only the gate drive, and meter checks of the board before powering it again (Table 8).

**What we would do differently.**

- Turn the IMU's low-pass filter on in week 2. Most of our 23 Oct tuning data was taken without it.
- Fit a logic-level MOSFET (IRLB8721 or similar) instead of the IRF520, which needed a 5800 cap on this board's gate drive.
- Make the controller safe when the fan loses power: stop PID if the command sits at the cap for about 2 s without the arm rising, and require the button or a new target to restart. We wrote this and it stopped the controller correctly with the fan unpowered, but we reverted it before a powered flight could show it doesn't trigger on a normal climb. Until then, press the button before turning the kill switch back on.
- Find out why holding above level takes more power than the cos model (Figure 14), for example by re-measuring with the wires routed along the hinge axis, and fit the feedforward to both sides.
- Measure the interrupt's length on a scope (Speed).

**Comments on the lab.** It would help if the handout said that the MPU6050 demo leaves the IMU's digital low-pass filter off: the helicopter's fan vibration makes this matter far more than in the reaction-wheel lab. A recommended logic-level replacement MOSFET with the same pinout would also help groups whose board gets damaged.

## References

1. V. H. Adams, "1D Helicopter (PID control)," ECE 4760 Lab 3 handout, with its Motor Circuit and Display pages. [vanhunteradams.com/Pico/Helicopter/Helicopter.html](https://vanhunteradams.com/Pico/Helicopter/Helicopter.html)
2. V. H. Adams, Hunter-Adams-RP2040-Demos: PWM/PWM_Demo, Sensors/MPU6050_IMU_Demo, VGA driver, protothreads. [github.com/vha3/Hunter-Adams-RP2040-Demos](https://github.com/vha3/Hunter-Adams-RP2040-Demos)
3. Vishay, 4N35 optocoupler datasheet; International Rectifier/Infineon, IRF520 and IRLB8721 MOSFET datasheets.
4. V. H. Adams, "PID control" and "PID: an analytical introduction." [vanhunteradams.com/PID/PID.html](https://vanhunteradams.com/PID/PID.html)
5. V. H. Adams, "Complementary filters." [vanhunteradams.com/Pico/ReactionWheel/Complementary_Filters.html](https://vanhunteradams.com/Pico/ReactionWheel/Complementary_Filters.html)
6. InvenSense, MPU-6000/MPU-6050 Register Map and Descriptions, RM-MPU-6000A-00: registers 0x19 (sample rate) and 0x1A (DLPF bandwidth and delay).
7. Raspberry Pi Ltd, RP2350 datasheet (PWM, Cortex-M33 FPU) and Pico C SDK documentation.
8. V. H. Adams, ECE 4760 course policy: lab reports and AI use. [vanhunteradams.com/Pico/CourseMaterials/Policy.html](https://vanhunteradams.com/Pico/CourseMaterials/Policy.html)
9. Our group repository, PID_Helicopter folder: code, README with bench numbers, git history. [github.com/sharonxrzhu/RP2350-projects-for-ECE4760](https://github.com/sharonxrzhu/RP2350-projects-for-ECE4760/tree/main/PID_Helicopter)

## Appendix A: Code listing

The week 3 program, PID_Helicopter/week3_Helicopter/helicopter.c in our repository [9], as demonstrated. Lines without markers are Hunter Adams' MPU6050_IMU_Demo [2]. Lines between BEGIN/END AI-GENERATED CODE markers were written with Claude (the policy's markers [8]); lines between GROUP-MEMBER markers are a teammate's, written without AI. The markers were placed by comparing this file with the course demo line by line, so any line that differs from the demo is inside one. The VGA driver, protothreads and MPU6050 read routine are the course's files, unchanged except for the filter set-up shown at the end.

```c
/**
 // ################## BEGIN AI-GENERATED CODE ##################
 * 1D Helicopter (PID control) - ECE 4760 Lab 3, week 3
 * Raspberry Pi Pico 2 (RP2350)
 *
 * Built on our week 2 code (week2_IMU_Demo/imu_demo.c), which started from
 * Hunter Adams' MPU6050_IMU_Demo (vha3@cornell.edu).
 * Lab handout: https://vanhunteradams.com/Pico/Helicopter/Helicopter.html
 *
 * WEEK 3 (from the handout; weeks 1 and 2 must still work)
 *  [x] Angle of the arm from a complementary filter of accel + gyro,
 *      shown on the VGA (-90 deg = hanging straight down)
 *  [x] Low-passed motor command shown on the VGA (not the raw PWM)
 *  [x] Set angle and PID gains shown on the VGA (text, top left)
 *  [x] Serial commands, any time, taking effect right away:
 *      target angle, Kp, Ki, Kd (see the serial thread for all of them)
 *  [x] PID sets the PWM duty of the motor; one set of gains for the whole
 *      range (Kp 150, Ki 200, Kd 30; they start set, see below)
 *  [x] Button (not reset) demo sequence with the current gains:
 *        held     -> motor off, arm hanging down
 *        released -> t = 0 s level, 5 s +30 deg, 10 s -30 deg, 15 s level
 *  [x] Never needs a reset: the button restarts the sequence from hanging
 *
 * Not plain PID (say so in the report): a feedforward term adds the power
 * that holding the arm at the aim angle needs (FF_GAIN * cos^1.8), so the I
 * term only fixes what's left. Without it, upward steps overshot 13-21 deg.
 * And after a fresh start the aim slides up at START_RAMP deg/s, so the arm
 * doesn't fly past the first target; I is held during that slide. I also
 * stops growing while the motor is at its limit (anti-windup), and the IMU's
 * own 44 Hz low-pass filter keeps motor vibration out of the angle.
 * Serial 'f 0' turns feedforward off.
 *
 * HARDWARE CONNECTIONS
 *  - GPIO 0  ---> UART TX  (to the Debug Probe / USB-serial adapter's RX)
 *  - GPIO 1  ---> UART RX  (to its TX)
 *  - GPIO 4  ---> PWM to the motor board (PWM terminal; MCU GND to Pico GND)
 *  - GPIO 10 ---> MPU6050 3.3V (the code power-cycles the IMU at boot)
 *  - GPIO 11 ---> button ---> GND (physical pins 15 and 18; no resistor,
 *                 the Pico's internal pull-up is used)
 *  - GPIO 12 ---> MPU6050 SDA
 *  - GPIO 13 ---> MPU6050 SCL
 *  - GPIO 14 ---> toggles in the PWM interrupt (scope: should be 500 Hz)
 *  - GPIO 15 ---> toggles once per VGA frame
// ################### END AI-GENERATED CODE ###################
 *  - GPIO 16 ---> VGA Hsync
 *  - GPIO 17 ---> VGA Vsync
 *  - GPIO 18 ---> 470 ohm resistor ---> VGA Green
 *  - GPIO 19 ---> 330 ohm resistor ---> VGA Green
 *  - GPIO 20 ---> 330 ohm resistor ---> VGA Blue
 *  - GPIO 21 ---> 330 ohm resistor ---> VGA Red
 // ################## BEGIN AI-GENERATED CODE ##################
 *  - RP2350 GND ---> VGA GND, MPU6050 GND, motor board MCU GND, button
 *  Motor board: IRF520 MOSFET (fitted 23 Oct in place of the IRLB8721).
// ################### END AI-GENERATED CODE ###################
 */

// Include standard libraries
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
// Include PICO libraries
#include "pico/stdlib.h"
#include "pico/multicore.h"
// Include hardware libraries
#include "hardware/pwm.h"
#include "hardware/dma.h"
#include "hardware/irq.h"
#include "hardware/adc.h"
#include "hardware/pio.h"
#include "hardware/i2c.h"
#include "hardware/clocks.h"
#include "hardware/sync.h"
// Include custom libraries
#include "VGA/vga16_graphics_v3.h"
#include "mpu6050.h"
#include "pt_cornell_rp2040_v1_4.h"

// We will start drawing at column 81
#define LEFT_EDGE 81

// ---- BEGIN GROUP-MEMBER CODE (no AI) ----
// The IMU's power wire is on this pin, so main() can power-cycle the IMU at boot
#define IMU_POWER_PIN 10
// ---- END GROUP-MEMBER CODE ----

// Rescale the measurements for display
#define OLD_RANGE 500.  // (+/- 250)
#define NEW_RANGE 150.  // (looks nice on VGA)
#define OLD_MIN -250.
#define OLD_MAX 250.
#define ACCEL_SCALE 120.0

// ################## BEGIN AI-GENERATED CODE ##################
// === arm angle (complementary filter) ===
// Which IMU axis is which on our arm (measured 23 Oct). 0 = x, 1 = y, 2 = z.
#define ARM_AXIS  0      // x: along the arm
#define UP_AXIS   2      // z: up when the arm is level
#define GYRO_AXIS 1      // y: along the hinge
// +1.0f or -1.0f, chosen so that each reading goes UP as you lift the arm
#define ARM_SIGN  -1.0f   // x points toward the hinge (+1 g hanging, -1 g straight up)
#define UP_SIGN    1.0f   // z reads about +1 g when level
#define GYRO_SIGN  1.0f   // checked: y reads positive while the arm rises
// Calibration: our accelerometer reads a little off on x and z, in g.
// Measured with the arm hanging, level and straight up (23 Oct).
#define ACCEL_X_OFFSET  0.07f
#define ACCEL_Z_OFFSET -0.22f

#define DT           0.001f    // seconds between samples (the interrupt runs at 1 kHz)
#define ACCEL_SMOOTH 0.05f     // low-pass on the accelerometer: smaller = smoother, slower
#define ACCEL_WEIGHT 0.01f     // how much to trust the accelerometer each sample
#define RAD_TO_DEG   57.29578f // 180 / pi

// Smoothed accelerometer readings, in g
float arm_g = 0.0f ;
float up_g = 0.0f ;
// Best guess of the arm angle, degrees. 0 = level, -90 = hanging straight down
volatile float angle = 0.0f ;
// How fast the arm is turning, degrees per second (straight from the gyro)
volatile float angle_rate = 0.0f ;
// 0 until the first sample has set the starting angle
int angle_started = 0 ;
// ################### END AI-GENERATED CODE ###################

// Place the plots
#define TOP_PLOT_BOTTOM 230
#define BOTTOM_PLOT_BOTTOM 430
#define PLOT_WIDTH 530
// ################## BEGIN AI-GENERATED CODE ##################
// Screen row for an angle in degrees: +90 at row 80, 0 at row 155, -90 at row 230
#define ANGLE_Y(a) (TOP_PLOT_BOTTOM - 75 - (int)((a) * 75.0f / 90.0f))
// Screen row for a motor command: 0 at row 430, 6000 at row 280
#define MOTOR_Y(m) (BOTTOM_PLOT_BOTTOM - (int)((m) * 150 / 6000))
// ################### END AI-GENERATED CODE ###################

// Arrays in which raw measurements will be stored
fix15 acceleration[3], gyro[3];

// ################## BEGIN AI-GENERATED CODE ##################
// Arrays for circular display buffer: the last PLOT_WIDTH samples
float angle_hist[PLOT_WIDTH] ;   // arm angle, degrees
int motor_hist[PLOT_WIDTH] ;     // low-passed motor command, 0-6000
float target_hist[PLOT_WIDTH] ;  // target angle, degrees
// ################### END AI-GENERATED CODE ###################

// Pointer to head of buffer
volatile int head = 0 ;

// character array
// ################## BEGIN AI-GENERATED CODE ##################
char screentext[80];

// draw speed
// one point every 40 ms: 530 points = 21 s, so the whole 20 s sequence fits
volatile int threshold = 40 ;
// ################### END AI-GENERATED CODE ###################

// Some macros for max/min/abs
#define min(a,b) ((a<b) ? a:b)
#define max(a,b) ((a<b) ? b:a)
#define abs(a) ((a>0) ? a:-a)

// semaphore
static struct pt_sem vga_semaphore ;

// Some paramters for PWM
#define WRAPVAL 6000
#define CLKDIV  25.0
uint slice_num ;

// ################## BEGIN AI-GENERATED CODE ##################
// === motor ===
// The motor's PWM is on GPIO 4 (physical pin 6): PWM slice 2, channel A
// 0 = off, WRAPVAL (6000) = full power
// Highest command the PID controller may give the motor. A step from level to
// +30 needs about 5700: at 5600 it stopped at +26 (IRF520, bench test, 4 Nov).
// Change it over serial with x.
#define MOTOR_CAP 5800
volatile int motor_cap = MOTOR_CAP ;
volatile int motor_cmd = 0 ;
// Smoothed copy of motor_cmd, only for the screen
volatile int motor_disp = 0 ;

// === PID controller ===
// 0 = motor set by hand ('m'), 1 = the controller sets it
volatile int pid_on = 0 ;
// Where we want the arm, degrees (0 = level)
volatile float target = 0.0f ;
// The three gains. They start at the values we tuned (23 Oct), so the button
// demo works straight after power-up. Change them over serial with p, i and d
volatile float Kp = 150.0f ;
volatile float Ki = 200.0f ;
volatile float Kd = 30.0f ;
// Feedforward: about the power needed to hold the arm level (4900-5200 with
// the IRF520; hinge friction makes it depend on the direction). The controller
// adds FF_GAIN * cos(aim)^1.8, which matches how the holding power falls off
// above and below level (measured 23 Oct, IRLB8721).
// 0 = off (plain PID). Change it over serial with f
#define FF_GAIN 4700.0f
volatile float ff_gain = FF_GAIN ;
// After a fresh start the aim point slides toward the target at this many
// degrees per second, instead of jumping (otherwise the arm flies up to
// ~50 deg past level). Later target changes jump straight there.
#define START_RAMP 60.0f
// Where the controller is aiming right now, degrees (slides to target)
volatile float setpoint = 0.0f ;
// 1 from a fresh start until the aim point reaches the target
volatile int starting = 0 ;
// Button demo sequence (see protothread_button)
// 1 while the button is held down (after debouncing)
volatile int button_held = 0 ;
// 1 while the sequence is running; seconds since the button was let go
volatile int seq_running = 0 ;
volatile float seq_time = 0.0f ;
// The I term so far, already in motor units (0-6000)
volatile float i_term = 0.0f ;
// ################### END AI-GENERATED CODE ###################


void drawAxes() {
    // Draw the static aspects of the display
    setTextSize(1) ;
    setTextColor(WHITE);

    // Draw bottom plot
    drawHLine(75, 430, 5, CYAN) ;
    drawHLine(75, 355, 5, CYAN) ;
    drawHLine(75, 280, 5, CYAN) ;
    drawVLine(80, 280, 150, CYAN) ;
    // ################## BEGIN AI-GENERATED CODE ##################
    sprintf(screentext, "3000") ;
    setCursor(45, 350) ;
    writeString(screentext) ;
    sprintf(screentext, "6000") ;
    setCursor(45, 280) ;
    writeString(screentext) ;
    sprintf(screentext, "0") ;
    setCursor(50, 425) ;
    writeString(screentext) ;
    sprintf(screentext, "motor command (low-passed)") ;
    setCursor(85, 265) ;
    // ################### END AI-GENERATED CODE ###################
    writeString(screentext) ;

    // Draw top plot
    drawHLine(75, 230, 5, CYAN) ;
    drawHLine(75, 155, 5, CYAN) ;
    drawHLine(75, 80, 5, CYAN) ;
    drawVLine(80, 80, 150, CYAN) ;
    sprintf(screentext, "0") ;
    setCursor(50, 150) ;
    writeString(screentext) ;
    // ################## BEGIN AI-GENERATED CODE ##################
    sprintf(screentext, "+90") ;
    setCursor(50, 75) ;
    writeString(screentext) ;
    sprintf(screentext, "-90") ;
    setCursor(50, 225) ;
    writeString(screentext) ;
    sprintf(screentext, "arm angle (deg)") ;
    setCursor(85, 65) ;
    // ################### END AI-GENERATED CODE ###################
    writeString(screentext) ;
}

volatile int throttle = 10 ;

// Interrupt service routine
void on_pwm_wrap() {

    // Clear the interrupt flag that brought us here
    pwm_clear_irq(pwm_gpio_to_slice_num(5));
    gpio_put(14, !gpio_get(14)) ;

    // Read the IMU
    // NOTE! This is in 15.16 fixed point. Accel in g's, gyro in deg/s
    // If you want these values in floating point, call fix2float15() on
    // the raw measurements.
    mpu6050_read_raw(acceleration, gyro);

    // ################## BEGIN AI-GENERATED CODE ##################
    // --- Estimate the arm angle ---
    // 1. This sample's accelerometer readings along the arm and "up", in g,
    //    with our accelerometer's offsets taken off
    float arm_now = ARM_SIGN * (fix2float15(acceleration[ARM_AXIS]) - ACCEL_X_OFFSET) ;
    float up_now  = UP_SIGN  * (fix2float15(acceleration[UP_AXIS])  - ACCEL_Z_OFFSET) ;
    if (!angle_started) {
        arm_g = arm_now ;
        up_g  = up_now ;
    }
    // 2. Smooth them: the motor shakes the accelerometer
    arm_g += ACCEL_SMOOTH * (arm_now - arm_g) ;
    up_g  += ACCEL_SMOOTH * (up_now  - up_g) ;
    // 3. Angle from gravity alone: noisy, but it never drifts
    float accel_angle = atan2f(arm_g, up_g) * RAD_TO_DEG ;
    // 4. Turn rate from the gyro, degrees per second: smooth, but it drifts
    angle_rate = GYRO_SIGN * fix2float15(gyro[GYRO_AXIS]) ;
    // 5. Blend: last angle + what the gyro says we turned, nudged toward gravity
    if (!angle_started) {
        angle = accel_angle ;
        angle_started = 1 ;
    }
    angle = (1.0f - ACCEL_WEIGHT) * (angle + angle_rate * DT) + ACCEL_WEIGHT * accel_angle ;

    // --- PID: work out the motor command from the angle ---
    if (pid_on) {
        // Aim point: slides up after a fresh start, otherwise = target
        if (starting) {
            float step = START_RAMP * DT ;
            if (setpoint < target - step) setpoint += step ;
            else if (setpoint > target + step) setpoint -= step ;
            else { setpoint = target ; starting = 0 ; }
        }
        else setpoint = target ;
        // How far off are we? Positive = the arm is too low
        float error = setpoint - angle ;
        // I: add up the error over time (stored already multiplied by Ki).
        // Not during the startup ramp: the error there is only the arm
        // catching up, and storing it makes the arm overshoot level
        if (!starting) i_term += Ki * error * DT ;
        if (i_term > WRAPVAL) i_term = WRAPVAL ;   // don't let it grow forever
        // With feedforward, I may go below 0 to trim a guess that's too high
        if (i_term < -ff_gain) i_term = -ff_gain ;
        // P + I + D. For D, the gyro already measures how fast the angle changes
        float out = Kp * error + i_term - Kd * angle_rate ;
        // Feedforward from the aim point (not the measured angle, so it
        // can't feed back on itself). cos is negative past +/-90 deg: skip
        float c = cosf(setpoint / RAD_TO_DEG) ;
        if (ff_gain > 0.0f && c > 0.0f) out += ff_gain * powf(c, 1.8f) ;
        // Anti-windup: if the motor is already at its limit and the error wants
        // to push further, take back this sample's I. Otherwise I keeps growing
        // during a climb and the arm overshoots
        if (!starting && ((out > motor_cap && error > 0.0f) || (out < 0 && error < 0.0f)))
            i_term -= Ki * error * DT ;
        // The motor can only push up, from off to motor_cap
        if (out < 0) out = 0 ;
        if (out > motor_cap) out = motor_cap ;   // see MOTOR_CAP
        motor_cmd = (int)out ;
    }

    // --- Drive the motor ---
    pwm_set_chan_level(slice_num, PWM_CHAN_A, motor_cmd) ;
    // Smooth the command for the screen (the handout's low-pass, about 16 samples)
    motor_disp = motor_disp + ((motor_cmd - motor_disp) >> 4) ;
    // ################### END AI-GENERATED CODE ###################

    // Increment drawspeed controller
    throttle += 1 ;
    // Maintain a circular buffer for display
    if ((throttle >= threshold)) {
        // Zero drawspeed controller
        throttle = 0 ;

        // ################## BEGIN AI-GENERATED CODE ##################
        // Replace the oldest sample with the newest
        angle_hist[head] = angle ;
        motor_hist[head] = motor_disp ;
        target_hist[head] = target ;
        // ################### END AI-GENERATED CODE ###################

        // Move the pointer to the oldest data
        head = ((head+1) == PLOT_WIDTH) ? 0 : (head + 1) ;

    }
}

static PT_THREAD (protothread_draw(struct pt *pt))
{
    PT_BEGIN(pt) ;

    static int start ;
    static int i ;

    // Draw axes
    drawAxes() ;
    // Copy to other buffer
    copy_buffer_to_other() ;

    while(1) {
        // Wait for a buffer swap
        PT_YIELD_UNTIL(pt, draw_start_signal()) ;
        gpio_put(15, !gpio_get(15)) ;

        // Clear the buffer, draw the axes
        clearLowFrame(0, BLACK) ;
        drawAxes() ;

        // ################## BEGIN AI-GENERATED CODE ##################
        // Show the angle as a number, top left
        setTextSize(2) ;
        setCursor(10, 10) ;
        sprintf(screentext, "angle %6.1f deg", angle) ;
        writeString(screentext) ;
        // Second line: target, gains and who is driving the motor
        setTextSize(1) ;
        setCursor(10, 34) ;
        sprintf(screentext, "%s  target %.1f  Kp %.2f  Ki %.2f  Kd %.2f  ff %.0f  motor %d",
                pid_on ? "PID" : "manual", target, Kp, Ki, Kd, ff_gain, motor_cmd) ;
        writeString(screentext) ;
        // Third line: the button sequence
        setCursor(10, 46) ;
        if (button_held) sprintf(screentext, "button held: motor off") ;
        else if (seq_running) sprintf(screentext, "sequence %4.1f s", seq_time) ;
        else sprintf(screentext, "                ") ;
        writeString(screentext) ;
        // ################### END AI-GENERATED CODE ###################

        // Plot data oldest-->newest
        start = head ;
        for (i = 0; i < PLOT_WIDTH; i++) {
            // ################## BEGIN AI-GENERATED CODE ##################
            // Target angle, yellow (drawn first so the white angle trace is on top)
            drawPixel(LEFT_EDGE + i, ANGLE_Y(target_hist[start]), YELLOW) ;
            // Top plot: arm angle, white
            drawPixel(LEFT_EDGE + i, ANGLE_Y(angle_hist[start]), WHITE) ;
            // Bottom plot: low-passed motor command, green
            drawPixel(LEFT_EDGE + i, MOTOR_Y(motor_hist[start]), GREEN) ;
            // ################### END AI-GENERATED CODE ###################
            start = ((start+1)==PLOT_WIDTH) ? 0 : (start+1) ;
        }
    }

    PT_END(pt) ;
}

// ################## BEGIN AI-GENERATED CODE ##################
// === button demo sequence ===
#define BUTTON_PIN 11      // GPIO 11 (physical pin 15) to GND when pressed

// Turn the controller on at a new target. From off, it's a fresh start:
// I starts at 0 and the aim slides up from where the arm is now
void pid_go(float new_target) {
    target = new_target ;
    if (!pid_on) {
        i_term = 0.0f ;
        setpoint = angle ;
        starting = 1 ;
    }
    pid_on = 1 ;
}

// Controller off, motor off
void pid_stop() {
    pid_on = 0 ;
    motor_cmd = 0 ;
}

// Button thread: reads the button every 10 ms. The reading has to stay the
// same 3 times in a row (30 ms) before we believe it: a button's contacts
// bounce for a few ms when pressed (debouncing). Like a doorbell that only
// counts a ring if you hold it, not a brush past it.
static PT_THREAD (protothread_button(struct pt *pt))
{
    PT_BEGIN(pt) ;
    static int same = 0 ;
    static int last_raw = 0 ;
    static uint32_t seq_start = 0 ;
    while(1) {
        PT_YIELD_usec(10000) ;
        // Pressed connects the pin to GND: reads 0
        int raw = !gpio_get(BUTTON_PIN) ;
        if (raw == last_raw) same++ ;
        else same = 0 ;
        last_raw = raw ;
        if (same == 3) {
            if (raw && !button_held) {
                // Pressed: motor off, arm hangs, sequence cancelled
                button_held = 1 ;
                seq_running = 0 ;
                pid_stop() ;
            }
            else if (!raw && button_held) {
                // Released: start the sequence at level
                button_held = 0 ;
                seq_start = time_us_32() ;
                seq_running = 1 ;
                pid_go(0.0f) ;
            }
        }
        // Held: keep the motor off, whatever else asked for
        if (button_held) pid_stop() ;
        // The sequence: level, +30 at 5 s, -30 at 10 s, level at 15 s
        if (seq_running) {
            seq_time = (time_us_32() - seq_start) / 1000000.0f ;
            if (seq_time >= 15.0f) { target = 0.0f ; seq_running = 0 ; }
            else if (seq_time >= 10.0f) target = -30.0f ;
            else if (seq_time >= 5.0f) target = 30.0f ;
            else target = 0.0f ;
        }
    }
    PT_END(pt) ;
}
// ################### END AI-GENERATED CODE ###################

// User input thread. User can change draw speed
static PT_THREAD (protothread_serial(struct pt *pt))
{
    PT_BEGIN(pt) ;
    static char classifier ;
    static int test_in ;
    static float float_in ;
    while(1) {
        // ---- BEGIN GROUP-MEMBER CODE (no AI) ----
        sprintf(pt_serial_out_buffer, "input a command:\r\n");
        // ---- END GROUP-MEMBER CODE ----
        serial_write ;
        // spawn a thread to do the non-blocking serial read
        serial_read ;
        // convert input string to number
        sscanf(pt_serial_in_buffer,"%c", &classifier) ;

        // num_independents = test_in ;
        if (classifier=='t') {
            // ---- BEGIN GROUP-MEMBER CODE (no AI) ----
            sprintf(pt_serial_out_buffer, "timestep:\r\n");
            // ---- END GROUP-MEMBER CODE ----
            serial_write ;
            serial_read ;
            // convert input string to number
            sscanf(pt_serial_in_buffer,"%d", &test_in) ;
            if (test_in > 0) {
                threshold = test_in ;
            }
        }
        // ################## BEGIN AI-GENERATED CODE ##################
        // m: set the motor power directly (open loop), 0-6000
        else if (classifier=='m') {
            sprintf(pt_serial_out_buffer, "motor (0-6000):\r\n");
            serial_write ;
            serial_read ;
            sscanf(pt_serial_in_buffer,"%d", &test_in) ;
            if (test_in >= 0 && test_in <= WRAPVAL) {
                pid_on = 0 ;
                motor_cmd = test_in ;
            }
        }
        // a: set the target angle (degrees) and switch the controller on
        else if (classifier=='a') {
            sprintf(pt_serial_out_buffer, "target angle (deg):\r\n");
            serial_write ;
            serial_read ;
            if (sscanf(pt_serial_in_buffer,"%f", &float_in) == 1) {
                seq_running = 0 ;           // typing a target ends the sequence
                pid_go(float_in) ;
            }
        }
        // p, i, d: set a gain. It takes effect on the next sample
        else if (classifier=='p' || classifier=='i' || classifier=='d') {
            sprintf(pt_serial_out_buffer, "K%c:\r\n", classifier);
            serial_write ;
            serial_read ;
            if (sscanf(pt_serial_in_buffer,"%f", &float_in) == 1) {
                if (classifier=='p') Kp = float_in ;
                if (classifier=='i') Ki = float_in ;
                if (classifier=='d') Kd = float_in ;
            }
        }
        // x: set the controller's motor cap (0-6000)
        else if (classifier=='x') {
            sprintf(pt_serial_out_buffer, "motor cap (0-6000):\r\n");
            serial_write ;
            serial_read ;
            sscanf(pt_serial_in_buffer,"%d", &test_in) ;
            if (test_in >= 0 && test_in <= WRAPVAL) motor_cap = test_in ;
        }
        // f: set the feedforward gain (0 = off: plain PID)
        else if (classifier=='f') {
            sprintf(pt_serial_out_buffer, "feedforward (0 = off):\r\n");
            serial_write ;
            serial_read ;
            if (sscanf(pt_serial_in_buffer,"%f", &float_in) == 1 && float_in >= 0.0f)
                ff_gain = float_in ;
        }
        // s: stop. Controller off, motor off, sequence cancelled
        else if (classifier=='s') {
            seq_running = 0 ;
            pid_stop() ;
        }
        // ################### END AI-GENERATED CODE ###################
    }
    PT_END(pt) ;
}

// Entry point for core 1
void core1_entry() {
    gpio_init(15) ;
    gpio_set_dir(15, GPIO_OUT) ;
    gpio_put(15, 0) ;
    pt_add_thread(protothread_draw) ;
    pt_schedule_start ;
}

int main() {

    // Overclock
    set_sys_clock_khz(150000, true) ;

    // Initialize stdio
    stdio_init_all();

    // Initialize VGA
    initVGA() ;

    ////////////////////////////////////////////////////////////////////////
    ///////////////////////// I2C CONFIGURATION ////////////////////////////
    // ---- BEGIN GROUP-MEMBER CODE (no AI) ----
    // Power-cycle the IMU so it always starts fresh, even if the Pico
    // reset in the middle of a read
    gpio_init(IMU_POWER_PIN) ;
    gpio_set_dir(IMU_POWER_PIN, GPIO_OUT) ;
    gpio_set_drive_strength(IMU_POWER_PIN, GPIO_DRIVE_STRENGTH_12MA) ;
    // Hold SDA and SCL low while it's off, or it can stay half-powered through them
    gpio_init(SDA_PIN) ; gpio_set_dir(SDA_PIN, GPIO_OUT) ; gpio_put(SDA_PIN, 0) ;
    gpio_init(SCL_PIN) ; gpio_set_dir(SCL_PIN, GPIO_OUT) ; gpio_put(SCL_PIN, 0) ;
    gpio_put(IMU_POWER_PIN, 0) ;   // IMU off
    sleep_ms(500) ;
    gpio_put(IMU_POWER_PIN, 1) ;   // IMU on
    sleep_ms(100) ;                // give it time to start up
    // ---- END GROUP-MEMBER CODE ----

    // ################## BEGIN AI-GENERATED CODE ##################
    // If the Pico restarted in the middle of reading the IMU, the IMU can be
    // left holding SDA low and the first I2C write would wait forever.
    // Clocking SCL 9 times lets it finish and let go of the bus.
    gpio_init(SDA_PIN) ;
    gpio_set_dir(SDA_PIN, GPIO_IN) ;
    gpio_pull_up(SDA_PIN) ;
    gpio_init(SCL_PIN) ;
    gpio_set_dir(SCL_PIN, GPIO_OUT) ;
    for (int i = 0; i < 9; i++) {
        gpio_put(SCL_PIN, 0) ; sleep_us(5) ;
        gpio_put(SCL_PIN, 1) ; sleep_us(5) ;
    }
    // ################### END AI-GENERATED CODE ###################
    i2c_init(I2C_CHAN, I2C_BAUD_RATE) ;
    gpio_set_function(SDA_PIN, GPIO_FUNC_I2C) ;
    gpio_set_function(SCL_PIN, GPIO_FUNC_I2C) ;

    // MPU6050 initialization
    mpu6050_reset();
    mpu6050_read_raw(acceleration, gyro);

    ////////////////////////////////////////////////////////////////////////
    ///////////////////////// PWM CONFIGURATION ////////////////////////////
    ////////////////////////////////////////////////////////////////////////
    // Tell GPIO's 4,5 that they allocated to the PWM
    gpio_set_function(5, GPIO_FUNC_PWM);
    gpio_set_function(4, GPIO_FUNC_PWM);

    // Find out which PWM slice is connected to GPIO 5 (it's slice 2, same for 4)
    slice_num = pwm_gpio_to_slice_num(5);

    // Mask our slice's IRQ output into the PWM block's single interrupt line,
    // and register our interrupt handler
    pwm_clear_irq(slice_num);
    pwm_set_irq_enabled(slice_num, true);
    irq_set_exclusive_handler(PWM_IRQ_WRAP, on_pwm_wrap);
    irq_set_enabled(PWM_IRQ_WRAP, true);

    // This section configures the period of the PWM signals
    pwm_set_wrap(slice_num, WRAPVAL) ;
    pwm_set_clkdiv(slice_num, CLKDIV) ;

    // This sets duty cycle
    pwm_set_chan_level(slice_num, PWM_CHAN_B, 0);
    pwm_set_chan_level(slice_num, PWM_CHAN_A, 0);

    // Start the channel
    pwm_set_mask_enabled((1u << slice_num));

    ////////////////////////////////////////////////////////////////////////
    ///////////////////////////// ROCK AND ROLL ////////////////////////////
    ////////////////////////////////////////////////////////////////////////
    // start core 1
    multicore_reset_core1();
    multicore_launch_core1(core1_entry);

    // start core 0
    gpio_init(14) ;
    gpio_set_dir(14, GPIO_OUT) ;
    gpio_put(14, 0) ;
    // ################## BEGIN AI-GENERATED CODE ##################
    // Button: input with the internal pull-up (reads 1 until pressed)
    gpio_init(BUTTON_PIN) ;
    gpio_set_dir(BUTTON_PIN, GPIO_IN) ;
    gpio_pull_up(BUTTON_PIN) ;
    pt_add_thread(protothread_button) ;
    // ################### END AI-GENERATED CODE ###################
    pt_add_thread(protothread_serial) ;
    pt_schedule_start ;

}
```

The one change to the course's mpu6050.c, inside mpu6050_reset() (week3_Helicopter/mpu6050.c):

```c
    // ################## BEGIN AI-GENERATED CODE ##################
    // Sample rate: 1 kHz with the low-pass filter on, so the divider is 0
    uint8_t gyro_rate[] = {0x19, 0b00000000} ;
    i2c_write_blocking(I2C_CHAN, ADDRESS, gyro_rate, 2, false);

    // Low-pass filter inside the IMU: about 44 Hz, 5 ms delay. It takes out
    // motor vibration before we sample it, which would otherwise alias into
    // slow false readings.
    uint8_t dlpf[] = {0x1a, 0b00000011} ;
    i2c_write_blocking(I2C_CHAN, ADDRESS, dlpf, 2, false);
    // ################### END AI-GENERATED CODE ###################
```

mpu6050.h also sets SDA_PIN 12 and SCL_PIN 13 (the teammate's change) and I2C_BAUD_RATE 400000.

## Appendix B: AI prompt log

Counts come from the saved Claude Code session transcripts and from git, counting code files only (.c, .h, .py, CMakeLists.txt) and leaving out the course's VGA and protothreads files. "Words" counts the words we typed and the words Claude wrote in its replies, not code or tool output. "Edits suggested" counts Claude's edits to our code files; "accepted" is what we committed. Edits that were not committed were tried on the bench and dropped.

| Session (UTC) | What we asked for | Prompts | Words (us / Claude) | Edits suggested | Accepted: commits, lines +/− |
| --- | --- | --- | --- | --- | --- |
| 3. 4 Nov 18:07 – 5 Nov 00:02 | Check the motor board with a meter; fly and tune the week 3 code; find why the same command gives different angles; fix the +30° overshoot; "tune and test more till it's perfect"; commit and merge; which parts were AI-written | 111 | 5,850 / 25,743 | 45 | 4098528, 13f3b9a, 6562879: +77 / −46. Rejected: a no-lift stop, reverted after one test |
| 2. 23 Oct 21:38 – 30 Oct 17:58 | Fix the upward overshoot (ramp, integral band, feedforward trials); find why the fan runs with the motor off; IRF520 set-up; write the week 3 button sequence | 44 | 2,582 / 15,822 | 26 | 5814315, c7480e7: +366 / −63. Rejected: target ramp, integral band |
| 1. 23 Oct 17:40 – 24 Oct 01:46 | A step-by-step guide to Lab 3; week 1 and 2 code from the demos; IMU axis calibration; hover-test tool; why the arm won't rise; PID tuning runs and tools; cap the motor | 88 | 2,193 / 22,711 | 30 | b9e7e6f, 7260bc9, 34c5247, 93ee0a6, 35c6add, df25f1a, f9b2515: +759 / −42 (555 of the + lines are the hover-test tool) |

Table 13. Claude Code sessions that produced code in our submission, newest first. Session 3 also covered modelling the rig in a CAD tool, and its counts include that conversation. Two short sessions on 23 Oct (13 prompts in all) only built a study guide and wrote no submitted code. The teammate's "Week 2 checkoff" commit (d92fcad, +24 / −8: IMU power-cycle, I²C on GPIO 12/13, serial prompt line endings) has no AI co-author. The report text was drafted with Claude in a later session (see Use of AI).