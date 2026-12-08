import os
import sys


if sys.platform.startswith("linux"):
    os.environ["SDL_AUDIODRIVER"] = "alsa"
    os.environ["AUDIODEV"] = "hdmi:CARD=vc4hdmi,DEV=0"
    
import pygame

from cyberdeck.config import load_config
from cyberdeck.context import Context
from cyberdeck.experiences.messages import MessagesExperience
from cyberdeck.experiences.numbers import NumbersExperience
from cyberdeck.experiences.wikipedia import WikipediaExperience
from cyberdeck.experiences.games import GamesExperience
from cyberdeck.experiences.video import VideoExperience
from cyberdeck.experiences.messages.api import make_backend
from cyberdeck.experiences.placeholder import Placeholder
from cyberdeck.hw.keyboard_source import KeyboardSource
from cyberdeck.hw.touch import TouchTranslator
from cyberdeck.shell import Shell
from cyberdeck.ui.theme import H, Theme, W
from cyberdeck.ui.display import open_display



def main():
    config = load_config()
    if config.touch == "finger":
        os.environ.setdefault("SDL_TOUCH_MOUSE_EVENTS", "0")   # we translate finger events ourselves
    pygame.init()
    pygame.mixer.quit()
    screen = open_display(config)
    ctx = Context(screen=screen, theme=Theme(), config=config)

    # Names must match config.slider_map. Placeholders stand in until each is built.
    experiences = {
        "Calculator": NumbersExperience(ctx),
        "Messages": MessagesExperience(ctx, make_backend(config)),
        "Games": GamesExperience(ctx),
        "Encyclopedia": WikipediaExperience(ctx),
        "Media": VideoExperience(ctx),
    }
    settings = Placeholder(ctx, "settings", (90, 60, 40))
    hw = KeyboardSource() if config.hw == "keyboard" else None
    touch = TouchTranslator((W, H), config.touch_cal) if config.touch == "finger" else None
    Shell(ctx, experiences, config.slider_map, config.start, hw=hw, touch=touch, settings=settings).run()


if __name__ == "__main__":
    main()
