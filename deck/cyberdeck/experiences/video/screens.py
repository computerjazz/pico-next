import pygame
from ffpyplayer.player import MediaPlayer
from cyberdeck.ui.widgets import Button
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
TEST_PATH = HERE / "data" / "joanbaez.mp4"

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

def play_video(screen, path):
    player = MediaPlayer(str(path))
    clock = pygame.time.Clock()
    while True:
        for e in pygame.event.get():          # you MUST keep pumping events
            if e.type == pygame.QUIT:
                pygame.event.post(e)          # re-post so the main loop sees it
                player.close_player()
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                player.close_player()
                return                        # skip

        frame, val = player.get_frame()
        if val == "eof":
            break
        if frame is not None:
            img, _ = frame
            w, h = img.get_size()
            surf = pygame.image.frombuffer(img.to_bytearray()[0], (w, h), "RGB")
            screen.blit(pygame.transform.scale(surf, screen.get_size()), (0, 0))
            pygame.display.flip()
        if isinstance(val, float) and val > 0:
            pygame.time.wait(int(val * 1000))
    player.close_player()

class VideoScreen:
    def __init__(self, ctx):
        self.ctx = ctx
        self.play_btn = Button((10, 10, 100, 60), "play", lambda: play_video(ctx.screen, path=TEST_PATH))
        self.thumb = get_thumbnail(path=TEST_PATH)


    def handle(self, e):
        self.play_btn.handle(e)

    def draw(self, screen):
        self.play_btn.draw(screen, self.ctx.theme)
        if self.thumb:
            screen.blit(self.thumb, (10, 100))
