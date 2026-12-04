
from machine import UART
import time
import usb.device
from usb.device.hid import HIDInterface


# ============================================================
# CONFIGURATION
# ============================================================

# SBUS receiver connection
SBUS_UART_ID = 2
SBUS_RX_PIN = 13
SBUS_TX_PIN = 17

# Approximate observed SBUS endpoint values
SBUS_MIN = 200
SBUS_MAX = 1800

# HID axis inversion
INVERT_ROLL = False
INVERT_PITCH = False
INVERT_THROTTLE = False
INVERT_YAW = False

# Light smoothing: higher = faster response, lower = smoother
FILTER_ALPHA = 0.40

# Small HID output deadband
DEADBAND = 2


# ============================================================
# USB HID GAMEPAD DESCRIPTOR
#
# Four signed 8-bit axes:
# X  = Roll
# Y  = Pitch
# Rx = Throttle
# Ry = Yaw
#
# Four buttons
# Total report size: 5 bytes
# ============================================================

GAMEPAD_REPORT = bytes([
    0x05, 0x01,       # Usage Page (Generic Desktop)
    0x09, 0x05,       # Usage (Game Pad)
    0xA1, 0x01,       # Collection (Application)

    0xA1, 0x00,       # Collection (Physical)

    0x05, 0x01,       # Usage Page (Generic Desktop)

    0x09, 0x30,       # X  - Roll
    0x09, 0x31,       # Y  - Pitch
    0x09, 0x33,       # Rx - Throttle
    0x09, 0x34,       # Ry - Yaw

    0x15, 0x81,       # Logical Minimum (-127)
    0x25, 0x7F,       # Logical Maximum (127)
    0x75, 0x08,       # Report Size (8 bits)
    0x95, 0x04,       # Report Count (4 axes)
    0x81, 0x02,       # Input (Data, Variable, Absolute)

    0x05, 0x09,       # Usage Page (Button)
    0x19, 0x01,       # Usage Minimum (Button 1)
    0x29, 0x04,       # Usage Maximum (Button 4)

    0x15, 0x00,       # Logical Minimum (0)
    0x25, 0x01,       # Logical Maximum (1)
    0x75, 0x01,       # Report Size (1 bit)
    0x95, 0x04,       # Report Count (4 buttons)
    0x81, 0x02,       # Input (Data, Variable, Absolute)

    0x75, 0x04,       # Padding size (4 bits)
    0x95, 0x01,       # Padding count (1)
    0x81, 0x03,       # Input (Constant)

    0xC0,             # End Physical Collection
    0xC0              # End Application Collection
])


class Gamepad(HIDInterface):

    def __init__(self):
        super().__init__(
            GAMEPAD_REPORT,
            interface_str="ESP32 RC Gamepad",
            interval_ms=8
        )


# ============================================================
# INITIALISE USB HID
# ============================================================

print("Initialising USB HID...")

pad = Gamepad()

usb.device.get().init(
    pad,
    builtin_driver=True
)

print("USB HID initialised.")


# ============================================================
# INITIALISE SBUS UART
#
# 100000 baud
# 8 data bits
# Even parity
# 2 stop bits
# Inverted SBUS RX
# ============================================================

print("Initialising SBUS...")

sbus = UART(
    SBUS_UART_ID,
    baudrate=100000,
    bits=8,
    parity=0,
    stop=2,
    rx=SBUS_RX_PIN,
    tx=SBUS_TX_PIN,
    invert=UART.INV_RX
)

print("SBUS initialised.")


# ============================================================
# CHANNEL STORAGE
# ============================================================

channels = [992] * 16

filtered_axes = [
    0.0,
    0.0,
    0.0,
    0.0
]

buffer = bytearray()

print("Waiting for SBUS frames...")


# ============================================================
# SBUS DECODER
# ============================================================

def decode_sbus(frame):

    payload = int.from_bytes(
        frame[1:23],
        "little"
    )

    values = []

    for i in range(16):
        values.append(
            (payload >> (11 * i)) & 0x7FF
        )

    return values


# ============================================================
# AXIS NORMALISATION
#
# Maps SBUS range to HID range (-127 to +127)
# ============================================================

def normalise_axis(value, inverted=False):

    value = max(
        SBUS_MIN,
        min(SBUS_MAX, value)
    )

    midpoint = (
        SBUS_MIN + SBUS_MAX
    ) // 2

    if value >= midpoint:

        result = int(
            (value - midpoint) * 127 /
            (SBUS_MAX - midpoint)
        )

    else:

        result = -int(
            (midpoint - value) * 127 /
            (midpoint - SBUS_MIN)
        )

    result = max(
        -127,
        min(127, result)
    )

    if inverted:
        result = -result

    return result


# ============================================================
# THREE-POSITION SWITCH DECODER
#
# Low    = 00
# Middle = 01
# High   = 10
# ============================================================

def switch_state(value):

    if value < 700:
        return 0

    elif value < 1300:
        return 1

    else:
        return 2


# ============================================================
# HID REPORT GENERATOR
# ============================================================

def create_report():

    global filtered_axes

    # SBUS channel mapping:
    # CH1 = Roll
    # CH2 = Pitch
    # CH3 = Throttle
    # CH4 = Yaw

    raw_axes = [

        normalise_axis(
            channels[0],
            INVERT_ROLL
        ),

        normalise_axis(
            channels[1],
            INVERT_PITCH
        ),

        normalise_axis(
            channels[2],
            INVERT_THROTTLE
        ),

        normalise_axis(
            channels[3],
            INVERT_YAW
        )
    ]

    # Exponential smoothing
    for i in range(4):

        filtered_axes[i] += (
            raw_axes[i] - filtered_axes[i]
        ) * FILTER_ALPHA

    axes = [
        int(x) for x in filtered_axes
    ]

    # Apply deadband
    for i in range(4):

        if -DEADBAND <= axes[i] <= DEADBAND:
            axes[i] = 0

    # Decode CH5 and CH6
    sw1 = switch_state(channels[4])
    sw2 = switch_state(channels[5])

    buttons = 0

    # CH5: Buttons 1 and 2
    if sw1 == 1:
        buttons |= 0b0001

    elif sw1 == 2:
        buttons |= 0b0010

    # CH6: Buttons 3 and 4
    if sw2 == 1:
        buttons |= 0b0100

    elif sw2 == 2:
        buttons |= 0b1000

    # Convert signed axes to 8-bit two's complement
    report = bytes([

        axes[0] & 0xFF,
        axes[1] & 0xFF,
        axes[2] & 0xFF,
        axes[3] & 0xFF,

        buttons

    ])

    return report


# ============================================================
# MAIN SBUS -> USB HID LOOP
# ============================================================

print("RC controller running.")

while True:

    data = sbus.read()

    if data:
        buffer.extend(data)

    while len(buffer) >= 25:

        # Synchronise to SBUS frame header
        if buffer[0] != 0x0F:

            buffer = buffer[1:]
            continue

        frame = buffer[:25]
        buffer = buffer[25:]

        # Decode all 16 channels
        channels = decode_sbus(frame)

        # Generate HID report
        report = create_report()

        try:

            pad.send_report(
                report,
                timeout_ms=20
            )

        except Exception as e:

            print(
                "HID transmission error:",
                e
            )

    time.sleep_ms(1)