# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
from settings import (SKILL_COOLDOWN, COLOR_SLIME, COLOR_SLIME_DARK, COLOR_SLIME_EDGE, COLOR_SLIME_LIGHT,
                      COLOR_SLIME_SHINE, COLOR_EYE)

BASE_PALETTE = {"body": COLOR_SLIME, "dark": COLOR_SLIME_DARK, "edge": COLOR_SLIME_EDGE,
                "light": COLOR_SLIME_LIGHT, "shine": COLOR_SLIME_SHINE, "eye": COLOR_EYE,
                "white": (255, 255, 255)}

DEFAULT_PARAMS = {"run_speed": 1.0, "accel_ground": 1.0, "accel_air": 1.0, "jump": 1.0,
                  "gravity": 1.0, "ground_damp": None, "slide_damp": None}

ELEMENTS = {
    "F": {
        "ko": "불", "en": "Fire",
        "palette": {"body": (254, 112, 42), "dark": (214, 44, 34), "edge": (83, 2, 29),
                    "light": (250, 174, 65), "shine": (253, 227, 95), "eye": (83, 2, 29)},
        "tile": ((176, 48, 22), (255, 170, 50), (84, 18, 10)),
        "fx": {"glow": ((255, 130, 40), 54), "crown": True, "embers": 12},
        "run_speed": 1.12, "accel_ground": 1.25, "accel_air": 1.10,
        "special": None,
    },
    "W": {
        "ko": "물", "en": "Water",
        "palette": {"body": (58, 204, 253), "dark": (23, 98, 218), "edge": (3, 40, 120),
                    "light": (107, 238, 253), "shine": (178, 250, 252), "eye": (3, 31, 95)},
        "tile": ((34, 112, 196), (140, 220, 255), (14, 52, 110)),
        "fx": {"glow": ((80, 200, 255), 34), "stars": (3.0, "plus"), "drops": 4},
        "run_speed": 0.95, "accel_ground": 0.90, "accel_air": 1.35, "gravity": 0.82,
        "special": None,
    },
    "A": {
        "ko": "산성", "en": "Acid",
        "palette": {"body": (150, 218, 42), "dark": (72, 154, 64), "edge": (26, 68, 38),
                    "light": (207, 246, 75), "shine": (234, 253, 70), "eye": (26, 68, 38)},
        "tile": ((72, 134, 30), (196, 244, 96), (30, 62, 12)),
        "fx": {"glow": ((170, 235, 60), 38), "bubbles": 5.0},
        "run_speed": 0.90, "jump": 1.12, "ground_damp": 0.70, "slide_damp": 0.975,
        "special": None,
    },
    "I": {
        "ko": "얼음", "en": "Ice",
        "palette": {"body": (132, 220, 252), "dark": (52, 172, 252), "edge": (0, 68, 148),
                    "light": (176, 240, 252), "shine": (236, 252, 252), "eye": (12, 44, 84)},
        "tile": ((126, 194, 236), (240, 252, 255), (50, 100, 170)),
        "fx": {"glow": ((190, 240, 255), 25), "crown": "icicle", "stars": (4.7, "x"), "snow": 3.3},
        "run_speed": 1.10, "accel_ground": 0.45, "jump": 0.95,
        "ground_damp": 0.965, "slide_damp": 0.998,
        "special": None,
    },
}
ELEMENT_CHARS = tuple(ELEMENTS)


def params(element):
    out = dict(DEFAULT_PARAMS)
    out.update({k: v for k, v in ELEMENTS.get(element, {}).items() if k in DEFAULT_PARAMS})
    return out


def palette(element):
    out = dict(BASE_PALETTE)
    out.update(ELEMENTS.get(element, {}).get("palette", {}))
    return out


def name(element, korean):
    info = ELEMENTS.get(element)
    if info is None:
        return "-"
    return info["ko"] if korean else info["en"]


def skill_cooldown(element):
    return float(ELEMENTS.get(element, {}).get("skill", {}).get("cooldown") or SKILL_COOLDOWN)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
