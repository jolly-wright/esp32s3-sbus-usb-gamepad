# SBUS to USB HID Gamepad for ESP32-S3

Turn an inexpensive RC transmitter and receiver into a USB gamepad for FPV and other flight simulators.

This project uses an **ESP32-S3** to receive SBUS signals from an RC receiver and convert them into USB HID gamepad inputs. It provides a low-cost alternative for transmitters that support SBUS but do not have native USB simulator connectivity.

Unlike many high-end transmitters with built-in USB joystick functionality, this setup allows you to connect a compatible, inexpensive transmitter to a computer through an ESP32-S3.

## Features

- Converts SBUS signals into USB HID gamepad inputs.
- Uses the ESP32-S3's native USB interface.
- Compatible with simulators that support USB HID gamepads.
- Supports four primary control axes.
- Supports two additional three-position switches, mapped to four gamepad buttons.
- Uses MicroPython for straightforward configuration and development.

## Hardware Requirements

| Component | Requirement |
|---|---|
| Microcontroller | ESP32-S3 development board |
| Transmitter | RC transmitter with SBUS support |
| Receiver | Compatible SBUS receiver |
| Computer | USB connection |
| Software | Thonny IDE |

**Note:** This project requires an ESP32-S3 with native USB device support. Other ESP32 variants may not provide the required USB HID functionality.

## Wiring

Connect the receiver's SBUS output to the ESP32-S3:

| SBUS Receiver | ESP32-S3 |
|---|---|
| SBUS Signal | GPIO 13 |
| GND | GND |

Power the receiver according to its manufacturer's specifications.

**Important:** Check the receiver's SBUS signal voltage before connecting it. ESP32-S3 GPIO pins are not 5 V tolerant. Use an appropriate level shifter if necessary.

## Software Setup

### 1. Install MicroPython

Flash a compatible MicroPython firmware build onto your ESP32-S3.

You can use the official MicroPython documentation to find the appropriate firmware and installation instructions:

https://micropython.org/download/ESP32_GENERIC_S3/

### 2. Install Thonny

Install and open [Thonny](https://thonny.org/).

Connect the ESP32-S3 to your computer and configure Thonny to use the MicroPython interpreter for the ESP32-S3.

### 3. Upload the project files

Extract the downloaded ZIP archive.

The project directory should have the following structure:

```text
project/
│
├── main.py
│
└── lib/
    └── usb/
        └── device/
            ├── __init__.py
            ├── core.py
            └── hid.py
```

Upload **the entire `lib` directory and `main.py`** to the root directory of the ESP32-S3 filesystem using Thonny.

Do not rename or rearrange the USB device library files.

### 4. Restart the ESP32-S3

After uploading the files, restart the board.

Connect the SBUS receiver and power on the transmitter. The ESP32-S3 should enumerate as a USB HID gamepad when connected to your computer.

## Changing the SBUS Input Pin

By default, the SBUS input is configured to use **GPIO 13**.

To change it, open `main.py` and locate the UART configuration:

```python
sbus = UART(
    2,
    baudrate=100000,
    bits=8,
    parity=0,
    stop=2,
    rx=13,
    tx=17,
    invert=UART.INV_RX
)
```

Change:

```python
rx=13
```

to your desired GPIO pin. For example:

```python
rx=15
```

Make sure the selected GPIO is available on your ESP32-S3 board.

The SBUS signal is configured as inverted UART input. Do not remove `invert=UART.INV_RX` unless you have changed the signal handling appropriately.

## Channel Mapping

The current firmware uses the following channel configuration:

| RC Channel | Function | USB HID Input |
|---|---|---|
| CH1 | Roll | X-axis |
| CH2 | Pitch | Y-axis |
| CH3 | Throttle | Z-axis |
| CH4 | Yaw | Rz-axis |
| CH5 | Three-position switch | Buttons 1 and 2 |
| CH6 | Three-position switch | Buttons 3 and 4 |

### Three-position switch behaviour

Both CH5 and CH6 support three distinct positions:

| Switch Position | First Button | Second Button |
|---|---|---|
| Low | OFF | OFF |
| Middle | ON | OFF |
| High | OFF | ON |

This mapping assumes the transmitter actually provides three distinct SBUS values for each switch position.

## Using the Gamepad in a Simulator

1. Connect the ESP32-S3 to your computer using USB.
2. Turn on your RC transmitter.
3. Ensure the receiver is powered and receiving the transmitter's signals.
4. Open a simulator that supports USB HID gamepads.
5. Select the ESP32-S3 gamepad as the input device.
6. Calibrate the axes and assign the controls within the simulator.

The setup is not limited to a particular simulator. Any simulator that recognises standard USB HID gamepad inputs should be able to use it.

## USB HID Library Credits

This project uses the following files from the **usb-device** MicroPython library:

- `hid.py`
- `core.py`
- `__init__.py`

These files are redistributed **without modification** under their original MIT License.

The files are included in:

```text
/lib/usb/device/
```

This allows users to upload the complete project directory to their ESP32-S3 without having to install the USB device library separately.

**Credit:** The original implementation of these USB device files belongs to the authors and contributors of the [usb-device project](REPLACE_WITH_ORIGINAL_REPOSITORY_URL).

The original copyright notices and MIT License terms must be retained. Please refer to the original repository for its license and attribution details.

## Limitations and Safety

- This project is intended for simulator input, not direct aircraft control.
- The current firmware does not implement complete SBUS lost-frame and failsafe handling.
- Always verify channel mapping, switch behaviour, and axis calibration before using the controller.
- Do not assume that a disconnected transmitter will automatically produce safe control inputs.

## License

The original project code is distributed under the license specified in this repository.

The redistributed `usb-device` library files retain their original MIT License and copyright notices. See the original project for the applicable license terms.

---

**Built using ESP32-S3, MicroPython, SBUS, and USB HID.**
