from cyberdeck.ui.theme import W, H

class NumbersScreen:
    def __init__(self, ctx):
        self.ctx = ctx

    def handle(self, e):
        pass

    def draw(self, surface):
        surface.fill(self.ctx.theme.bg)
        font = self.ctx.theme.font
        text = font.render("Numbers Experience", True, self.ctx.theme.accent)
        surface.blit(text, (W // 2 - text.get_width() // 2, H // 2 - text.get_height() // 2))