import pygame
from cyberdeck.ui.theme import W, H

def open_display(config):
    flags = pygame.SCALED | (pygame.FULLSCREEN if config.fullscreen else 0)
    screen = pygame.display.set_mode((W, H), flags)
    pygame.display.set_caption("Deck")
    return screen