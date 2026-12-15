# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import os
import pygame
from scenes.base import Scene
from ui import draw_text
from settings import SCREEN_W, SCREEN_H, BASE_DIR, CUTSCENE_FIRST_TIME_ONLY

BG_COLOR = (255, 255, 255)
BASE_COLOR = (128, 128, 128)
PROMPT_COLOR = (70, 70, 84)
FADE_TIME = 0.5
PROMPT_TEXT = "space button"


def _opening_panels():
    def diag_x(y):
        return 960.4 - 0.3906 * y
    return (
        [(15, 17), (diag_x(17), 17), (757, 520), (15, 520)],
        [(15, 520), (757, 520), (diag_x(999), 999), (15, 999)],
        [(diag_x(17), 17), (1534, 17), (1534, 999), (diag_x(999), 999)],
    )


def _boss_intro_panels():
    L, R, T, B = 14, 1539, 14, 999
    H1, H2 = 352.0, 657.5
    def diag_x(y):
        return 815.220 - 0.21074 * y
    return (
        [(L, T), (diag_x(T), T), (diag_x(H1), H1), (L, H1)],
        [(L, H1), (diag_x(H1), H1), (diag_x(H2), H2), (L, H2)],
        [(L, H2), (diag_x(H2), H2), (diag_x(B), B), (L, B)],
        [(diag_x(T), T), (R, T), (R, B), (diag_x(B), B)],
    )


def _boss_clear_panels():
    W, H, MID = 1550, 1015, 506.5
    def a(y): return 675.338 - 0.37376 * y
    def b(y): return 1166.708 - 0.39650 * y
    def c(y): return 753.151 - 0.37940 * y
    def d(y): return 1272.718 - 0.36407 * y
    return (
        [(0, 0), (a(0), 0), (a(MID), MID), (0, MID)],
        [(a(0), 0), (b(0), 0), (b(MID), MID), (a(MID), MID)],
        [(b(0), 0), (W, 0), (W, MID), (b(MID), MID)],
        [(0, MID), (c(MID), MID), (c(H), H), (0, H)],
        [(c(MID), MID), (d(MID), MID), (d(H), H), (c(H), H)],
        [(d(MID), MID), (W, MID), (W, H), (d(H), H)],
    )


CUTSCENES = {
    "opening": dict(image="cutscene1.png", crop=(15, 17, 1519, 982),
                    panels=_opening_panels(), after="game"),
    "boss_intro": dict(image="cutscene_boss_intro.png", crop=(14, 14, 1525, 985),
                       panels=_boss_intro_panels(), after="game"),
    "boss_clear": dict(image="cutscene_boss_clear.png", crop=(0, 0, 1550, 1015),
                       panels=_boss_clear_panels(), after="main_menu"),
}

STAGE_INTRO = {1: "opening", 40: "boss_intro"}
STAGE_CLEAR = {40: "boss_clear"}


def start_stage(app, stage_index):
    stage = app.stages[stage_index]
    key = STAGE_INTRO.get(stage.number)
    if key and not (CUTSCENE_FIRST_TIME_ONLY and app.save.is_cleared(stage.file)):
        app.goto("cutscene", key=key, stage_index=stage_index)
    else:
        app.goto("game", stage_index=stage_index)


def clear_cutscene_for(app, stage, first_clear):
    key = STAGE_CLEAR.get(stage.number)
    if key and CUTSCENE_FIRST_TIME_ONLY and not first_clear:
        return None
    return key


class CutsceneScene(Scene):
    def __init__(self, app, key="opening", stage_index=0):
        super().__init__(app)
        self.key = key
        self.spec = CUTSCENES[key]
        self.stage_index = stage_index
        self.t = 0.0
        self.shown = 0
        self.start_times = []
        self.panels = []
        self.frame = pygame.Rect(0, 0, 0, 0)

        crop = pygame.Rect(*self.spec["crop"])
        try:
            img = pygame.image.load(os.path.join(BASE_DIR, "assets", self.spec["image"])).convert()
            scale = min((SCREEN_W - 60) / crop.w, (SCREEN_H - 100) / crop.h)
            fw, fh = int(crop.w * scale), int(crop.h * scale)
            frame_img = pygame.transform.smoothscale(img.subsurface(crop), (fw, fh))
            self.frame = pygame.Rect((SCREEN_W - fw) // 2, 22, fw, fh)
            for poly in self.spec["panels"]:
                pts = [((x - crop.x) * scale, (y - crop.y) * scale) for x, y in poly]
                mask = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.polygon(mask, (255, 255, 255, 255), pts)
                panel = frame_img.copy().convert_alpha()
                panel.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                self.panels.append(panel)
        except (pygame.error, FileNotFoundError):
            self.panels = []

        if not self.panels:
            self.frame = pygame.Rect((SCREEN_W - 934) // 2, 22, 934, 604)

        self.prompt = pygame.Surface((420, 60), pygame.SRCALPHA)
        draw_text(self.prompt, PROMPT_TEXT, 34, PROMPT_COLOR, (210, 30), shadow=False)

    def advance(self):
        if self.shown < len(self.panels):
            self.start_times.append(self.t)
            self.shown += 1
        else:
            self.finish()

    def finish(self):
        if self.spec["after"] == "game" and self.app.stages:
            idx = max(0, min(self.stage_index, len(self.app.stages) - 1))
            self.app.goto("game", stage_index=idx)
        else:
            self.app.goto("main_menu")

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.advance()
            elif event.key == pygame.K_ESCAPE:
                self.app.goto("main_menu")

    def update(self, dt):
        self.t += dt

    def draw(self, screen):
        screen.fill(BG_COLOR)
        pygame.draw.rect(screen, BASE_COLOR, self.frame)

        for i in range(self.shown):
            a = min(1.0, (self.t - self.start_times[i]) / FADE_TIME)
            ease = a * (2 - a)
            panel = self.panels[i]
            panel.set_alpha(int(255 * ease))
            screen.blit(panel, (self.frame.x, self.frame.y + int((1 - ease) * 10)))

        blink = 0.15 + 0.85 * (0.5 + 0.5 * math.sin(self.t * 5.0))
        self.prompt.set_alpha(int(255 * blink))
        screen.blit(self.prompt, self.prompt.get_rect(center=(SCREEN_W // 2, self.frame.bottom + 46)))
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
