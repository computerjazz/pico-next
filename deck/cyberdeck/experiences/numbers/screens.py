import time
from decimal import Decimal, Context

import pygame
from cyberdeck.ui.theme import W, H, PADDING

GAP = 4
FLASH_SECONDS = 0.12
MAX_DIGITS = 12
SYMBOLS = {"+": "+", "-": "-", "*": "x", "/": "/"}

# (id, label, keyboard hint, kind) -- 5 rows x 4 columns
KEYPAD = [
    [("C", "C", "C", "fn"), ("DEL", "DEL", "B", "fn"), ("%", "%", "R", "fn"), ("/", "\u00f7", "D", "op")],
    [("7", "7", "", "num"), ("8", "8", "", "num"), ("9", "9", "", "num"), ("*", "\u00d7", "X", "op")],
    [("4", "4", "", "num"), ("5", "5", "", "num"), ("6", "6", "", "num"), ("-", "-", "S", "op")],
    [("1", "1", "", "num"), ("2", "2", "", "num"), ("3", "3", "", "num"), ("+", "+", "A", "op")],
    [("neg", "\u00b1", "N", "fn"), ("0", "0", "10", "num"), (".", ".", "P", "num"), ("=", "=", "Enter", "eq")],
]

KEY_ACTIONS = {
    # number row (the toy's "10" key is assumed to send 0)
    **{getattr(pygame, f"K_{d}"): str(d) for d in range(10)},
    **{getattr(pygame, f"K_KP{d}"): str(d) for d in range(10)},
    # letters as operators
    pygame.K_a: "+", pygame.K_s: "-", pygame.K_x: "*", pygame.K_d: "/",
    pygame.K_p: ".", pygame.K_r: "%", pygame.K_n: "neg",
    pygame.K_c: "C", pygame.K_b: "DEL",
    # LAUGH (tap = Enter) and PAW (tap = Space) both give "="
    pygame.K_RETURN: "=", pygame.K_KP_ENTER: "=", pygame.K_SPACE: "=",
    # LAUGH-layer "10" = Delete -> backspace; also a real Backspace
    pygame.K_DELETE: "DEL", pygame.K_BACKSPACE: "DEL",
    # numpad operators
    pygame.K_KP_PLUS: "+", pygame.K_KP_MINUS: "-", pygame.K_KP_MULTIPLY: "*",
    pygame.K_KP_DIVIDE: "/", pygame.K_KP_PERIOD: ".",
}
# fallback for typed characters (desktop keyboards, shifted symbols)
CHAR_ACTIONS = {"+": "+", "-": "-", "*": "*", "/": "/", ".": ".", "=": "=", "%": "%"}


def fmt(d: Decimal) -> str:
    d = Context(prec=12).create_decimal(d)
    if d == d.to_integral_value():
        s = str(int(d))
    else:
        s = format(d.normalize(), "f")
    if len(s) > 14:
        s = f"{float(d):.6g}"
    return s


class Calculator:
    def __init__(self):
        self.clear()

    def clear(self):
        self.acc = None        # running total
        self.op = None         # pending operator
        self.entry = "0"       # what's on the display
        self.fresh = True      # next digit starts a new number
        self.error = False
        self.tape = ""         # small line above the display

    def _cur(self):
        return Decimal(self.entry)

    def _show(self, value):
        self.entry = fmt(value)

    def press(self, a):
        if self.error:
            if not (a.isdigit() or a == "."):
                self.clear()
                return
            self.clear()

        if a.isdigit():
            if self.fresh:
                if self.op is None:
                    self.tape = ""
                self.entry, self.fresh = a, False
            elif self.entry == "0":
                self.entry = a
            elif self.entry == "-0":
                self.entry = "-" + a
            elif len([c for c in self.entry if c.isdigit()]) < MAX_DIGITS:
                self.entry += a
        elif a == ".":
            if self.fresh:
                if self.op is None:
                    self.tape = ""
                self.entry, self.fresh = "0.", False
            elif "." not in self.entry:
                self.entry += "."
        elif a == "C":
            self.clear()
        elif a == "DEL":
            if not self.fresh:
                self.entry = self.entry[:-1]
                if self.entry in ("", "-"):
                    self.entry = "0"
        elif a == "neg":
            if self.fresh and self.op is not None:
                self.entry, self.fresh = "-0", False
            elif self.entry.startswith("-"):
                self.entry = self.entry[1:]
            elif self.entry != "0":
                self.entry = "-" + self.entry
        elif a == "%":
            v = self._cur()
            if self.op in ("+", "-") and self.acc is not None:
                v = self.acc * v / 100
            else:
                v = v / 100
            self._show(v)
            self.fresh = True
        elif a in SYMBOLS:
            self._operator(a)
        elif a == "=":
            self._equals()

    def _compute(self, a, op, b):
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "*": return a * b
        return a / b

    def _fail(self):
        self.entry, self.error, self.tape = "Error", True, ""
        self.acc = self.op = None

    def _operator(self, o):
        if self.op is not None and self.fresh:
            self.op = o                      # just swap the operator
        else:
            if self.op is not None:          # chain: 2 + 3 + ...
                try:
                    self.acc = self._compute(self.acc, self.op, self._cur())
                except ArithmeticError:
                    return self._fail()
            else:
                self.acc = self._cur()
            self._show(self.acc)
        self.op, self.fresh = o, True
        self.tape = f"{fmt(self.acc)} {SYMBOLS[o]}"

    def _equals(self):
        if self.op is None or self.acc is None:
            return
        b = self._cur()
        try:
            result = self._compute(self.acc, self.op, b)
        except ArithmeticError:
            return self._fail()
        self.tape = f"{fmt(self.acc)} {SYMBOLS[self.op]} {fmt(b)} ="
        self._show(result)
        self.acc = self.op = None
        self.fresh = True


