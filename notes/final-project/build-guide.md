# Mini-Sat with a face: parts and assembly

Written 1 Nov 2026 from `proposal.md` (pins, parts) and `pet-spec.md` (OLED
face, wake-up self-test). Nothing here has been built or measured yet. Prices
are estimates to check against vendors; values marked `___` come from the
bench.

## 1. Parts

### Satellite (the part that spins, with the face)

| Part | Type | Qty | Have / buy | ~USD |
| --- | --- | --- | --- | --- |
| Microcontroller | Raspberry Pi Pico 2 W | 1 | Lab or buy | 0–7 |
| Face screen | SSD1306 OLED, 0.96", 128×64, **I2C, 4-pin** (address 0x3C) | 1 | Buy | 5–8 |
| Gyro/IMU | MPU6050 breakout | 1 | Lab | 0 |
| Power sensors | INA219 breakout | 3 | Buy | 15–20 |
| DAC | MCP4822 (DIP) | 1 | Lab | 0 |
| Panel loads | Logic-level N-MOSFET, e.g. IRLZ44N | 2 | Lab | 0–4 |
| Load resistors | Power resistor, 2 W, about 10–20 Ω (pick from the panel's label) | 2 | Lab | 0–4 |
| Gate resistors | 100 Ω and 100 kΩ, ¼ W | 2 each | Lab | 0 |
| Solar panels | Mini panel, 5–6 V, about 1 W | 2 | Buy | 10–15 |
| Motor driver | TB6612FNG breakout | 1 | Buy | 5–8 |
| Reaction wheel motor | Small brushed DC motor, 6 V | 1 | Lab or buy | 0–10 |
| Flywheel | Metal disc, or 3D-printed wheel with brass weights near the rim | 1 | Make | 0–5 |
| Motor caps | 100 nF ceramic (across motor) + 220–470 µF electrolytic (on VM) | 1 each | Lab | 0 |
| Battery | Small USB power bank (one without auto-shutoff at low current, if possible) | 1 | Buy | 10–15 |
| USB breakout | USB-A male plug breakout, so the battery's 5 V can go through an INA219 | 1 | Buy | 2–4 |
| Buzzer (optional, "voice") | Passive piezo + 100 Ω | 1 | Lab | 0–1 |
| Board | Small breadboard first, then a protoboard | 1 | Lab | 0 |

### Mechanics (turntable)

| Part | Type | Qty | ~USD |
| --- | --- | --- | --- |
| Bearing | 608 skateboard bearing (8 mm hole) | 1–2 | 3–5 |
| Shaft | 8 mm rod, ~5–8 cm; aluminium or plastic is better than steel near the magnet | 1 | 2–5 |
| Platform | Round plate, ~15–20 cm, plywood / acrylic / 3D print | 1 | 0–5 |
| Base | Wood block or 3D print that holds the bearing, with room underneath for the AS5600 | 1 | 0–5 |
| Wheel guard | Clear plastic cup or ring around the flywheel (safety) | 1 | 0 |
| Fixings | M3 standoffs, screws, hot glue, zip ties, double-sided foam tape | — | lab |

### Test stand (fixed base, under the turntable)

| Part | Type | Qty | ~USD |
| --- | --- | --- | --- |
| Microcontroller | Raspberry Pi Pico 2 | 1 | 0 |
| Angle sensor | AS5600 breakout + **diametric** magnet (usually comes with it) | 1 | 5–8 |
| CAN transceiver | SN65HVD230 breakout (3.3 V) | 1 | 3–5 |
| Lamp switch | Logic-level N-MOSFET (IRLZ44N) + 100 Ω + 100 kΩ | 1 | 0 |
| "Sun" | 12 V halogen bulb + heat-safe socket + 12 V supply | 1 | 10–15 |

### Ground station

| Part | Type | Qty | ~USD |
| --- | --- | --- | --- |
| Microcontroller | Raspberry Pi Pico 2 W | 1 | 0–7 |
| VGA | 4760 VGA adapter board + monitor (from Lab 2) | 1 | 0 |
| Knob | Bourns PEC11 with push switch (from Lab 2) | 1 | 0 |
| CAN transceiver | SN65HVD230 breakout | 1 | 3–5 |
| CAN cable | Twisted pair of wires; 120 Ω at each end (many breakouts already have it) | 1 | 0 |

**Rough total to buy:** about $75–155 (proposal's $65–140 plus OLED, USB
breakout, guard). The face itself adds only about $5–8.

## 2. Satellite wiring

Plain words: the Pico is the brain; everything that "talks" (gyro, power
sensors, face) shares a two-wire phone line called I2C. The face gets its own
line so drawing pictures never makes the gyro wait.

| Signal | Pico 2 W pin | Goes to |
| --- | --- | --- |
| I2C0 SDA / SCL | GP8 (pin 11) / GP9 (pin 12) | MPU6050, INA219 A, B, supply (all in parallel) |
| **I2C1 SDA / SCL** | **GP14 (pin 19) / GP15 (pin 20)** | **SSD1306 OLED face** |
| SPI0 CS / SCK / SDI | GP5 (pin 7) / GP6 (pin 9) / GP7 (pin 10) | MCP4822 CS / SCK / SDI; LDAC → GND |
| PWMA | GP10 (pin 14) | TB6612FNG PWMA |
| AIN1 / AIN2 | GP11 (pin 15) / GP12 (pin 16) | TB6612FNG AIN1 / AIN2 |
| STBY | GP13 (pin 17) | TB6612FNG STBY (low = wheel off) |
| Buzzer (optional) | GP16 (pin 21) | 100 Ω → piezo → GND |
| 3.3 V out | 3V3 (pin 36) | VCC of OLED, MPU6050, INA219s, MCP4822, TB6612 VCC |
| 5 V in | VSYS (pin 39) | From INA219 "supply" VIN− (see power below) |
| Ground | any GND (pin 38) | Every GND, panel −, battery − |

**INA219 addresses.** All three come set to 0x40. Leave A alone (0x40), bridge
the A0 solder pad on B (0x41), bridge A1 on the supply one (0x44). Label them.

**Power path.** Battery → USB plug breakout → 5 V → INA219 supply VIN+ → VIN−
→ a 5 V rail that feeds Pico VSYS and TB6612 VM. Battery GND → common GND.
Don't also plug a USB cable into the Pico while the battery is connected
(two 5 V sources fighting); unplug the battery when flashing.

**Motor.** TB6612 AO1 / AO2 → motor. 100 nF across the motor's tabs, 220–470 µF
across VM–GND close to the driver (the motor makes electrical noise that can
reset the Pico or garble I2C).

**Each panel load (×2).** Panel + → INA219 VIN+ → VIN− → MOSFET drain;
MOSFET source → power resistor → GND; panel − → GND. DAC output (A for panel
A, B for panel B) → 100 Ω → gate, and 100 kΩ from gate to GND so the load is
off at power-up. Plain words: the DAC turns a "tap" (the MOSFET) to choose
how hard each panel has to work; the INA219 reads how much it gives.

**OLED.** 4 pins: GND, VCC (3.3 V), SCL → GP15, SDA → GP14. Pin order differs
between sellers (some start with VCC, some with GND): read the labels on the
board, not a picture.

## 3. Assembly order

Build in stages and test each one before the next, like the labs. If a stage
fails, you know it's the last thing you added.

**Stage 1. Week-1 bench checks (breadboard, no turntable).**
1. Lamp at ~30 cm, one panel → INA219 → resistor. Is the current big enough
   to measure? `___ mA`.
2. DAC → MOSFET gate: does turning the DAC up let the panel current change
   all the way? (Checks the logic-level MOSFET.)
3. Two Pico 2 W boards talk over WiFi; CAN demo runs on the RP2350.

**Stage 2. The face, first.** Pico 2 W + OLED on I2C1. Draw one face, then
cycle through a few moods. Cheap, fun, and later it shows you what the code
is doing without a laptop.

**Stage 3. The I2C sensors.** Add the MPU6050 and the three INA219s on I2C0.
Write a quick scan that lists who answers: expect 0x40, 0x41, 0x44, 0x68.
This is also step 1–2 of the wake-up self-test, so the code is reused.

**Stage 4. The reaction wheel on the bench.** TB6612 + motor + flywheel + caps,
powered from the battery through the supply INA219. Spin it slowly both ways.
Mark which direction you call "+" and write it down; the self-test's wiggle
step checks it later.

**Stage 5. Mechanics.**
1. Press the bearing into the base (snug fit or glue around the outside only,
   never into the balls).
2. Shaft through the bearing; platform fixed on top, square to the shaft.
3. Glue the diametric magnet centred on the **bottom end** of the shaft.
   Mount the AS5600 underneath, centred, 2–3 mm below the magnet.
4. Spin the empty platform by hand: it should coast for several seconds.

**Stage 6. Load the platform.** The rule is: *keep it balanced and keep the
wheel's axis vertical.*
- **Motor + flywheel** in the centre, axis straight up (parallel to the
  shaft), inside its guard. Plain words: spinning the wheel one way pushes the
  platform the other way, like turning on an office chair by swinging your arm.
- **Battery** (the heaviest thing) centred, low down, held with velcro so it
  can come off to charge.
- **Panels** in a V at the front, each tilted 30–45° away from straight ahead,
  mirror images of each other.
- **OLED face** at the front, in the notch of the V, tilted up a little. It
  faces the same way as the panels, so when it turns to the lamp (or to your
  flashlight in "follow me") it's looking at you.
- Pico, breadboard/protoboard on the back to balance the panels. Keep wires
  short and zip-tied; nothing may touch the flywheel.
- Spin by hand again. If it always stops at the same spot, it's lopsided:
  move the battery or add a small counterweight.

**Stage 7. Test stand.** Pico 2 + AS5600 (already under the shaft) + CAN
transceiver + lamp MOSFET on GP15. The lamp has its own 12 V supply; tie its
ground to the test stand's ground. Keep the hot bulb away from wires.

**Stage 8. Ground station.** Pico 2 W + VGA adapter + PEC11 (Lab 2 wiring) +
CAN transceiver. Twisted pair to the test stand, 120 Ω at each end.

**Stage 9. Wake-up self-test on the real satellite.** Power on and watch the
face: eyes open (IMU OK) → tummy check (power sensors) → wiggle (wheel OK and
the right way) → squint (panels) → hello (WiFi). Then plant one fault at a time
**with the power off** (unplug IMU, swap motor wires, cover a panel, lamp off)
and check the right code and face come up (T20).

## 4. Things to watch out for

- Some power banks switch off when the current is small. If the satellite
  dies after ~30 s with the wheel stopped, that's why: pick another bank.
- A steel shaft or screws right next to the magnet can bend its field and
  make the angle wrong. Use aluminium/plastic at the magnet end.
- Four I2C breakouts each bring their own pull-up resistors. Usually fine; if
  readings fail at 400 kHz, drop to 100 kHz first.
- Never put fingers near a spinning flywheel; keep the guard on and STBY low
  in SAFE mode.
