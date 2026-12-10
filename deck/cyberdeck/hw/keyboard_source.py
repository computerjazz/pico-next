"""Input source for both Mac dev and the deck.

Mac: Option+1..5 = slider, Option+L = toggle lid.
Deck: the Pico's F13-F20 arrive as normal key events, no modifier needed."""
import pygame
import serial   
import glob
import os
import sys
import time

WAKE_GAP_S = 3.0


from cyberdeck.events import LidChanged, SliderChanged, VolumeChanged


def find_pico_port():
    """Env override > platform default. Returns None if nothing is there."""
    env = os.environ.get("PICO_PORT")
    if env:
        return env
    if sys.platform == "darwin":
        matches = sorted(glob.glob("/dev/cu.usbmodem*"))
        return matches[0] if matches else None
    return "/dev/ttyACM0" if os.path.exists("/dev/ttyACM0") else None

# Mac stand-ins
MAC_SLIDER_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3, pygame.K_5: 4}
MAC_LID_KEY = pygame.K_l

# Pico HID, as SDL scancodes (F13=104 ... F20=111)
PICO_SLIDERS = {104 + i: i for i in range(5)}   # F13-F17 -> slots 0-4
PICO_VOL_LOW, PICO_SCREEN_TOGGLE, PICO_LID = 109, 110, 111

LID_CLOSED_WHEN_PRESSED = False  # flip if the switch is wired the other way
SCANCODE_MASK = 1 << 30
class KeyboardSource:
    def __init__(self):
        self._events = []
        self._lid_open = True
        self._screen_toggle_pos = None
        self._pico = None
        self._wake_phase2_at = None   # monotonic deadline for the second command


        port = find_pico_port()
        if port:
            try:
                self._pico = serial.Serial(port, 115200, timeout=0.5)
                self._sync_state()
            except (serial.SerialException, OSError) as err:
                print(f"[input] no Pico on {port} ({err}); keyboard emulation only")
                self._pico = None
        else:
            print("[input] no Pico found; keyboard emulation only")

    def _pico_send(self, cmd: str):
        if not self._pico:
            return
        try:
            self._pico.write((cmd + "\n").encode())
            self._pico.flush()
        except (serial.SerialException, OSError) as err:
            print(f"[input] pico write failed ({err})")


    def press_screen_btn(self, num_secs: int):
        if not self._pico:
            return
        self._pico_send(f"wake_hdmi:{num_secs}")

    def _arm_screen_wake(self):
        self.press_screen_btn(2000)
        self._wake_phase2_at = time.monotonic() + WAKE_GAP_S

    def _on_screen_toggle_btn(self, pos: str):
        if (self._screen_toggle_pos and self._screen_toggle_pos != pos):
            self.press_screen_btn(100 if pos == "mid" else 2000)
        self._events.append(VolumeChanged("high" if pos == "down" else "low")) 
        self._screen_toggle_pos = pos 


    def _on_lid_change(self, is_open: bool):
        """Single place that updates lid state, emits the event, and wakes HDMI on reopen."""
        self._lid_open = is_open
        self._events.append(LidChanged(is_open))

    def _sync_state(self):
        """Ask the Pico for its current state and emit the matching events."""
        self._pico.reset_input_buffer()
        self._pico.write(b"report\n")
        line = self._pico.read_until(b"\n")   # up to 0.5 s
        i = line.find(b"state:")
        if i < 0:
            return
        try:
            slot, low, high, lid = map(int, line[i + 6:].strip().split(b","))
        except ValueError:
            return
        if slot >= 0:
            self._events.append(SliderChanged(slot))
        self._on_screen_toggle_btn("down" if high else "mid")
        is_lid_open = (not lid) if LID_CLOSED_WHEN_PRESSED else bool(lid)
        self._on_lid_change(is_lid_open)

    def consume(self, e):
        """Offer a raw pygame event. Returns True if it was a (real or emulated) hardware key."""
        if e.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return False
        is_keydown = e.type == pygame.KEYDOWN

        # Real hardware from the Pico
        sc = getattr(e, "scancode", None)
        if sc in PICO_SLIDERS:
            if is_keydown:
                self._events.append(SliderChanged(PICO_SLIDERS[sc]))
            return True
        if sc == PICO_SCREEN_TOGGLE:
            self._on_screen_toggle_btn("high" if is_keydown else "low")   
            return True
        if sc == PICO_LID:
            self._on_lid_change((not is_keydown) if LID_CLOSED_WHEN_PRESSED else is_keydown)
            return True

        # Mac emulation (Option held)
        if is_keydown and (e.mod & pygame.KMOD_ALT):
            if e.key in MAC_SLIDER_KEYS:
                self._events.append(SliderChanged(MAC_SLIDER_KEYS[e.key]))
                return True
            if e.key == MAC_LID_KEY:
                self._lid_open = not self._lid_open
                self._events.append(LidChanged(self._lid_open))
                return True
        return False



    def _is_wake_phase_2(self):
        if self._wake_phase2_at and time.monotonic() >= self._wake_phase2_at:
            self._wake_phase2_at = None
            return True
        return False

    def drain(self):
        # if self._is_wake_phase_2():
        #     self.press_screen_btn(100)
        events, self._events = self._events, []
        return events