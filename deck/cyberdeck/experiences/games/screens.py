import os
from cyberdeck.ui.theme import W, H
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.experiences.games.data.manifest import manifest

class GamesScreen():

    def __init__(self, ctx):
        self.ctx = ctx
        self.game_btns = []
        self.selected_idx = 0
        btn_y = 5
        btn_h = 60
        padding = 10
        scroll = Scroll()

        for i, (name, game) in enumerate(sorted(manifest.items())):
            btn_w = ctx.theme.font.size(name)[0] + (padding * 2)

            runner = game["runner"](ctx)   # class -> instance
            self.game_btns.append(
                Button((padding, btn_y, btn_w, btn_h), name,
                    lambda r=runner, g=game: r.run(g))
            )
            btn_y += btn_h + padding



    def handle(self, e):
        for b in self.game_btns:
            b.handle(e)

    def draw(self, s):
        for button in self.game_btns:
            button.draw(s, self.ctx.theme)

