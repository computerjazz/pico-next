import pygame
from ffpyplayer.player import MediaPlayer
from cyberdeck.ui.widgets import Button, Scroll
from cyberdeck.ui.theme import W, H, SCROLLBAR_W
import time

from cyberdeck.experiences.video.data.manifest import manifest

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
    def __init__(self, ctx):
        self.ctx = ctx
        print(manifest[0])
        self.player = None
        self.btns = []
        self.scroll = Scroll()


        def on_play(path):
            self.player = MediaPlayer(str(path))

        for i, item in enumerate(manifest):
            title = item["title"]
            w, h = self.ctx.theme.tiny.size(title)
            btn_h = 60
            thumb_size = 60
            btn_x = 10 + thumb_size + 10
            btn_y = i * (btn_h + 10) + 10 + self.scroll.y
            btn = Button((btn_x, btn_y, w + 20, btn_h), title, lambda i=item: on_play(path=i["path"]), text_size="tiny")
            thumb = get_thumbnail(path=item["path"], size=(thumb_size, thumb_size))
            
            def draw_thumb(t, y):
                ctx.screen.blit(t, (10, y))

            def draw_btn(b=btn, th=thumb, y=btn_y):
                b.draw(self.ctx.screen, self.ctx.theme)
                draw_thumb(th, y)
            btn_def = { "button": btn, "draw": lambda b=btn, th=thumb, y=btn_y: draw_btn(b, th, y) }

            self.btns.append(btn_def)
            padding = 10
            self.scroll_up_btn = Button((W - SCROLLBAR_W - padding, padding, SCROLLBAR_W, H // 2 - padding * 1.5), "^", lambda: setattr(self.scroll, "y", max(0, self.scroll.y - 100)), color=ctx.theme.panel)
            self.scroll_down_btn = Button((W - SCROLLBAR_W - padding, H // 2 + padding / 2, SCROLLBAR_W, H // 2 - padding * 1.5), "v", lambda: setattr(self.scroll, "y", self.scroll.y + 100), color=ctx.theme.panel)

    def on_exit(self):
        self.on_stop()

    def on_stop(self):
        if self.player:
            self.player.close_player()
            self.player = None

    def handle(self, e):
        self.scroll.handle(e, max_scroll=len(self.btns) * 70)
        self.scroll_up_btn.handle(e)
        self.scroll_down_btn.handle(e)
        for btn in self.btns:
            btn["button"].handle(e)

        if e.type == pygame.QUIT:
            self.on_stop();
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_stop()
            return  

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
        for btn in self.btns:
            btn["draw"]()
        self.scroll_up_btn.draw(screen, self.ctx.theme)
        self.scroll_down_btn.draw(screen, self.ctx.theme)
