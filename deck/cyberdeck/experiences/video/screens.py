import pygame
from ffpyplayer.player import MediaPlayer
from cyberdeck.ui.widgets import Button
from cyberdeck.ui.theme import W, SCROLLBAR_W, PADDING
import time

from cyberdeck.experiences.video.data.manifest import manifest
from cyberdeck.ui.list_screen import ListItem, ListScreen


SKIP_SECONDS = 10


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
        self.items = []
        self.player = None
        self.last_surf = None   # last frame, already scaled to the screen


        def on_play(path):
            self.last_surf = None
            self.player = MediaPlayer(str(path))

        for item in manifest:
            title = item["title"]
            btn_h = 60
            thumb_size = 60
            btn_x = thumb_size + PADDING * 2
            btn_w =  W - btn_x - SCROLLBAR_W - PADDING * 2
            btn = Button((btn_x, 0, btn_w, btn_h), title, lambda i=item: on_play(path=i["path"]), text_size="tiny")
            thumb = get_thumbnail(path=item["path"], size=(thumb_size, thumb_size))

            def draw_btn(button=btn, th=thumb, y=0, is_selected=False):
                ctx.screen.blit(th, (PADDING, y))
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
        self.last_surf = None

    def seek_by(self, delta):
        if not self.player:
            return
        pos = self.player.get_pts() or 0
        # absolute seek with a clamp is more reliable than relative=True near the start
        self.player.seek(max(0, pos + delta), relative=False, accurate=False)


    def handle(self, e):
        print('e', e)
        if e.type == pygame.QUIT:
            self.on_stop();
            return
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.on_stop()
            elif e.key == pygame.K_RIGHT:
                self.seek_by(SKIP_SECONDS)
            elif e.key == pygame.K_LEFT:
                self.seek_by(-SKIP_SECONDS)
            elif e.key == pygame.K_SPACE:
                if self.player:
                    self.player.toggle_pause()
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
                self.last_surf = pygame.transform.scale(surf, self.ctx.screen.get_size())

                self.ctx.screen.blit(self.last_surf, (0, 0))
                pygame.display.flip()

            # redraw every call, so a paused (or not-yet-ready) player keeps the last frame visible
            if self.last_surf:
                self.ctx.screen.blit(self.last_surf, (0, 0))
                pygame.display.flip()
            if isinstance(val, float) and val > 0:
                pygame.time.wait(int(val * 1000))
            return

        self.list_screen.draw()
