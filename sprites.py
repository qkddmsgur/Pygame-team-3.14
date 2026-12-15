# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import pygame

GROUND_MOB = [
    "..K........K..",
    ".KrK..KK..KrK.",
    ".KrrKKrrKKrrK.",
    "KrRrrrrrrrrrrK",
    "KRrKKrrrrKKrrK",
    "KrKwwKrrKwwKrK",
    "KrrwkKrrKkwrrK",
    "KrrrrrrrrrrrrK",
    "KdrrKKKKKKrrdK",
    "KddrKwKwKwKrdK",
    ".KddddddddddK.",
    "..KK.KKKK.KK..",
]
GROUND_PAL = {"K": (44, 14, 40), "r": (206, 58, 92), "R": (244, 118, 138), "d": (140, 28, 70),
              "w": (255, 255, 255), "k": (30, 8, 28)}

AIR_MOB_UP = [
    "K............K",
    "KK..K....K..KK",
    "KpKKpK..KpKKpK",
    "KppppKKKKppppK",
    ".KppppppppppK.",
    "..KpwkppwkpK..",
    "...KppKKppK...",
    "....KpppppK...",
    ".....KKKKK....",
    "..............",
]
AIR_MOB_DOWN = [
    "..............",
    "....K....K....",
    "...KpK..KpK...",
    "..KpppKKpppK..",
    ".KppppppppppK.",
    "KppppwkppwkppK",
    "KpKKpKKKKpKKpK",
    "K..KKpppppKK.K",
    ".....KKKKK....",
    "..............",
]
AIR_PAL = {"K": (30, 14, 56), "p": (140, 84, 214), "w": (255, 255, 255), "k": (30, 8, 28)}

HEART = [
    ".KKK.KKK.",
    "KRRRKRRRK",
    "KRWRRRRRK",
    "KRRRRRRRK",
    ".KRRRRRK.",
    "..KRRRK..",
    "...KRK...",
    "....K....",
]
HEART_FULL = {"K": (70, 14, 34), "R": (236, 52, 78), "W": (255, 176, 186)}
HEART_EMPTY = {"K": (110, 90, 120), "R": (44, 32, 54), "W": (62, 48, 74)}
HEART_FLASH = {"K": (255, 255, 255), "R": (255, 255, 255), "W": (255, 255, 255)}

_cache = {}


def ascii_surface(rows, palette, size=None, flip=False):
    key = (id(rows), id(palette), size, flip)
    surf = _cache.get(key)
    if surf is None:
        h, w = len(rows), len(rows[0])
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                color = palette.get(ch)
                if color:
                    surf.set_at((x, y), color)
        if flip:
            surf = pygame.transform.flip(surf, True, False)
        if size:
            surf = pygame.transform.scale(surf, size)
        _cache[key] = surf
    return surf
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
