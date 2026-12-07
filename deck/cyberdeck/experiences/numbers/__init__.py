"""Video experience: menu with a screen stack on top."""

from cyberdeck.experience import Experience
from cyberdeck.experiences.numbers.screens import NumbersScreen

class NumbersExperience(Experience):
    name = "numbers"

    def __init__(self, ctx):
        self.stack = [] 
        self.base = NumbersScreen(ctx=ctx)
    
    # --- lifecycle --------------------------------------------------------
    def setup(self, ctx):
        super().setup(ctx)


    # --- navigation -------------------------------------------------------
    def current(self):
        return self.stack[-1] if self.stack else self.base

    def push(self, screen):
        self.stack.append(screen)

    def pop(self):
        if self.stack:
            self.stack.pop()

    # --- events / drawing -------------------------------------------------

    def update(self, dt):
        cur = self.current()
        if cur and hasattr(cur, "update"):
            cur.update(dt)

    def on_exit(self):
        cur = self.current()
        if cur and hasattr(cur, "on_exit"):
            cur.on_exit()

    def handle(self, e):
        self.current().handle(e)

    def draw(self, surface):
        self.current().draw(surface)
