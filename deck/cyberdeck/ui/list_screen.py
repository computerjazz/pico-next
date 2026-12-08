
import pygame

from cyberdeck.ui.widgets import Scroll, Button
from cyberdeck.ui.theme import W, H, SCROLLBAR_W, PADDING
from cyberdeck.hw.gesture import Gesture

class ListItem:
    def __init__(self, y=0, h=0, draw_func=None, handle_func=None, on_tap_func=None, on_cancel_func=None):  
        self.y = y
        self.h = h
        self.draw_func = draw_func
        self.handle_func = handle_func
        self.on_tap_func = on_tap_func
        self.on_cancel_func = on_cancel_func

    def handle(self, e):
        if self.handle_func:
            self.handle_func(e)

    def on_tap(self):
        if self.on_tap_func:
            self.on_tap_func()

    def on_cancel(self):
        if self.on_cancel_func:
            self.on_cancel_func()

    def draw(self, is_selected=False, y=0):
        return self.draw_func(is_selected=is_selected, y=y)

        

class ListScreen:

    SCROLL_AMT = 30

    # items has is_selected, on_tap, handle, draw(screen, theme) methods
    def __init__(self, ctx, items=[], width=W, height=H):
        self.ctx = ctx
        self.width = width
        self.height = height
        self.player = None
        self.items = items
        self.item_y = [0] * len(self.items)
        self.item_h = [0] * len(self.items)
        self.scroll = Scroll()
        self.gesture = Gesture()
        self.selected_item_idx = 0
        self.scroll_up_btn = Button((self.width - SCROLLBAR_W - PADDING, PADDING, SCROLLBAR_W, self.height // 2 - PADDING * 1.5), "^", lambda: self.move_cursor("up"), color=ctx.theme.panel)
        self.scroll_down_btn = Button((self.width - SCROLLBAR_W - PADDING, self.height // 2 + PADDING / 2, SCROLLBAR_W, self.height // 2 - PADDING * 1.5), "v", lambda: self.move_cursor("down"), color=ctx.theme.panel)

    def move_cursor(self, direction: str):
        n = len(self.items)
        if n == 0:
            self.selected_item_idx = None
            return
        elif self.selected_item_idx is None:
            self.selected_item_idx = 0
        else:
            if direction == "up":
                self.selected_item_idx = (self.selected_item_idx - 1) % n
            else:
                self.selected_item_idx = (self.selected_item_idx + 1) % n

        item_h =self.item_h[self.selected_item_idx]
        row_pos = self.item_y[self.selected_item_idx]
        if row_pos < 0:
            self.scroll.y = max(0, self.scroll.y + row_pos)
        elif row_pos + item_h > self.height:
            self.scroll.y = min(self.scroll.y + (row_pos + item_h - self.height), len(self.items) * (item_h + PADDING) + PADDING - self.height)


    def handle(self, e):
        max_scroll = max(0, len(self.items) * 70 - self.height)

        n = len(self.items)

        if self.selected_item_idx is not None and n > 0 and e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.items[self.selected_item_idx].on_tap()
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
            for item in self.items:
                item.handle(e)

        def on_up(pos):
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.handle(e)
            self.scroll_down_btn.handle(e)
            for item in self.items:
                item.handle(e)

        def on_cancel():
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.armed = False
            self.scroll_down_btn.armed = False
            for item in self.items:
                item.on_cancel()

        self.gesture.on_event(e, on_down=on_down, on_move=on_scroll, on_up=on_up, on_cancel=on_cancel)


    def draw(self): 
        cur_y = PADDING    
        for i, item in enumerate(self.items):
            is_selected = (i == self.selected_item_idx)
            y = cur_y - self.scroll.y
            h = item.draw(is_selected=is_selected, y=y)
            self.item_y[i] = y
            self.item_h[i] = h
            cur_y += h + PADDING
        self.scroll_up_btn.draw(self.ctx.screen, self.ctx.theme)
        self.scroll_down_btn.draw(self.ctx.screen, self.ctx.theme)