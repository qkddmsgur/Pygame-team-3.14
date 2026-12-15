# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import pygame
from scenes.base import Scene
import ui
from ui import draw_text, tr
from scenes.cutscene import start_stage as begin_stage
from settings import (SCREEN_W, SCREEN_H, UI_BG_TOP, UI_BG_BOTTOM, UI_ACCENT,
                      UI_PANEL, UI_PANEL_EDGE, UI_TEXT_DIM)

STEPS = 3
STEP_W = SCREEN_W // STEPS
STEP_H = 150
TOP_Y = 170
HOP = 0.65
REST = 0.15
HOLD = 0.40
SLIME_W, SLIME_H = 88, 66
HOP_HEIGHT = 90


class LoadingScene(Scene):
    def __init__(self, app, stage_index):
        super().__init__(app)
        self.stage_index = stage_index
        self.t = 0.0
        self.hops = STEPS - 1
        self.cycle = HOP + REST
        self.total = self.hops * self.cycle + HOLD

        self.bg = ui.make_gradient((SCREEN_W, SCREEN_H), UI_BG_TOP, UI_BG_BOTTOM)
        pts = [(0, SCREEN_H)]
        for k in range(STEPS):
            y = self.tread_y(k)
            pts += [(k * STEP_W, y), ((k + 1) * STEP_W, y)]
        pts.append((SCREEN_W, SCREEN_H))
        pygame.draw.polygon(self.bg, UI_PANEL, pts)
        pygame.draw.lines(self.bg, UI_PANEL_EDGE, False, pts[1:-1], 5)

    @staticmethod
    def tread_y(k):
        return TOP_Y + k * STEP_H

    @staticmethod
    def tread_cx(k):
        return k * STEP_W + STEP_W // 2

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            begin_stage(self.app, self.stage_index)

    def update(self, dt):
        self.t += dt
        if self.t >= self.total:
            begin_stage(self.app, self.stage_index)

    def slime_pose(self):
        p = min(int(self.t // self.cycle), self.hops)
        local = self.t - p * self.cycle
        a = self.hops - p
        b = a - 1
        w, h = SLIME_W, SLIME_H
        if p >= self.hops:
            x, ground = self.tread_cx(0), self.tread_y(0)
        elif local < HOP:
            u = local / HOP
            x = self.tread_cx(a) + (self.tread_cx(b) - self.tread_cx(a)) * u
            ground = (self.tread_y(a) + (self.tread_y(b) - self.tread_y(a)) * u
                      - 4 * u * (1 - u) * HOP_HEIGHT)
            s = math.sin(math.pi * u)
            w, h = SLIME_W - 10 * s, SLIME_H + 18 * s
        else:
            x, ground = self.tread_cx(b), self.tread_y(b)
            s = max(0.0, 1 - (local - HOP) / REST)
            w, h = SLIME_W + 18 * s, SLIME_H - 14 * s
        return x, ground - h / 2, w, h

    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        dots = "." * (int(self.t * 3) % 4)
        draw_text(screen, tr("로딩 중", "Loading") + dots, 64, UI_ACCENT, (780, 80), anchor="topleft", shadow=True)
        x, y, w, h = self.slime_pose()
        ui.draw_blob(screen, x, y, w, h, self.t)
        draw_text(screen, tr("Space: 건너뛰기", "Space: skip"), 24, UI_TEXT_DIM,
                  (SCREEN_W - 28, SCREEN_H - 24), anchor="bottomright")
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
