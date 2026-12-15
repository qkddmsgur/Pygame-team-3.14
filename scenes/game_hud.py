# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import pygame
import elements
import sprites
import ui
from ui import draw_text
from settings import SCREEN_W, MAX_HP

HEART_SCALE = 4
HEART_W, HEART_H = 9 * HEART_SCALE, 8 * HEART_SCALE
HEART_GAP = 8
HEART_POP_TIME = 0.5
HUD_TEXT_SIZE = 22
HUD_LINE_H = 30


class HudMixin:
    def _build_hud(self):
        lines = self.level.hud if ui.fonts_korean() else self.level.hud_en
        if not lines:
            return None
        w = max(ui.text_size(t, HUD_TEXT_SIZE)[0] for t in lines) + 28
        h = len(lines) * HUD_LINE_H + 16
        box = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(box, (8, 10, 20, 150), (0, 0, w, h), border_radius=10)
        return box, lines

    def _draw_hearts(self, screen):
        hp = self.player.hp
        full = sprites.ascii_surface(sprites.HEART, sprites.HEART_FULL, (HEART_W, HEART_H))
        empty = sprites.ascii_surface(sprites.HEART, sprites.HEART_EMPTY, (HEART_W, HEART_H))
        flash = sprites.ascii_surface(sprites.HEART, sprites.HEART_FLASH, (HEART_W, HEART_H))
        for i in range(MAX_HP):
            x = SCREEN_W - 16 - HEART_W - (MAX_HP - 1 - i) * (HEART_W + HEART_GAP)
            y = 14
            pop = self.heart_pop[i]
            if pop > 0:
                x += int(math.sin(pop * 70) * 4 * pop / HEART_POP_TIME)
                screen.blit(flash if int(pop * 24) % 2 == 0 else full, (x, y))
            else:
                screen.blit(full if i < hp else empty, (x, y))

    def _draw_skill_icon(self, screen):
        p = self.player
        if p.element is None:
            return
        pal = elements.palette(p.element)
        box = pygame.Rect(SCREEN_W - 16 - 54, 62, 54, 54)
        ready = p.skill_cd <= 0
        pygame.draw.rect(screen, (14, 18, 34), box.move(0, 3), border_radius=12)
        pygame.draw.rect(screen, pal["dark"], box, border_radius=12)
        pygame.draw.rect(screen, pal["body"], box.inflate(-10, -10), border_radius=8)
        if not ready:
            ratio = min(1.0, p.skill_cd / max(0.01, p.skill_cd_total))
            cover = pygame.Surface((box.w - 6, int((box.h - 6) * ratio)), pygame.SRCALPHA)
            cover.fill((8, 10, 20, 170))
            screen.blit(cover, (box.x + 3, box.y + 3))
        pygame.draw.rect(screen, pal["shine"] if ready else pal["edge"], box, 3, border_radius=12)
        draw_text(screen, "E", 28, (255, 255, 255) if ready else (190, 196, 214), box.center, shadow=ready)
        if not ready:
            draw_text(screen, f"{p.skill_cd:.1f}", 18, (255, 255, 255), (box.centerx, box.bottom + 14))
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
