# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import random
import pygame
from pygame.math import Vector2
import elements
from skills import Effect, _cells
from settings import TILE

BEAM_TIME = 0.16
FX_TIME = 0.55
REJECT_COLOR = (150, 156, 176)


class GimmickFx(Effect):

    def __init__(self, origin, hit, cells, element, beam=True):
        self.show_beam = beam
        self.t = 0.0
        self.alive = True
        self.origin = Vector2(origin)
        self.hit = Vector2(hit)
        pal = elements.palette(element)
        if element is None:
            self.colors = [REJECT_COLOR]
            self.beam = (REJECT_COLOR, REJECT_COLOR)
            self.parts = self._burst([(int(hit.x // TILE), int(hit.y // TILE))], 6, 90.0)
        else:
            self.colors = [pal["light"], pal["shine"], pal["body"], (255, 255, 255)]
            self.beam = (pal["body"], pal["shine"])
            self.parts = self._burst(cells, 5, 150.0)

    @staticmethod
    def _burst(cells, per_cell, speed):
        parts = []
        for c, r in cells:
            for _ in range(per_cell):
                ang = random.uniform(0, 2 * math.pi)
                sp = random.uniform(0.3, 1.0) * speed
                parts.append([c * TILE + random.uniform(2, TILE - 2), r * TILE + random.uniform(2, TILE - 2),
                              math.cos(ang) * sp, math.sin(ang) * sp - 40.0, random.uniform(0.25, FX_TIME),
                              random.randrange(4)])
        return parts

    def update(self, dt, scene):
        self.t += dt
        for p in self.parts:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 500.0 * dt
            p[4] -= dt
        if self.t >= FX_TIME:
            self.alive = False

    def draw(self, screen, ox):
        if self.show_beam and self.t < BEAM_TIME:
            k = 1.0 - self.t / BEAM_TIME
            a = (self.origin.x + ox, self.origin.y)
            b = (self.hit.x + ox, self.hit.y)
            pygame.draw.line(screen, self.beam[0], a, b, max(1, int(6 * k)))
            pygame.draw.line(screen, self.beam[1], a, b, max(1, int(2 * k)))
        for x, y, _, _, life, ci in self.parts:
            if life > 0:
                _cells(screen, self.colors[ci % len(self.colors)], x + ox, y, 2 if life > 0.2 else 1)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
