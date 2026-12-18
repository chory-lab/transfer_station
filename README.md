[comment]: <> (Author: Benjamin Pyatski)
[comment]: <> (Company: Chory Lab)


<h1>Introduction</h1>
This repository holds the code (and previously used test code) for the functioning of the transfer system, or just the step motor rail. There are two parts to this README detailing the software components, and the hardware components of the transfer station system.

<h2>SD Card Setup</h2>

This branch publishes a complete, CI-audited Raspberry Pi OS image with the
application, Redis, frozen Python environment, systemd service and isolated
network configuration already installed. The flashers verify its SHA-256.

<h3>Windows</h3>

Insert the SD card, then paste into an <b>Administrator</b> PowerShell:

```powershell
irm https://raw.githubusercontent.com/chory-lab/transfer_station/main/pi-image/bootstrap.ps1 | iex
```

To select a physical disk number explicitly, download the script first:

```powershell
irm https://raw.githubusercontent.com/chory-lab/transfer_station/main/pi-image/bootstrap.ps1 -OutFile bootstrap.ps1
.\bootstrap.ps1 -DiskNumber 3
```

The media can be blank. Requires
<a href="https://www.raspberrypi.com/software/">Raspberry Pi Imager</a> to be
installed; Imager writes and verifies the complete prebuilt image.

<h3>macOS / Linux</h3>

Insert a removable SD card or USB drive and run:

```bash
curl -fsSL https://raw.githubusercontent.com/chory-lab/transfer_station/main/pi-image/bootstrap.sh | sudo bash
```

On macOS, install
<a href="https://www.raspberrypi.com/software/">Raspberry Pi Imager</a> first;
the script uses it to write and verify the selected external disk. Linux uses
the standard <code>lsblk</code>, <code>xz</code>, and <code>dd</code> tools.

<h3>Then: wire up the controller PC</h3>

The script asks which removable device to erase, downloads the audited sdm
image, verifies its checksum, and writes it. <b>No internet is needed on the
Pi.</b>

The Pi is reachable only over a private wired link, and <b>nothing on that
link hands out addresses</b>, so the controller PC's wired adapter must be
given a static address. Connect an Ethernet cable between the PC and the Pi,
then give the PC's wired adapter any address in <code>192.168.10.0/24</code>
except <code>192.168.10.1</code> (the Pi itself) &mdash; the convention is
<code>192.168.10.2</code> &mdash; with <b>no gateway and no DNS</b>. Leave
the PC's Wi-Fi or other adapters alone so it keeps its own internet.

Windows (Administrator PowerShell; replace <code>Ethernet</code> with the
wired adapter name shown by <code>Get-NetAdapter</code>):

```powershell
New-NetIPAddress -InterfaceAlias Ethernet -IPAddress 192.168.10.2 -PrefixLength 24
```

macOS (replace <code>en5</code> with the wired interface from
<code>networksetup -listallhardwareports</code>):

```bash
sudo ifconfig en5 192.168.10.2/24
```

Linux (replace <code>eth0</code> with the wired interface from
<code>ip -br link</code>):

```bash
sudo ip addr add 192.168.10.2/24 dev eth0
```

The Pi then comes up at:

```
http://192.168.10.1:5000        ssh chorylab@192.168.10.1
```

This branch currently uses the image build credential. Until the
<code>PI_PASSWORD</code> repository secret is configured and a new image is
published, the password is <code>changeme</code>. Change it after login.

<h3>Updating a running Pi</h3>

To install new code on a Pi that is already set up, without re-flashing it,
pull the repo on the controller PC wired to the Pi and run, from the top of
the repo:

```powershell
git pull
.\pi-image\update-pi.ps1
```

On macOS or Linux, run <code>bash pi-image/update-pi.sh</code> instead. Enter
the Pi password when asked (up to three times: upload, login, and
<code>sudo</code> to restart the server). The script backs up the code on the
Pi, installs the new code and restarts the server. If the server does not come
back up, it puts the old code back. Updates that change Python dependencies
need a new image instead; the script says so. See
<a href="pi-image/README.md#updating-a-running-pi">pi-image/README.md</a>.

<blockquote>
The image targets a Pi 4 Model B and works from SD or USB mass storage when
the Pi EEPROM permits USB boot. Do not apply Raspberry Pi Imager OS
customisation: the image is already configured. See
<a href="pi-image/README.md">pi-image/README.md</a> for internals and limits.
</blockquote>

