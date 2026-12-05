"""Input source for both Mac dev and the deck.

Mac: Option+1..5 = slider, Option+L = toggle lid.
Deck: the Pico's F13-F20 arrive as normal key events, no modifier needed."""
import pygame
import serial   
import glob
import os
import sys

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
PICO_VOL_LOW, PICO_VOL_HIGH, PICO_LID = 109, 110, 111

LID_CLOSED_WHEN_PRESSED = False  # flip if the switch is wired the other way
SCANCODE_MASK = 1 << 30




class KeyboardSource:
    def __init__(self):
        self._events = []
        self._lid_open = True
        self._pico = None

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
        self._events.append(VolumeChanged("high" if high else "low"))
        self._lid_open = (not lid) if LID_CLOSED_WHEN_PRESSED else bool(lid)
        self._events.append(LidChanged(self._lid_open))




    def consume(self, e):
        """Offer a raw pygame event. Returns True if it was a (real or emulated) hardware key."""
        if e.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return False
        down = e.type == pygame.KEYDOWN

        # Real hardware from the Pico
        sc = getattr(e, "scancode", None)
        if sc in PICO_SLIDERS:
            if down:
                self._events.append(SliderChanged(PICO_SLIDERS[sc]))
            return True
        if sc == PICO_VOL_HIGH:
            self._events.append(VolumeChanged("high" if down else "low"))    
            return True
        if sc == PICO_LID:
            self._lid_open = (not down) if LID_CLOSED_WHEN_PRESSED else down
            self._events.append(LidChanged(self._lid_open))
            return True

        # Mac emulation (Option held)
        if down and (e.mod & pygame.KMOD_ALT):
            if e.key in MAC_SLIDER_KEYS:
                self._events.append(SliderChanged(MAC_SLIDER_KEYS[e.key]))
                return True
            if e.key == MAC_LID_KEY:
                self._lid_open = not self._lid_open
                self._events.append(LidChanged(self._lid_open))
                return True
        return False

    def drain(self):
        events, self._events = self._events, []
        return events