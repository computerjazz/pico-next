import pygame
from ffpyplayer.player import MediaPlayer
from cyberdeck.ui.widgets import Button
from cyberdeck.ui.theme import W, SCROLLBAR_W, PADDING
import time

import hashlib, os
from pathlib import Path

from cyberdeck.experiences.video.data.manifest import manifest
from cyberdeck.ui.list_screen import ListItem, ListScreen

THUMB_DIR = Path.home() / ".cache/cyberdeck/thumbs"


SKIP_SECONDS = 10
OVERLAY_SECONDS = 2.0

def fmt_time(s):
    s = max(0, int(s))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"

def cached_thumbnail(path, size):
    st = os.stat(path)
    key = hashlib.sha1(f"{path}:{st.st_mtime_ns}:{size}".encode()).hexdigest()
    f = THUMB_DIR / f"{key}.png"
    if f.exists():
        return pygame.image.load(str(f)).convert()
    surf = get_thumbnail(path, size)
    if surf:
        THUMB_DIR.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surf, str(f))
    return surf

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
        self.pos = 0.0              # last known playback position (s)
        self.duration = None
        self.overlay_until = 0.0


        def on_play(path):
            self.last_surf = None
            self.pos = 0.0
            self.duration = None
            self.overlay_until = 0.0
            self.player = MediaPlayer(str(path))

        for item in manifest:
            title = item["title"]
            btn_h = 60
            thumb_size = 60
            btn_x = thumb_size + PADDING * 2
            btn_w =  W - btn_x - SCROLLBAR_W - PADDING * 2
            btn = Button((btn_x, 0, btn_w, btn_h), title, lambda i=item: on_play(path=i["path"]), text_size="tiny")
            thumb = cached_thumbnail(path=item["path"], size=(thumb_size, thumb_size))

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
        target = max(0, self.pos + delta)
        if self.duration:
            target = min(target, self.duration)
        self.player.seek(target, relative=False, accurate=False)
        self.pos = target           # update immediately so the bar moves right away
        self.show_overlay()

    def show_overlay(self):
        self.overlay_until = time.monotonic() + OVERLAY_SECONDS

    def toggle_pause(self):
        self.player.toggle_pause()
        self.show_overlay()

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.on_stop()
            return

        if self.player:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.on_stop()
                elif e.key == pygame.K_RIGHT:
                    self.seek_by(SKIP_SECONDS)
                elif e.key == pygame.K_LEFT:
                    self.seek_by(-SKIP_SECONDS)
                elif e.key == pygame.K_SPACE:
                    self.toggle_pause()
            elif e.type == pygame.MOUSEBUTTONDOWN:
                third = self.ctx.screen.get_width() / 3
                x = e.pos[0]
                if x < third:
                    self.seek_by(-SKIP_SECONDS)
                elif x > 2 * third:
                    self.seek_by(SKIP_SECONDS)
                else:
                    self.toggle_pause()
            return  # don't let the list underneath see events during playback

        self.list_screen.handle(e)

    def draw_progress(self):
        if not self.duration:
            return
        screen = self.ctx.screen
        sw, sh = screen.get_size()
        theme = self.ctx.theme

        # labels
        cur_txt = theme.font.render(fmt_time(self.pos), True, (255, 255, 255))
        tot_txt = theme.font.render(fmt_time(self.duration), True, (255, 255, 255))
        text_h = cur_txt.get_height()
        text_y = sh - PADDING - text_h

        # bar sits just above the labels
        bar_h = 6
        x = PADDING
        w = sw - PADDING * 2
        y = text_y - 4 - bar_h

        frac = max(0.0, min(1.0, self.pos / self.duration))

        # dim strip behind bar and text
        strip = pygame.Surface((sw, sh - (y - PADDING)), pygame.SRCALPHA)
        strip.fill((0, 0, 0, 140))
        screen.blit(strip, (0, y - PADDING))

        pygame.draw.rect(screen, (60, 60, 60), (x, y, w, bar_h))
        pygame.draw.rect(screen, theme.accent, (x, y, int(w * frac), bar_h))
        pygame.draw.circle(screen, (255, 255, 255), (x + int(w * frac), y + bar_h // 2), bar_h)

        screen.blit(cur_txt, (x, text_y))
        screen.blit(tot_txt, (x + w - tot_txt.get_width(), text_y))

        if self.player.get_pause():
            cx, cy = sw // 2, sh // 2
            bw, bh, gap = 10, 36, 10
            for dx in (-gap // 2 - bw, gap // 2):
                pygame.draw.rect(screen, (255, 255, 255), (cx + dx, cy - bh // 2, bw, bh))

    def draw(self, _screen):
        if self.player:
            frame, val = self.player.get_frame()
            if val == "eof":
                self.on_stop()
                return
            if frame is not None:
                img, t = frame
                self.pos = t
                w, h = img.get_size()
                surf = pygame.image.frombuffer(img.to_bytearray()[0], (w, h), "RGB")
                self.last_surf = pygame.transform.scale(surf, self.ctx.screen.get_size())

            # duration isn't always available right at open, so keep trying
            if not self.duration:
                self.duration = self.player.get_metadata().get("duration")

            if self.last_surf:
                self.ctx.screen.blit(self.last_surf, (0, 0))
                if self.player.get_pause() or time.monotonic() < self.overlay_until:
                    self.draw_progress()
                pygame.display.flip()

            if isinstance(val, float) and val > 0:
                pygame.time.wait(int(min(val, 0.05) * 1000))
            return

        self.list_screen.draw()