<h2>Software</h2>
This section details the usage of the code.

<h3>api_step_motor.py</h3>
The system is setup in such a way where the majority of the fucntional code is in api_step_motor, which creates a UI through flask (and handles subsequent interactions with said UI) that the user can input commands to. 

A move is a form POST to `/`. Every field is optional:

| Field | Meaning | Default |
|---|---|---|
| `step_mode` | `Full`, `Half`, `1/4`, `1/8` or `1/16` (200, 400, 800, 1600 or 3200 steps per revolution). The other counts and delays are in steps of this mode. | `1/8` (`DEFAULT_STEP_MODE`) |
| `direction` | `True` clockwise (right, Hamilton end), `False` counter-clockwise (left, incubator end) | `True` |
| `step_num` | Steps to take; Go Left / Go Right use it as the most they may take before giving up | 190 revolutions |
| `step_delay` | Seconds for each half of a pulse, so one step takes `2 * step_delay` | 5 rev/s |
| `ramp_steps` | Steps to accelerate over at the start, and decelerate over at the end | 0 (no ramp) |
| `start_delay` | `step_delay` at the start and end of a ramp | 0.125 rev/s |

Moves report `{"result": ..., "steps": N, "step_mode": ...}`, with `steps` in the requested mode. For example, one revolution at the default 5 rev/s in 1/8 steps, and one at 1 rev/s in half-steps:

```
curl -X POST http://192.168.10.1:5000/ --data-urlencode "run_motor=Run Motor" -d "direction=True&step_num=1600"
curl -X POST http://192.168.10.1:5000/ --data-urlencode "run_motor=Run Motor" -d "direction=True&step_mode=Half&step_num=400&step_delay=0.00125"
```

The A4988 sets the mode from MS1-MS3, so those must be wired (see Hardware); unwired, it full-steps whatever is asked, and every move doubles.

<h3>A4988.py</h3>
In order for the stepper motor to connect to the Raspberry Pi 4 it is necessary to utilize a A4988 controller, and the python file of the same name holds all the function definitions utilized in api_step_motor.py and the microswitches, and handles the connection between the Raspberry Pi 4 and the stepper motor on the rail.

<h3>FLow Chart</h3>

