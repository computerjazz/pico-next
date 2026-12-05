import pygame
from cyberdeck.ui.theme import SCROLLBAR_W, W, H
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.hw.gesture import Gesture
from cyberdeck.experiences.games.data.manifest import manifest
class GamesScreen():
    
    SCROLL_AMT = 30
    PADDING = 10
    
    def __init__(self, ctx):
        self.ctx = ctx
        self.game_btns = []
        self.selected_idx = 0
        self.scroll = Scroll()
        self.gesture = Gesture()
        self.selected_row_idx = 0

        btn_y = 5
        btn_h = 60
        padding = self.PADDING

        for i, item in enumerate(manifest):
            title = item["title"]
            btn_h = 60
            thumb_size = 60
            btn_x = thumb_size + padding * 2
            btn_y = i * (btn_h + padding) + padding + self.scroll.y
            btn_w =  W - btn_x - SCROLLBAR_W - padding * 2

            runner = item["runner"](ctx)   # class -> instance
            self.game_btns.append(
                Button((padding, btn_y, btn_w, btn_h), title,
                    lambda r=runner, g=item: r.run(g), text_size="tiny")
            )
            btn_y += btn_h + padding

        self.scroll_up_btn = Button((W - SCROLLBAR_W - padding, padding, SCROLLBAR_W, H // 2 - padding * 1.5), "^", lambda: setattr(self.scroll, "y", max(0, self.scroll.y - self.SCROLL_AMT)), color=ctx.theme.panel)
        self.scroll_down_btn = Button((W - SCROLLBAR_W - padding, H // 2 + padding / 2, SCROLLBAR_W, H // 2 - padding * 1.5), "v", lambda: setattr(self.scroll, "y", self.scroll.y + self.SCROLL_AMT), color=ctx.theme.panel)

    def move_cursor(self, direction: str):
        n = len(self.game_btns)
        if n == 0:
            self.selected_row_idx = None
            return
        elif self.selected_row_idx is None:
            self.selected_row_idx = 0
        else:
            if direction == "up":
                self.selected_row_idx = (self.selected_row_idx - 1) % n
            else:
                self.selected_row_idx = (self.selected_row_idx + 1) % n

        row_pos = self.game_btns[self.selected_row_idx].rect.y
        if row_pos < 0:
            self.scroll.y = max(0, self.scroll.y + row_pos)
        elif row_pos + 70 > H:
            self.scroll.y = min(self.scroll.y + (row_pos + 70 - H), len(self.game_btns) * (70 + 10) + 10 - (H))


    def handle(self, e):
        max_scroll = max(0, len(self.game_btns) * 70 - H)


        if e.type == pygame.QUIT:
            self.on_stop();
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_stop()
            return  

        n = len(self.game_btns)

        if self.selected_row_idx is not None and n > 0 and e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.game_btns[self.selected_row_idx].on_tap()
            return
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_UP:
                self.move_cursor("up")
            elif e.key == pygame.K_DOWN:
                self.move_cursor("down")


        def on_scroll(dy):
            self.scroll.handle(e, max_scroll)

        def on_down(pos):
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.handle(e)
            self.scroll_down_btn.handle(e)
            for btn in self.game_btns:
                btn.handle(e)

        def on_up(pos):
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.handle(e)
            self.scroll_down_btn.handle(e)
            for btn in self.game_btns:
                btn.handle(e)

        def on_cancel():
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.armed = False
            self.scroll_down_btn.armed = False
            for btn in self.game_btns:
                btn.armed = False

        self.gesture.on_event(e, on_down=on_down, on_move=on_scroll, on_up=on_up, on_cancel=on_cancel)


    def draw(self, s):
        for i, button in enumerate(self.game_btns):
            is_selected = (i == self.selected_row_idx)
            button.stroke_width = 3 if is_selected else 0
            button.stroke_color = self.ctx.theme.accent if is_selected else None
            button.draw(s, self.ctx.theme)
        self.scroll_up_btn.draw(s, self.ctx.theme)
        self.scroll_down_btn.draw(s, self.ctx.theme)

