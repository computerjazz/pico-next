import time, board, digitalio, usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keycode import Keycode as K
import supervisor, sys

screen_wake_btn = digitalio.DigitalInOut(board.GP22)   # HDMI touchscreen wake button
screen_wake_btn.switch_to_input()       

rx = ""

# ---------- Key matrix ----------
ios = [digitalio.DigitalInOut(getattr(board, f"GP{i}")) for i in range(13)]
for io in ios:
    io.switch_to_input(pull=digitalio.Pull.UP)

def scan():
    found = set()
    for i, out in enumerate(ios):
        out.switch_to_output(value=False)
        for j, inp in enumerate(ios):
            if j != i and not inp.value:
                found.add((min(i, j), max(i, j)))
        out.switch_to_input(pull=digitalio.Pull.UP)
    return found

KEYS = {
    "1": (4, 9), "2": (4, 8), "3": (3, 9), "4": (2, 9), "5": (1, 9),
    "6": (0, 9), "7": (9, 12), "8": (9, 11), "9": (9, 10), "0": (8, 10),
    "A": (4, 7), "B": (3, 8), "C": (2, 8), "D": (1, 8), "E": (0, 8),
    "F": (8, 12), "G": (8, 11), "H": (4, 6), "I": (3, 7), "J": (2, 7),
    "K": (1, 7), "L": (0, 7), "M": (7, 12), "N": (7, 11), "O": (7, 10),
    "P": (3, 6), "Q": (2, 6), "R": (1, 6), "S": (0, 6), "T": (6, 12),
    "U": (6, 11), "V": (6, 10), "W": (2, 5), "X": (1, 5), "Y": (5, 11),
    "Z": (5, 10), "LAUGH": (3, 5), "PAW": (0, 5),
}

# PAW (shift) + number row: punctuation for typing messages
PUNCT = {
    "1": (K.SHIFT, K.ONE),            # !
    "2": (K.SHIFT, K.FORWARD_SLASH),  # ?
    "3": K.PERIOD,                    # .
    "4": K.COMMA,                     # ,
    "5": K.QUOTE,                     # '
    "6": (K.SHIFT, K.QUOTE),          # "
    "7": K.MINUS,                     # -
    "8": (K.SHIFT, K.SEMICOLON),      # :
    "9": (K.SHIFT, K.NINE),           # (
    "0": (K.SHIFT, K.ZERO),           # )   (the "10" key)
}

BY_PAIR = {tuple(sorted(p)): k for k, p in KEYS.items()}