![image](https://github.com/chory-lab/transfer_station/assets/69654071/d1da2de6-53cc-47c6-a860-9d3476c1888c)

<h2>Manual Setup (alternative to flashing)</h2>

<h3>Installation</h3>

* Install flask (make sure it is ver 2.2.2 or newer otherwise --app feature won't work, check this by running flask --version):
  
    ```pip install --upgrade Flask ```

* Install reddis:

    ```pip install redis```

* Install flask_caching:
  
    ```pip install flask_caching```

<h3>Setup (Skip if setup already running)</h3>
The first step is to get start the flask and redis server, the redis server handling multiple calls at the same time to allow asynchronous running of the code. 
<br><br>

1. Activate the Virtual Environment
    - Navigate to the location of the virtual environment:
    
      ```cd /home/git/transfer_station```
    - Activate the virtual environment:
    
      ```source foobar/bin/activate```
    
2. In another terminal, start the redis server:
   
    ```redis-server```  

4. Run the code through flask (on the previously setup virtual environment) and open the outputted link (first one is for the local machine, second is for a different machine on the same wifi):

    ```flask --app api_step_motor run --host=0.0.0.0```

<h2>Hardware</h2>
The hardware can be categorized into two parts, the actual circuitry required to run the transfer station, and then the physical components that actually make up the parts of the transfer station itself. 

<h3>Transfer Station Circuitry</h3>
The transfer station consists of a step motor rail connected through a motor driver (A4988 Stepper Motor Driver) to a computer (Raspberry Pi Zero 2 W) on which the code is running. The wiring diagram can be seen below:

![image](https://github.com/chory-lab/transfer_station/assets/69654071/a2e29e91-b305-4fbc-8b5c-8c84075bc933)

<h4>A4988 Stepper Motor Driver</h4>

![image](https://github.com/chory-lab/transfer_station/assets/69654071/13c0050c-7d20-4bd9-b880-a7aa17810c33)

Pin Index:
  - ENA -> Enable pin. When low A4988 is enabled, when high A4988 is disabled
  - RES -> Reset pin
  - SLP -> Sleep pin (connected to RES so SLP triggers code RES)
  - STP -> Step. Reads how many steps requested for the step motor to take
  - DIR -> Direction.
  - VMT -> Energy supply to power step motor
  - GND -> Ground
  - 2B, 2A, 1A, 1B -> Control for Bipolar Step Motor (Power, Step, Direction)
  - VDD -> Power for A4988

<h4>Raspberry Pi Zero 2 W</h4>

![image](https://github.com/chory-lab/transfer_station/assets/69654071/397a1f29-71f6-4400-840c-6d2acba378ad)

![image](https://github.com/chory-lab/transfer_station/assets/69654071/97159fb8-87ad-45c7-b7d0-eb24ef14be5d)

Pin Index:
  - 2 -> 5V Power to supply A4988
  - 6 -> Ground
  - 15 -> GPIO22, programmable pin
  - 16 -> GPIO23, programmable pin
  - 18 -> GPIO24, programmable pin
  - 19 -> GPIO10, to MS3 on the A4988
  - 21 -> GPIO9, to MS2 on the A4988
  - 23 -> GPIO11, to MS1 on the A4988

Any GPIO can be used as they are all programmable

<h4>Alternative driver: DM542</h4>

The A4988 can be swapped for a DM542 (or DM542T) without changing any code. The DM542 runs cooler, handles more current, and accepts a higher motor voltage. It is configured differently: the current and step resolution are set with DIP switches instead of a Vref potentiometer and the MS1-MS3 pins.

**Power everything down before touching any wiring:** switch off the motor supply *and* shut down the Pi (`sudo poweroff`). During bring-up the driver latched a fault (red LED) whenever wiring was changed with the Pi still running. Never connect or disconnect the motor while the driver is powered.

**Motor supply.** 24 V DC (anything from about 20 V to 36 V works), rated at least 2 A. The DM542 will not run from a 12 V supply. Supply + goes to DM542 `+Vdc`, and supply - goes to DM542 `GND`. Check the polarity twice: most DM542s have no reverse-polarity protection.

**Wire gauge.** Use 18-22 AWG wire into the screw terminals for the motor and power leads. **Do not use Dupont jumpers there.** They are 26-28 AWG with crimps rated around 1 A, so they overheat at stepper currents. Dupont jumpers are fine for the Pi signal wires, which carry about 8 mA.

**Pi to DM542 signals.** Wire the Pi directly to the driver's inputs. The DM542 takes no logic power from the Pi: it powers its own logic from `+Vdc`, so nothing connects to the Pi's 5 V or 3.3 V pins. Leave pins 19, 21 and 23 (the A4988's old MS1-MS3 pins) unconnected.

| Signal | Pi pin (+ side) | Pi pin (- side, GND) | DM542 |
|---|---|---|---|
| Step | 16 (GPIO23) | 14 | PUL+ / PUL- |
| Direction | 15 (GPIO22) | 20 | DIR+ / DIR- |
| Enable | 18 (GPIO24) | 9 | ENA+ / ENA- |

The signal-side `-` terminals go only to the **Pi's** GND. Never connect them to the motor supply's GND: the driver's optocouplers keep the two sides isolated.

The enable polarity matches the A4988: GPIO24 low enables the driver and high disables it, so `api_step_motor.py` works unchanged. If the motor is locked at idle and free during moves, ENA is inverted. Disconnect ENA+ to leave the driver permanently enabled.

The Pi's 3.3 V signal only just meets the DM542's input current (about 7.8 mA against a 7-16 mA spec). Direct wiring usually works at this project's slow step rate. If the driver misses steps, put a 74AHCT125 buffer (powered from the Pi's 5 V) between the Pi and PUL+/DIR+/ENA+.

**Motor.** Connect one coil pair to A+/A- and the other to B+/B-. Wire colours are not standardised; black/green plus red/blue is the most common scheme. To find a pair without a multimeter, bridge two leads together and turn the shaft by hand. If it suddenly feels stiff, those two leads are a coil. If the motor runs the wrong way, swap A+ and A-.

**DIP switches.** Use the table printed on the driver, because clones differ. **First check which direction the switch block marks as ON.** On the unit used here ON was the opposite of what it looked like. Getting it backwards inverts every setting: the motor ran at about 2.7 A instead of 1.04 A, at about 25,000 pulses/rev instead of 400, and ground, crawled and overheated.

| Switches | Setting | Why |
|---|---|---|
| SW1-SW3 | 1.04 A RMS / 1.46 A peak (Leadshine table: SW1 OFF, SW2 ON, SW3 ON) | Plenty for a 100 g load on a 1.5 A NEMA 17; 1.36 A RMS is the maximum for that motor |
| SW4 | Half current at standstill | Keeps the motor and wiring cool while idle |
| SW5-SW8 | 1600 pulses/rev | Matches the server's default `step_mode` (1/8), so requests that leave it out, including Go Left / Go Right, move the right distance at the right speed |

The driver only reads the switches at power-up, so cycle its power after changing them. The DM542 ignores the MS pins, so a request's `step_mode` only moves correctly when it matches the DIP setting: at 1600 pulses/rev, use `1/8` or leave it out. If you choose a different pulses/rev, set `DEFAULT_STEP_MODE` in `api_step_motor.py` to match: `Half` for 400, `1/4` for 800, `1/16` for 3200.

**Bring-up.**
1. Boot the Pi with the motor supply off, then switch the motor supply on. The green LED should light and the red one should stay off.
2. Run one revolution, with the carriage away from either end:
   ```
   curl -X POST http://192.168.10.1:5000/ --data-urlencode "run_motor=Run Motor" -d "direction=True&step_num=1600"
   ```
   You should see one smooth turn in about 0.2 s and about 2.5 mm of travel.
3. Afterwards, the shaft should turn freely by hand, because the driver is disabled between moves.
4. Check that Go Left and Go Right move the way their labels say.
5. Mark the carriage position, run `step_num=16000` (10 revolutions) out and back 20-50 times, and confirm it returns to the mark.

| Symptom | Likely cause |
|---|---|
| Red LED | Short at the motor terminals, current set too high, or DIP switches read upside down. To isolate it, power up with only the supply connected (it should be solid green), then add the Pi wires, then the motor. |
| Very slow, grinding, motor hot | DIP switches inverted (see above) |
| Buzzes or wobbles in place | Coil pairs mixed up, or a lead not making contact |
| Moves, but drifts from the mark over repeated moves | Missed pulses from the 3.3 V signal; add the buffer |

<h4>Step Mode and Speed</h4>

Moves run in 1/8 steps at 5 motor revolutions per second (a step delay of
0.0000625 s) unless the web page or request says otherwise. A full trip takes
about 157,000 steps and 20 s. The Pi picks the step mode through MS1, MS2 and
MS3; if one of those wires is loose, the motor takes a different step size from
the one requested, which changes the step count and can make it run roughly.

<h4>Limit Switches</h4>

A microswitch at each end of the rail tells the Pi when the cart has arrived.
The cart can lose steps, so step counting alone cannot place it; Go Left and
Go Right now drive until the switch at that end is pressed.

| Switch | Rail end | Reached by | NC → Pi pin | COM → Pi pin |
|---|---|---|---|---|
| Left | incubator | `go_left` (counter-clockwise) | 7 (GPIO4) | 9 (Ground) |
| Right | Hamilton | `go_right` (clockwise) | 11 (GPIO17) | 14 (Ground) |

All of the Pi's ground pins are connected together, so any free one works;
these are the ones closest to each signal pin. Pin 6 is left for the A4988.
With a DM542, pins 9 and 14 are already taken by its signal grounds, so use
pin 6 for the left switch's COM and pin 25 for the right switch's COM.
Leave each switch's NO terminal unconnected. No resistors are needed: the code
turns on the Pi's internal pull-up resistors.

- **Use NC, not NO.** Wired to NC, the circuit is closed until the striker
  presses the lever, so the pin reads LOW normally and HIGH at the end of
  travel. A broken or unplugged wire also reads HIGH, so a wiring fault stops
  the cart. Wired to NO, a broken wire would look like "not there yet" and the
  cart would drive into the end of the rail.
- **Never connect a switch to 5V.** Pi GPIO pins are 3.3V only. Wired as
  above, there is no external voltage in the switch circuit at all.
- Route the switch wires away from the motor wires, or twist each switch's
  pair together. The code ignores presses shorter than about 3 ms, but if
  false stops persist, solder a 100 nF capacitor across each switch's COM and
  NC terminals.

How the code uses the switches:

- A move stops at the switch in its direction of travel. The switch at the
  other end is ignored, so the cart can always drive away from it.
- `go_left` / `go_right` succeed (HTTP 200, `{"result": "reached_left", "steps": N, "step_mode": "1/8"}`)
  only when the switch confirms arrival. If 190 motor revolutions (about twice
  a full trip) pass without it, the move fails with `short_of_left` /
  `short_of_right` and HTTP 500, and `hamilton_transfer.py` raises
  `TransferStationError` so the run stops before the robot reaches for a
  plate that is not there.
- A move that starts on one switch and stops at the other in under 95.5
  revolutions (a full trip is 98.1) fails with `early_left` / `early_right`.
  The cart is not at the end: look for a loose switch or MS wire. Only moves
  that start on a switch can be checked, so after this error fix the wiring
  before moving again; a retry from mid-rail would not catch it.
- These limits are set near the top of `api_step_motor.py`. Measure a full trip
  and update them if the rail, its screw or a switch mount changes.
- If both switches read pressed at once, it can only be a wiring fault: the
  motor will not move (`switch_fault`).
- `steps` in each response is how far the cart went before its switch
  tripped. If that number creeps up over time, the rail is losing more steps.
- `GET /position` returns `{"moving": ..., "at_left": ..., "at_right": ...}`.

Checking the wiring after installing the switches:

1. With the cart in the middle of the rail, open `http://192.168.10.1:5000/position`.
   Both `at_left` and `at_right` must be `false`. `true` means that switch's
   wire is loose or on NO instead of NC.
2. Press each lever by hand and reload. Only the matching side should turn
   `true`. If the wrong side changes, the two NC wires are swapped.
3. Press Go Left in the web UI and keep a hand on the power. The cart should
   stop when the striker presses the left lever, and the page shows the step
   count. Repeat with Go Right.
4. Check that each lever is not pressed to the end of its travel when the
   cart stops. If it is, move the switch mount slightly away from the cart.

<h3>Transfer Station System</h3>
The system is composed of 4 core components, these consist of the tray, tray platform, step motor rail system, and the mount. All components were printed with PLA plastic, and default 3D printer settings. Screws used were the default ones that come with the Hamilton Star, and the default bolts that came with the incubator mount. 

<h4>Tray</h4>
This is holds the 96 well plate (or equivalent size) when delivering the plate to the incubator, and vice versa.

![image](https://github.com/chory-lab/transfer_station/assets/69654071/5e6d066a-dbb4-403d-9bdd-c4cc44f140a3)

<h4>Tray Platform</h4>
This raises the tray to the needed height for the incubator to be able to reach the plate.

![image](https://github.com/chory-lab/transfer_station/assets/69654071/3565bda2-becf-4eeb-828e-3ba721c507a8)

<h4>Stepper Motor Rail System</h4>
This comprises of a stepper motor, connected to a rail system (screw) that spins moving a cart that is already on the screw.

![image](https://github.com/chory-lab/transfer_station/assets/69654071/2178c803-b7bc-447f-a207-de881839ab26)

<h4>Mount</h4>
This is what the stepper motor rail system is screwed onto connecting/supporting the stepper motor rail system on the incubator.

![image](https://github.com/chory-lab/transfer_station/assets/69654071/8c9b438e-2e05-4f78-83f6-389a6350ffdf)

<h4>Assembly</h4>
The final assembly consists of:

  1. Screw mount onto incubator with M6 x 12mm screws (x2)

  2. Screw stepper motor rail system to the mount with M3 x 12mm screws (x4)
  
  3. Screw tray platform onto cart with M4 x 8mm screws (x4)
  
  4. Slide tray onto pegs on tray platform
  
![image](https://github.com/chory-lab/transfer_station/assets/69654071/2ea4342a-1d0f-4a60-ac54-e75c83075aa1)

![IMG_2489](https://github.com/chory-lab/transfer_station/assets/69654071/6cb466e3-b27b-4c4f-b220-d72cb4b66d85)

<h2>Parts List</h2>
1. 3D Printed Pieces

  - Mount
  
  - Tray

  - Tray Stand
<br>
2. Screws

  - M6 x 12mm (x2) -> Used for screwing mount onto incubator
    - https://www.amazon.com/PZRT-Hexagon-Socket-Countersunk-Stainless/dp/B08DF82569/ref=sr_1_11?crid=4DQCMXP4GQAZ&dib=eyJ2IjoiMSJ9.LIPtxz7Q5zTQQilsP_mo008b4pMHIWmHuQ720JEpOsFdaYlHN8LrANsgnHg5Ysbh8qXjYzT52biXEKR5GlfR4dHKsG4vxE6ysnHjFGUBHmuh0OJ7xeddjvSaguY1JImV6tWXzGDL5JyStOGngBdTygjJK5l7hoKika0_cMVsavOlynd-pgmOmzjRDgW6s3uKuT5VSKeSULYWakfDjJ3cjqC7uYYcQ4o9MtgXsStmpZs.zjiJT6gXKT8KD1W3KD2S6uGaLnkheQmfjYbNg_evdII&dib_tag=se&keywords=the%2Ba2-70%2Bbolt%2B12%2Bx%2B6&qid=1715367034&sprefix=the%2Ba2-70%2Bbolt%2B12%2Bx%2B6%2Caps%2C170&sr=8-11&th=1

  - M4 x 8mm (x4) -> Used for screwing tray platform onto cart
    - https://www.amazon.com/Socket-Screws-Metric-Machine-Threaded/dp/B0969NLFKW/ref=sr_1_1_sspa?crid=TY0NJ6U27D6W&dib=eyJ2IjoiMSJ9.T4FnBHNc5nvHguwvqZdhlpLj6FUAFWeK9QReCzsGAYReNHLWQJW3gWz3tb3vXL-PByVFq5leU247cdXgW0cMeR7oUdt4h6C_Q7hS07qnFzIKxTFAnqt2mdousxt5Emva7nfX_mJPuE2hD5gmTV4v54tMjhizl34UzSpMEJibxKJYMhQ_ctJN59qOoG0c7RVIrKbcjQN3Q6iudCKvmz2UBnebbf5Lt_9ERBOqS7v6T9ToHmRlLnLx2cLLlSHj9LdcNAz4bMfmypGhMsYnvrtF7ZzVfuzjhxr5B_vm6Bl1IU8.AnoHgxmFQR-HwbuRKF5YqoVtBtESvCxRAs0hURdmjSI&dib_tag=se&keywords=m4%2Bx%2B9&qid=1715367254&s=hi&sprefix=m4%2Bx%2B9%2Ctools%2C157&sr=1-1-spons&sp_csd=d2lkZ2V0TmFtZT1zcF9hdGY&th=1

  - M3 x 12mm (x4) -> Used for screwing rail onto mount
    - https://www.amazon.com/SUNXULIMI-Socket-Furniture-Stainless-Threaded/dp/B0CMDVK2QK/ref=sr_1_1_sspa?crid=2EAFIZ14FR2N4&dib=eyJ2IjoiMSJ9.XBVxtXZCu16yzamFewEx3RD8Fu6XA2mLkz6qRg9iTw4bFX7WU9gJaB-ImrHu-00KMMVldpca7Ehg9MrnYFHOh-Q7du1eSdqTb4vhw68zIUsUITIWnWm5H2G-ag4Dfg648XON4MdT-gaPyy2MyUbmduYc76nFvK3sn5n1fOeGxi0CLilI1Vht1R3iOFZ4ffNv7QGI6qWl2HMIVCt2gnNh93e1MpFXQwnXBS8jUMpQ06zO16jHf4qrptF8cIK9WpqijAsietMqs6HERn5OrdOTNw6gd5Vn5t1wfg3dPQYeX_w.zgVGKykv2EG8onQbxvmg3IDkZq2iORxMtXPFSrs-ifQ&dib_tag=se&keywords=m3%2Bx%2B12&qid=1715367419&s=hi&sprefix=m3%2Bx%2B1%2Ctools%2C107&sr=1-1-spons&sp_csd=d2lkZ2V0TmFtZT1zcF9hdGY&th=1
<br>

3. A4988 Stepper Motor Drive -> Needs seperate power cable
  - https://www.amazon.com/WWZMDiB-Stepstick-Stepper-Printer-Suitable/dp/B0BFQZWT6R/ref=sr_1_2_sspa?crid=BXMA21BJZFUR&dib=eyJ2IjoiMSJ9.-DERZWswWeLIrDX-CE6W2eUaDTj3Hse7vymBmv-5DaU86ahz6vvxX2T_9RnZS9wpUMFaTXt0kM5b501wAbyo8JcrPEHZvG0vIGuSA4m96sDXJ9XmNpnMZWsy1tRva1fV17v5v1jBhDDgbgP951V04iH0_PsoX44f46Kyej_z92YO8vj3G8RaJT2jcvNgjojsWUoNw98jcZ2swwNRqJ92M_6hMuKSVHy4HpC_Dl7E_A8.WpNk_oUq1mXg1puht4JrrBkYhmKFKayyfXhNf7olYDQ&dib_tag=se&keywords=A4988%2Bdriver&qid=1715367645&sprefix=a4988%2Bdrive%2Caps%2C135&sr=8-2-spons&sp_csd=d2lkZ2V0TmFtZT1zcF9hdGY&th=1
<br>

4. Raspberry Pi Zero 2 W -> Needs seperate power cable, and male header pins to solder on
  - https://www.amazon.com/Raspberry-Quad-core-Bluetooth-onboard-Antenna/dp/B0CCRP85TR/ref=sr_1_1_sspa?crid=31CITI545J2LE&dib=eyJ2IjoiMSJ9._aa2DALNqDdQhYnlXw1mxoDktKjOgpHnHu2JjT_rcWxWrDRzbTeOdGo7RMfSkGMRV-Mziw-gU9HVWVdf840aZ_JY80VJra3m0X_9WvtE6l4EeLJrgzQfQd28BpVD3j8nplJ5LlRrtqo6lc-J1-XaARy-3XHt8GxJLpus3bxjsS-XPJuZQlttR8EYRT8pQYkCF0LVFD6CZh3EpAL0PV__bj2LyocsYkhMI5ls4F022zg.Zu7DdM9AfSvLf8MKw5uIWmHoi4gyth1FtPzrpLbAvFI&dib_tag=se&keywords=raspberry+pi+zero+2+w&qid=1715367706&sprefix=raspberry+pi+zero+2+w%2Caps%2C104&sr=8-1-spons&sp_csd=d2lkZ2V0TmFtZT1zcF9hdGY&psc=1

5. Stepper Motor Rail System
  -  https://www.amazon.com/FUYU-Linear-Module-Actuator-Stepper/dp/B0CG5PPKXY/ref=sr_1_2_sspa?crid=CIFUWO83AQSG&dib=eyJ2IjoiMSJ9.Tl5dPAzpScab3jUGWYx4yYB9-kuIAvTp1HGtkAMGeZ2ddMavjIlrmjbEtA2pRskiQwosZ6ahYWtzqZcv-Ag4vCL0JGMtHCXwt4nBiTo67LBgzMT4GrErAs5Pf_5CSRmwXwvWSfRLr__Jyq0Spl-g8Xu-5kN5tV7P0o_17FRxlqP4salzZkJLHYD9VSsO1rNCoCSIZAQ5w-CibIcj7wTn7j3oA3aMLOKu_u9qA5i-C6A.C-5n9PkGCahuyOtgaikKZ6Aen9ltO_3ofrZL0GMneqA&dib_tag=se&keywords=stepper%2Bmotor%2Brail&qid=1715367746&sprefix=stepper%2Bmotor%2Brail%2Caps%2C106&sr=8-2-spons&sp_csd=d2lkZ2V0TmFtZT1zcF9hdGY&th=1

6. Powered USB hub with mini USB connector -> Used for connecting keyboard and mouse to raspbery pi zero 2 w
  - https://www.amazon.com/AuviPal-Adapter-Playstation-Classic-Raspberry/dp/B083WML1XB/ref=sr_1_6?crid=3CMJ55CPE0AMD&dib=eyJ2IjoiMSJ9.oEfjxkOlNOTQqeG3O-c5YhvGvwPDpvkwObvKTvKU6duvTYrgnNnvzAYpNRAvd6PM9BR5CxAUCkRURNKSZ82bw8SkySiVbqVgP21E772eLnKlvtkJGpVSs2lUarFtGxLHpBor_3toBI68q4eteT7Hb6LYkGb-QCfWfcuZd9XL019m43o12YvIm_lcRHlEYFwryZ0f4FWtkpTJA4bRvKqGeIEDs2z-evmi1WLvGrPD4do.6EBM29lrqhramCMlycLT825Qe4_ephRpIP21n6FjR7w&dib_tag=se&keywords=powered+usb+hub+mini+usb&qid=1715368304&sprefix=powered+usb+hub+mini+usb%2Caps%2C100&sr=8-6