class NumbersScreen:
    def __init__(self, ctx):
        self.ctx = ctx
        self.calc = Calculator()
        self.flash = {}  # action id -> time the highlight ends

        self.big_fonts = [pygame.font.Font(None, s) for s in (64, 52, 42, 34, 28)]
        self.btn_font = pygame.font.Font(None, 34)
        self.hint_font = pygame.font.Font(None, 18)
        self.tape_font = pygame.font.Font(None, 24)

        # layout
        self.disp_rect = pygame.Rect(PADDING, PADDING, W - PADDING * 2, 64)
        grid_top = self.disp_rect.bottom + GAP
        cell_w = (W - PADDING * 2 - GAP * 3) // 4
        cell_h = (H - PADDING - grid_top - GAP * 4) // 5
        self.buttons = []  # (rect, id, label, hint, kind)
        for r, row in enumerate(KEYPAD):
            for c, (aid, label, hint, kind) in enumerate(row):
                rect = pygame.Rect(
                    PADDING + c * (cell_w + GAP),
                    grid_top + r * (cell_h + GAP),
                    cell_w, cell_h,
                )
                self.buttons.append((rect, aid, label, hint, kind))

    # ---- input ----
    def press(self, action):
        self.calc.press(action)
        self.flash[action] = time.monotonic() + FLASH_SECONDS

    def handle(self, e):
        if e.type == pygame.KEYDOWN:
            if e.mod & pygame.KMOD_CTRL:      # LAUGH+PAW chord: leave to the shell
                return
            action = KEY_ACTIONS.get(e.key) or CHAR_ACTIONS.get(e.unicode)
            if action:
                self.press(action)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            for rect, aid, *_ in self.buttons:
                if rect.collidepoint(e.pos):
                    self.press(aid)
                    break

    # ---- drawing ----
    def draw(self, surface):
        theme = self.ctx.theme
        surface.fill(theme.bg)
        now = time.monotonic()

        colors = {
            "num": (48, 52, 64),
            "fn": (88, 94, 112),
            "op": theme.accent,
            "eq": theme.accent,
        }

        # display
        pygame.draw.rect(surface, (20, 22, 28), self.disp_rect, border_radius=8)
        tape = self.tape_font.render(self.calc.tape, True, (150, 155, 170))
        surface.blit(tape, (self.disp_rect.right - tape.get_width() - 10, self.disp_rect.y + 6))

        text = self.calc.entry
        for font in self.big_fonts:
            surf = font.render(text, True, (255, 255, 255))
            if surf.get_width() <= self.disp_rect.w - 20:
                break
        surface.blit(surf, (self.disp_rect.right - surf.get_width() - 10,
                            self.disp_rect.bottom - surf.get_height() - 4))

        # keypad
        for rect, aid, label, hint, kind in self.buttons:
            lit = self.flash.get(aid, 0) > now
            fill = (255, 255, 255) if lit else colors[kind]
            fg = (0, 0, 0) if lit or kind in ("op", "eq") else (255, 255, 255)
            pygame.draw.rect(surface, fill, rect, border_radius=6)
            if kind == "eq":
                pygame.draw.rect(surface, (255, 255, 255), rect, width=2, border_radius=6)

            lab = self.btn_font.render(label, True, fg)
            surface.blit(lab, lab.get_rect(center=rect.center))
            if hint:
                h = self.hint_font.render(hint, True, fg)
                surface.blit(h, (rect.right - h.get_width() - 5, rect.y + 3))