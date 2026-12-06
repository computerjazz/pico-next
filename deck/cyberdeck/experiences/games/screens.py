import pygame
from cyberdeck.ui.theme import SCROLLBAR_W, W, H
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.hw.gesture import Gesture
from cyberdeck.experiences.games.data.manifest import manifest
from cyberdeck.ui.list_screen import ListItem, ListScreen
class GamesScreen():
    
    SCROLL_AMT = 30
    PADDING = 10
    
    def __init__(self, ctx):
        self.ctx = ctx
        self.game_btns = []


        for item in manifest:
            title = item["title"]
            btn_h = 60
            thumb_size = 60 # TODO: add thumbnail support for games
            icon_raw = pygame.image.load(item["icon"]).convert_alpha()
            icon = pygame.transform.smoothscale(icon_raw, (thumb_size, thumb_size))

            btn_x = thumb_size + self.PADDING * 2
            btn_w =  W - btn_x - SCROLLBAR_W - self.PADDING * 2

            runner = item["runner"](ctx)   # class -> instance
            btn = Button((btn_x, 0, btn_w, btn_h), title, lambda r=runner, g=item: r.run(g), text_size="tiny")

            def draw_btn(button=btn, y=0, is_selected=False, icn=icon):
                ctx.screen.blit(icn, (self.PADDING, y))
                button.rect.y = y
                button.draw(self.ctx.screen, self.ctx.theme)
                button.stroke_width = 3 if is_selected else 0
                button.stroke_color = self.ctx.theme.accent if is_selected else None
                return btn.rect.h

            def on_cancel(b=btn):
                b.armed = False

            item = ListItem(y=btn.rect.y, h=btn.rect.h, draw_func=draw_btn, on_tap_func=btn.on_tap, handle_func=btn.handle, on_cancel_func=on_cancel)
            self.game_btns.append(item)
        self.list_screen = ListScreen(ctx, items=self.game_btns)

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.on_stop();
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_stop()
            return  
        self.list_screen.handle(e)

    def draw(self, s):
        self.list_screen.draw()

