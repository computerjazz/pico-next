import pygame
from ffpyplayer.player import MediaPlayer
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.ui.theme import W, H, SCROLLBAR_W
import time

from cyberdeck.experiences.video.data.manifest import manifest
from cyberdeck.hw.gesture import Gesture
from cyberdeck.ui.list_screen import ListItem, ListScreen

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

    PADDING = 10

    def __init__(self, ctx):
        self.ctx = ctx
        self.items = []
        self.player = None

        def on_play(path):
            self.player = MediaPlayer(str(path))

        for item in manifest:
            title = item["title"]
            btn_h = 60
            thumb_size = 60
            btn_x = thumb_size + self.PADDING * 2
            btn_w =  W - btn_x - SCROLLBAR_W - self.PADDING * 2
            btn = Button((btn_x, 0, btn_w, btn_h), title, lambda i=item: on_play(path=i["path"]), text_size="tiny")
            thumb = get_thumbnail(path=item["path"], size=(thumb_size, thumb_size))

            def draw_thumb(thumb, y):
                ctx.screen.blit(thumb, (10, y))

            def draw_btn(button=btn, th=thumb, y=0, is_selected=False):
                draw_thumb(th, y)
                button.rect.y = y
                button.draw(self.ctx.screen, self.ctx.theme)
                button.stroke_width = 3 if is_selected else 0
                button.stroke_color = self.ctx.theme.accent if is_selected else None
                return btn.rect.h

            def on_cancel(b=btn):
                b.armed = False

            item = ListItem(y=btn.rect.y, h=btn.rect.h, draw_func=draw_btn, on_tap_func=btn.on_tap, handle_func=btn.handle, on_cancel_func=on_cancel)


            self.items.append(item)

        self.list_screen = ListScreen(ctx, items=self.items)

    def on_exit(self):
        self.on_stop()

    def on_stop(self):
        if self.player:
            self.player.close_player()
            self.player = None

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.on_stop();
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_stop()
            return  
        self.list_screen.handle(e)

    def draw(self, _screen):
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

        self.list_screen.draw()
