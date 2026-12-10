import pygame
import os, shutil, subprocess, sys

from pathlib import Path

from cyberdeck.ui.display import open_display

ON_MAC = sys.platform == "darwin"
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
            # no mixer.init(): leave the audio device free for ffpyplayer
            # pygame.mixer.init()
            self.ctx.screen = open_display(self.ctx.config)
            pygame.event.clear()

    def run(self, game):
        self.run_external(self.dos_cmd(game))
