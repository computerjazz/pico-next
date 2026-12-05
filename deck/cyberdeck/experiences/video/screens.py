import pygame
from ffpyplayer.player import MediaPlayer
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.ui.theme import W, H, SCROLLBAR_W
import time

from cyberdeck.experiences.video.data.manifest import manifest
from cyberdeck.hw.gesture import Gesture

def get_thumbnail(path, size=(160, 90)):
    player = MediaPlayer(str(path), ff_opts={"an": True})

    duration = None
    for _ in range(100):
        duration = player.get_metadata().get("duration")
        if duration:
            break
        time.sleep(0.02)
    if not duration:
        player.close_player()
        return None

    target = duration / 2
    player.seek(target, relative=False, accurate=True)

    frame = None
    for _ in range(500):
        f, val = player.get_frame()
        if val == "eof":
            break
        if f is not None:
            img, t = f
            if abs(t - target) < 2.0:   # ignore stale pre-seek frames
                frame = f
                break
        else:
            time.sleep(0.01)
    player.close_player()
    if frame is None:
        return None

    img, _ = frame
    w, h = img.get_size()
    surf = pygame.image.frombuffer(img.to_bytearray()[0], (w, h), "RGB")
    return pygame.transform.smoothscale(surf, size)

class VideoScreen:

    SCROLL_AMT = 30
    PADDING = 10

    def __init__(self, ctx):
        self.ctx = ctx
        self.player = None
        self.btns = []
        self.scroll = Scroll()
        self.gesture = Gesture()
        self.selected_row_idx = 0

        btn_y = 5
        btn_h = 60
        padding = self.PADDING

        def on_play(path):
            self.player = MediaPlayer(str(path))

        for i, item in enumerate(manifest):
            title = item["title"]
            btn_h = 60
            thumb_size = 60
            btn_x = thumb_size + padding * 2
            btn_y = i * (btn_h + padding) + padding + self.scroll.y
            btn_w =  W - btn_x - SCROLLBAR_W - padding * 2
            btn = Button((btn_x, btn_y, btn_w, btn_h), title, lambda i=item: on_play(path=i["path"]), text_size="tiny")
            thumb = get_thumbnail(path=item["path"], size=(thumb_size, thumb_size))
            
            def draw_thumb(t, y):
                ctx.screen.blit(t, (10, y))

            def draw_btn(b=btn, th=thumb, y=btn_y):
                b.rect.y = y
                b.draw(self.ctx.screen, self.ctx.theme)
                draw_thumb(th, y)
            btn_def = { "button": btn, "draw": lambda b=btn, th=thumb, y=btn_y: draw_btn(b, th, y - self.scroll.y) }

            self.btns.append(btn_def)
            self.scroll_up_btn = Button((W - SCROLLBAR_W - padding, padding, SCROLLBAR_W, H // 2 - padding * 1.5), "^", lambda: setattr(self.scroll, "y", max(0, self.scroll.y - self.SCROLL_AMT)), color=ctx.theme.panel)
            self.scroll_down_btn = Button((W - SCROLLBAR_W - padding, H // 2 + padding / 2, SCROLLBAR_W, H // 2 - padding * 1.5), "v", lambda: setattr(self.scroll, "y", self.scroll.y + self.SCROLL_AMT), color=ctx.theme.panel)

    def on_exit(self):
        self.on_stop()

    def on_stop(self):
        if self.player:
            self.player.close_player()
            self.player = None

    def move_cursor(self, direction: str):
        n = len(self.btns)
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

        row_pos = self.btns[self.selected_row_idx]["button"].rect.y
        if row_pos < 0:
            self.scroll.y = max(0, self.scroll.y + row_pos)
        elif row_pos + 70 > H:
            self.scroll.y = min(self.scroll.y + (row_pos + 70 - H), len(self.btns) * (70 + 10) + 10 - (H))


    def handle(self, e):
        max_scroll = max(0, len(self.btns) * 70 - H)


        if e.type == pygame.QUIT:
            self.on_stop();
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_stop()
            return  

        n = len(self.btns)

        if self.selected_row_idx is not None and n > 0 and e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.btns[self.selected_row_idx]["button"].on_tap()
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
            for btn in self.btns:
                btn["button"].handle(e)

        def on_up(pos):
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.handle(e)
            self.scroll_down_btn.handle(e)
            for btn in self.btns:
                btn["button"].handle(e)

        def on_cancel():
            self.scroll.handle(e, max_scroll)
            self.scroll_up_btn.armed = False
            self.scroll_down_btn.armed = False
            for btn in self.btns:
                btn["button"].armed = False

        self.gesture.on_event(e, on_down=on_down, on_move=on_scroll, on_up=on_up, on_cancel=on_cancel)


    def draw(self, screen):
        if self.player:
            frame, val = self.player.get_frame()
            if val == "eof":
                self.on_stop()
            if frame is not None:
                img, _ = frame
                w, h = img.get_size()
                surf = pygame.image.frombuffer(img.to_bytearray()[0], (w, h), "RGB")
                self.ctx.screen.blit(pygame.transform.scale(surf, self.ctx.screen.get_size()), (0, 0))
                pygame.display.flip()
            if isinstance(val, float) and val > 0:
                pygame.time.wait(int(val * 1000))
            return
        for i, btn in enumerate(self.btns):
            is_selected = (i == self.selected_row_idx)
            btn["button"].stroke_width = 3 if is_selected else 0
            btn["button"].stroke_color = self.ctx.theme.accent if is_selected else None
            btn["draw"]()
        self.scroll_up_btn.draw(screen, self.ctx.theme)
        self.scroll_down_btn.draw(screen, self.ctx.theme)
