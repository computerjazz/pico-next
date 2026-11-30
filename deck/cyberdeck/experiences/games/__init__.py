"""Games experience: menu with a screen stack on top."""

from cyberdeck.experience import Experience
from cyberdeck.experiences.games.screens import GamesScreen

class GamesExperience(Experience):
    name = "games"

    def __init__(self, ctx):
        self.stack = [] 
        self.base = GamesScreen(ctx=ctx)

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
    def handle(self, e):
        self.current().handle(e)

    def draw(self, surface):
        self.current().draw(surface)
