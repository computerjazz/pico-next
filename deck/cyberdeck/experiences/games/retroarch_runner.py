import pygame
import glob, os, shutil, subprocess, sys

from pathlib import Path

from cyberdeck.ui.display import open_display

ON_MAC = sys.platform == "darwin"
DECK_CONF = os.path.expanduser("~/deck/retroarch-deck.cfg")  # Pi only

# extension -> libretro core name (without the _libretro suffix)
CORES = {
    ".nes": "nestopia",
    ".gb": "gambatte",
    ".gbc": "gambatte",
    ".sfc": "snes9x",
    ".smc": "snes9x",
    ".md": "genesis_plus_gx",
    ".gen": "genesis_plus_gx",
    ".smd": "genesis_plus_gx",
}

CORE_EXT = ".dylib" if ON_MAC else ".so"
CORE_DIRS = [
    os.path.expanduser("~/.config/retroarch/cores"),
    os.path.expanduser("~/Library/Application Support/RetroArch/cores"),
    "/usr/lib/*/libretro",
    "/usr/lib/libretro",
]


class RetroArchRunner():

    def __init__(self, ctx):
        self.ctx = ctx

    def find_retroarch(self):
        return (shutil.which("retroarch")
                or "/Applications/RetroArch.app/Contents/MacOS/RetroArch")

    def find_core(self, name):
        filename = f"{name}_libretro{CORE_EXT}"
        for pattern in CORE_DIRS:
            for d in glob.glob(pattern):
                candidate = os.path.join(d, filename)
                if os.path.exists(candidate):
                    return candidate
        return None

    def retro_cmd(self, game):
        rom_path = Path(game["dir"]) / game["exe"]
        rom = rom_path.expanduser()
        core_name = game.get("core") or CORES.get(rom.suffix.lower())
        print(f"[games] rom={rom} exists={rom.exists()} core={core_name}")
        if not rom.exists() or not core_name:
            return None

        core = self.find_core(core_name)
        if not core:
            print(f"[games] core not found: {core_name}")
            return None

        cmd = [self.find_retroarch()]
        if not ON_MAC and os.path.exists(DECK_CONF):
            # layered on top of the default config: audio device, video driver, hotkeys
            cmd += ["--appendconfig", DECK_CONF]
        cmd += ["-f", "-L", core, str(rom)]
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
        cmd = self.retro_cmd(game)
        if cmd is None:
            return  # bad ROM or core: leave the display alone
        self.run_external(cmd)