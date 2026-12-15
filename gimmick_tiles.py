# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import pygame
from settings import TILE, PIXEL_SIZE


def draw_plant(surf, x, y):
    t, p = TILE, PIXEL_SIZE
    pygame.draw.rect(surf, (38, 96, 44), (x, y, t, t))
    for pts, col in (([(4, 28), (8, 12), (18, 22)], (92, 178, 70)),
                     ([(14, 30), (22, 6), (28, 24)], (120, 198, 84)),
                     ([(2, 18), (12, 4), (16, 16)], (150, 214, 96))):
        pygame.draw.polygon(surf, col, [(x + a, y + b) for a, b in pts])
        pygame.draw.polygon(surf, (22, 64, 32), [(x + a, y + b) for a, b in pts], 1)
    pygame.draw.line(surf, (22, 64, 32), (x + 6, y + t - 2), (x + 20, y + 8), p)
    for dx, dy in ((9, 9), (24, 18), (13, 24)):
        pygame.draw.rect(surf, (240, 110, 150), (x + dx, y + dy, p * 2, p * 2))
    pygame.draw.rect(surf, (16, 48, 24), (x, y, t, t), p)


def draw_burning(surf, x, y):
    t, p = TILE, PIXEL_SIZE
    pygame.draw.rect(surf, (58, 24, 20), (x, y, t, t))
    for a, b, c, d in ((3, 20, 14, 28), (14, 28, 28, 18), (8, 14, 24, 24)):
        pygame.draw.line(surf, (255, 140, 40), (x + a, y + b), (x + c, y + d), p)
    for fx, fh in ((5, 13), (14, 17), (23, 12)):
        outer = [(x + fx, y + 15), (x + fx + 4, y + 15 - fh), (x + fx + 8, y + 15)]
        inner = [(x + fx + 2, y + 15), (x + fx + 4, y + 15 - fh // 2), (x + fx + 6, y + 15)]
        pygame.draw.polygon(surf, (255, 150, 40), outer)
        pygame.draw.polygon(surf, (255, 224, 96), inner)
    pygame.draw.rect(surf, (30, 10, 8), (x, y, t, t), p)


def draw_cloud(surf, x, y):
    t, p = TILE, PIXEL_SIZE
    shade = (182, 207, 236)
    body = (244, 250, 255)
    puffs = ((7, 21, 6), (25, 21, 6), (16, 22, 8), (11, 15, 7), (21, 13, 8))
    for cx, cy, r in puffs:
        pygame.draw.circle(surf, shade, (x + cx, y + cy + 2), r)
    for cx, cy, r in puffs:
        pygame.draw.circle(surf, body, (x + cx, y + cy), r)
    pygame.draw.rect(surf, body, (x + 8, y + 20, t - 16, 7))
    for cx, cy in ((8, 11), (17, 7), (24, 15)):
        pygame.draw.rect(surf, (255, 255, 255), (x + cx, y + cy, p * 2, p))


def draw_frozen(surf, x, y):
    t, p = TILE, PIXEL_SIZE
    puffs = ((8, 13, 8), (19, 9, 9), (26, 17, 7), (14, 19, 8), (24, 21, 6))
    surf.set_clip(pygame.Rect(x, y, t, t))
    pygame.draw.rect(surf, (138, 198, 240), (x, y, t, t))
    for cx, cy, r in puffs:
        pygame.draw.circle(surf, (96, 160, 220), (x + cx, y + cy), r + 1)
    for cx, cy, r in puffs:
        pygame.draw.circle(surf, (226, 248, 255), (x + cx, y + cy), r - 1)
    pygame.draw.line(surf, (255, 255, 255), (x + 7, y + 18), (x + 14, y + 10), p)
    pygame.draw.line(surf, (255, 255, 255), (x + 17, y + 22), (x + 25, y + 14), p)
    pygame.draw.rect(surf, (255, 255, 255), (x + 6, y + 6, p * 2, p * 2))
    for ix, ih in ((4, 6), (14, 8), (23, 5)):
        pygame.draw.polygon(surf, (246, 254, 255), [(x + ix, y + t - 9), (x + ix + 6, y + t - 9), (x + ix + 3, y + t - 9 + ih)])
    pygame.draw.rect(surf, (52, 116, 196), (x, y, t, t), p)
    surf.set_clip(None)


def draw_iron(surf, x, y):
    t, p = TILE, PIXEL_SIZE
    pygame.draw.rect(surf, (122, 84, 62), (x, y, t, t))
    pygame.draw.line(surf, (88, 58, 42), (x + 2, y + 2), (x + t - 3, y + t - 3), p)
    pygame.draw.line(surf, (88, 58, 42), (x + t - 3, y + 2), (x + 2, y + t - 3), p)
    for dx, dy, w, h in ((6, 18, 8, 4), (20, 8, 6, 6), (18, 22, 8, 4)):
        pygame.draw.rect(surf, (170, 96, 52), (x + dx, y + dy, w, h))
    for rx, ry in ((4, 4), (t - 8, 4), (4, t - 8), (t - 8, t - 8)):
        pygame.draw.rect(surf, (196, 156, 124), (x + rx, y + ry, 2 * p, 2 * p))
    pygame.draw.rect(surf, (50, 32, 26), (x, y, t, t), p)


def draw_charred(surf, x, y):
    t, p = TILE, PIXEL_SIZE
    pygame.draw.rect(surf, (46, 42, 48), (x, y, t, t))
    for a, b, c, d in ((4, 8, 14, 16), (14, 16, 10, 28), (20, 6, 28, 20)):
        pygame.draw.line(surf, (28, 26, 30), (x + a, y + b), (x + c, y + d), p)
    for dx, dy in ((22, 24), (7, 22), (16, 6)):
        pygame.draw.rect(surf, (120, 60, 40), (x + dx, y + dy, p, p))
    pygame.draw.rect(surf, (84, 78, 86), (x, y, t, p * 2))
    pygame.draw.rect(surf, (24, 22, 26), (x, y, t, t), p)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
