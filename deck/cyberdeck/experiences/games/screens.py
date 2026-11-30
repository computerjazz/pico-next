import os, shutil, subprocess, sys
from cyberdeck.ui.theme import W, H
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.ui.display import open_display

import pygame

ON_MAC = sys.platform == "darwin"

from pathlib import Path

HERE = Path(__file__).resolve().parent
GAMES_DIR = HERE / "data" 


DECK_CONF = os.path.expanduser("~/deck/dosbox-deck.conf")  # Pi only

class DosBoxRunner():

    def __init__(self, ctx):
        self.ctx = ctx

    def find_dosbox(self):
        return (shutil.which("dosbox-staging")
                or shutil.which("dosbox")
                or "/Applications/DOSBox.app/Contents/MacOS/dosbox")

    def dos_cmd(self, game):
        path = Path(game["dir"]).expanduser()
        print(f"[games] dir={path} exists={path.is_dir()}")
        if path.is_dir():
            print(f"[games] contents: {sorted(p.name for p in path.iterdir())[:20]}")
        cmd = [self.find_dosbox()]
        if not ON_MAC and os.path.exists(DECK_CONF):
            cmd += ["-conf", DECK_CONF]          # fullscreen, renderer, cycles
        cmd += [
            "-c", f'mount c "{os.path.expanduser(game["dir"])}"',
            "-c", "c:",
            "-c", "dir",
            "-c", game["exe"],
            "-c", "exit",   # re-enable once it works
        ]
        return cmd

    def run_external(self, cmd):
        if ON_MAC:
            subprocess.run(cmd, check=False)
            pygame.event.clear()
            return

        pygame.mixer.quit()
        pygame.display.quit()
        try:
            subprocess.run(cmd, check=False)
        finally:
            pygame.display.init()
            pygame.mixer.init()
            self.ctx.screen = open_display(self.ctx.config)
            pygame.event.clear()

    def run(self, game):
        self.run_external(self.dos_cmd(game))

# Add a game by adding an entry. Nothing else changes.
GAMES = {
    "Oregon Trail": {"dir": GAMES_DIR / "OREGON", "exe": "OREGON.EXE", "runner": DosBoxRunner},
    "Carmen Sandiego": {"dir": GAMES_DIR / "CARMEN", "exe": "CARMEN.EXE", "runner": DosBoxRunner},
    "Number Muncher": {"dir": GAMES_DIR / "NUMBER", "exe": "NM.EXE", "runner": DosBoxRunner}
}

class GamesScreen():

    def __init__(self, ctx):
        self.ctx = ctx
        self.game_btns = []
        self.selected_idx = 0
        btn_y = 5
        btn_h = 60
        padding = 10
        scroll = Scroll()

        for i, (name, game) in enumerate(sorted(GAMES.items())):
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