NUMS = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "ZERO"]
BASE = {c: getattr(K, c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
BASE.update({d: getattr(K, n) for d, n in zip("1234567890", NUMS)})

# Second layer (hold LAUGH). Add your own here.
FN = {
    # number row
    "1": K.ESCAPE,
    "2": K.F1, "3": K.F2, "4": K.F3, "5": K.F4, "6": K.F5,
    "7": K.MINUS, "8": K.EQUALS, "9": K.DELETE, "0": K.BACKSPACE,

    # Q row
    "A": K.TAB,
    "D": K.LEFT_BRACKET, "E": K.RIGHT_BRACKET, "F": K.BACKSLASH,
    "G": K.UP_ARROW,

    # home row
    "H": K.GRAVE_ACCENT,
    "L": K.SEMICOLON, "M": K.QUOTE,
    "N": K.LEFT_ARROW, "O": K.RIGHT_ARROW,

    # bottom row
    "S": K.COMMA, "T": K.PERIOD, "U": K.FORWARD_SLASH,
    "V": K.DOWN_ARROW,

    # bottom row: navigation
    "W": K.HOME, "X": K.END, "Y": K.PAGE_UP, "Z": K.PAGE_DOWN,
}

# ---------- Slider switch ----------
SLIDER_PINS = [board.GP16, board.GP17, board.GP18, board.GP19, board.GP20]
SLOT_TO_PIN = [4, 3, 2, 0, 1]   # pin index measured at each slot, left to right
SLOT_KEYS = [K.F13, K.F14, K.F15, K.F16, K.F17]

slider = []
for p in SLIDER_PINS:
    d = digitalio.DigitalInOut(p)
    d.switch_to_input(pull=digitalio.Pull.UP)
    slider.append(d)

# ---------- Extra switches ----------
SWITCHES = [
    (board.GP13, K.F18), # Low vol
    (board.GP14, K.F19), # High vol
    (board.GP15, K.F20), # Lid
]

sw_inputs = []
for pin, key in SWITCHES:
    d = digitalio.DigitalInOut(pin)
    d.switch_to_input(pull=digitalio.Pull.UP)
    sw_inputs.append(d)
sw_prev = [d.value for d in sw_inputs]

def poll_switches():
    for n, d in enumerate(sw_inputs):
        v = d.value
        if v != sw_prev[n]:
            sw_prev[n] = v
            key = SWITCHES[n][1]
            if not v:
                kb.press(key)      # closed -> key down
            else:
                kb.release(key)    # opened -> key up

def read_slot():
    active_slots = [i for i, d in enumerate(slider) if not d.value]
    if len(active_slots) != 1:
        return None              # between slots or bad reading
    return SLOT_TO_PIN.index(active_slots[0])

slot_reported = "init"           # "init" makes the starting position send once at boot
slot_candidate, slot_since = None, time.monotonic()

def poll_slider():
    global slot_reported, slot_candidate, slot_since
    slot = read_slot()
    t = time.monotonic()
    if slot != slot_candidate:
        slot_candidate, slot_since = slot, t
    elif t - slot_since > 0.03 and slot_candidate != slot_reported:
        slot_reported = slot_candidate
        if slot_reported is not None:
            tap(SLOT_KEYS[slot_reported])

# ---------- Main loop ----------
kb = Keyboard(usb_hid.devices)

for n, d in enumerate(sw_inputs):
    if not d.value:                  # already closed at boot
        kb.press(SWITCHES[n][1])

active = {}                    # label -> keycode currently held
prev = set()

laugh_down = laugh_used = False
paw_down = paw_used = False
mod_on = None                  # modifier currently held: K.SHIFT, K.CONTROL, or None

def set_mod(want):
    global mod_on
    if want != mod_on:
        if mod_on is not None:
            kb.release(mod_on)
        if want is not None:
            kb.press(want)
        mod_on = want

btn_release_at = None

def start_press(ms=150):
    global btn_release_at
    screen_wake_btn.switch_to_output(value=False)
    btn_release_at = time.monotonic() + ms / 1000

def report_state():
    slot = slot_reported if isinstance(slot_reported, int) else -1
    low, high, lid = (int(not v) for v in sw_prev)     # 1 = closed
    print(f"state:{slot},{low},{high},{lid}")

def safe_press(*codes):
    try:
        kb.press(*codes)
        return True
    except ValueError:        # too many keys held
        return False

def tap(key):
    if safe_press(key):
        kb.release(key)

def handle(line):
    cmd, _, arg = line.strip().partition(":")
    if cmd == "wake_hdmi":
        try:
            ms = int(arg or "150")             # no argument = 150 ms
        except ValueError:
            return
        start_press(min(max(ms, 20), 5000))    # clamp to 20 ms to 5 s
    elif cmd == "report":
        report_state()
    # future commands go here: elif cmd == "...":

while True:
    poll_slider()
    poll_switches()
    t = time.monotonic()

    if btn_release_at and t >= btn_release_at:
        screen_wake_btn.switch_to_input()
        btn_release_at = None

    n = supervisor.runtime.serial_bytes_available
    if n:
        rx += sys.stdin.read(n)
        while "\n" in rx:
            line, rx = rx.split("\n", 1)
            handle(line)
        if len(rx) > 64:
            rx = ""

    a = scan()
    if a != scan():            # ignore unstable readings
        continue
    now = {BY_PAIR[p] for p in a if p in BY_PAIR}

    for label in now - prev:                      # newly pressed
        if label == "LAUGH":
            laugh_down, laugh_used = True, False
        elif label == "PAW":
            paw_down, paw_used = True, False
        else:
            if laugh_down:
                laugh_used = True
            if paw_down:
                paw_used = True
            chord = laugh_down and paw_down
            if paw_down and not laugh_down and label in PUNCT:
                code, mod = PUNCT[label], None   # entry carries its own Shift if needed
            else:
                code = (FN if laugh_down and not paw_down else BASE).get(label)
                mod = K.CONTROL if chord else K.SHIFT if paw_down else None
            if code is not None:
                codes = code if isinstance(code, tuple) else (code,)
                set_mod(mod)
                if safe_press(*codes):
                    active[label] = codes

        if laugh_down and paw_down:               # chord formed: cancel both tap actions
            laugh_used = paw_used = True

    for label in prev - now:                      # newly released
        if label == "LAUGH":
            laugh_down = False
            set_mod(None)
            if not laugh_used:
                tap(K.ENTER)                  # tapped alone = enter
        elif label == "PAW":
            paw_down = False
            set_mod(None)
            if not paw_used:
                tap(K.SPACE)                  # tapped alone = space
        elif label in active:
            kb.release(*active.pop(label))

    prev = now
