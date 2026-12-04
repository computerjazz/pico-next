"""Input source for both Mac dev and the deck.

Mac: Option+1..5 = slider, Option+L = toggle lid.
Deck: the Pico's F13-F20 arrive as normal key events, no modifier needed."""
import pygame

from cyberdeck.events import LidChanged, SliderChanged, VolumeChanged

# Mac stand-ins
MAC_SLIDER_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3, pygame.K_5: 4}
MAC_LID_KEY = pygame.K_l

# Pico HID, as SDL scancodes (F13=104 ... F20=111)
PICO_SLIDERS = {104 + i: i for i in range(5)}   # F13-F17 -> slots 0-4
PICO_VOL_LOW, PICO_VOL_HIGH, PICO_LID = 109, 110, 111

LID_CLOSED_WHEN_PRESSED = False  # flip if the switch is wired the other way


class KeyboardSource:
    def __init__(self):
        self._events = []
        self._lid_open = True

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