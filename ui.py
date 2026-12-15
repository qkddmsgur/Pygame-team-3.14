# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import os
import pygame
from pygame.math import Vector2
import pixel
from curves import smooth_closed, dome_points
from settings import UI_BTN, UI_BTN_HOVER, UI_BTN_EDGE, UI_BTN_SHADOW, UI_ACCENT, COLOR_TEXT

_FONTS = None


class Fonts:
    NAMES = ("malgungothic", "malgunbd", "nanumgothic", "nanumbarungothic", "applesdgothicneo",
             "applegothic", "notosanscjkkr", "notosanskr", "notosanscjk", "notosanscjksc",
             "gulim", "dotum", "nanumgothiccoding")

    def __init__(self, base_dir):
        self._cache = {}
        self.path = self._find(base_dir)
        self.korean = self.path is not None

    def _find(self, base_dir):
        folder = os.path.join(base_dir, "assets", "fonts")
        if os.path.isdir(folder):
            for fn in sorted(os.listdir(folder)):
                if fn.lower().endswith((".ttf", ".otf", ".ttc")):
                    return os.path.join(folder, fn)
        for name in self.NAMES:
            for bold in (True, False):
                try:
                    path = pygame.font.match_font(name, bold=bold)
                except Exception:
                    path = None
                if path:
                    return path
        return None

    def get(self, size):
        font = self._cache.get(size)
        if font is None:
            font = pygame.font.Font(self.path, size)
            self._cache[size] = font
        return font


def set_fonts(fonts):
    global _FONTS
    _FONTS = fonts


def fonts_korean():
    return _FONTS is not None and _FONTS.korean


def tr(ko, en):
    return ko if (_FONTS is not None and _FONTS.korean) else en


class _TextLayer:
    def __init__(self):
        self.canvas = None
        self.scale = 1.0
        self.on = False
        self.layer = None
        self.rects = []
        self.cache = {}


TEXT = _TextLayer()


def setup_text_layer(canvas, view_size, scale):
    TEXT.canvas, TEXT.scale = canvas, scale
    TEXT.on = scale > 1.001
    TEXT.layer = pygame.Surface(view_size, pygame.SRCALPHA) if TEXT.on else None
    TEXT.rects = []
    TEXT.cache = {}


def _hi_image(font, text, color):
    key = (id(font), text, tuple(color))
    img = TEXT.cache.get(key)
    if img is None:
        if len(TEXT.cache) > 600:
            TEXT.cache.clear()
        img = TEXT.cache[key] = font.render(text, True, color)
    return img


def _draw_text_hi(surface, text, size, color, pos, anchor, shadow):
    s = TEXT.scale
    font = _FONTS.get(max(1, int(round(size * s))))
    img = _hi_image(font, text, color)
    nrect = img.get_rect()
    setattr(nrect, anchor, (int(round(pos[0] * s)), int(round(pos[1] * s))))
    clip = surface.get_clip()
    nclip = pygame.Rect(int(clip.x * s), int(clip.y * s), int(clip.w * s) + 1, int(clip.h * s) + 1)
    TEXT.layer.set_clip(nclip)
    touched = nrect
    if shadow:
        srect = nrect.move(int(round(2 * s)), int(round(3 * s)))
        TEXT.layer.blit(_hi_image(font, text, (8, 10, 20)), srect)
        touched = nrect.union(srect)
    TEXT.layer.blit(img, nrect)
    TEXT.layer.set_clip(None)
    touched = touched.clip(nclip).clip(TEXT.layer.get_rect())
    if touched.w > 0 and touched.h > 0:
        TEXT.rects.append(touched)
    lr = pygame.Rect(0, 0, int(round(img.get_width() / s)), int(round(img.get_height() / s)))
    setattr(lr, anchor, pos)
    return lr


def dim_text(color, alpha):
    if not TEXT.on or alpha <= 0:
        return
    k = max(0, 255 - int(alpha))
    for r in TEXT.rects:
        TEXT.layer.fill((k, k, k, 255), r, special_flags=pygame.BLEND_RGBA_MULT)


def erase_text(rect):
    if not TEXT.on:
        return
    s = TEXT.scale
    TEXT.layer.fill((0, 0, 0, 0), pygame.Rect(int(rect.x * s) - 1, int(rect.y * s) - 1,
                                              int(rect.w * s) + 3, int(rect.h * s) + 3))


def flush_text(window, origin):
    if not TEXT.on:
        return
    ox, oy = origin
    for r in TEXT.rects:
        window.blit(TEXT.layer, (ox + r.x, oy + r.y), r)
        TEXT.layer.fill((0, 0, 0, 0), r)
    TEXT.rects = []


def draw_text(surface, text, size, color, pos, anchor="center", shadow=False):
    if TEXT.on and surface is TEXT.canvas:
        return _draw_text_hi(surface, text, size, color, pos, anchor, shadow)
    font = _FONTS.get(size)
    img = font.render(text, True, color)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        surface.blit(font.render(text, True, (8, 10, 20)), rect.move(2, 3))
    surface.blit(img, rect)
    return rect


def text_size(text, size):
    return _FONTS.get(size).size(text)


def make_gradient(size, top, bottom):
    w, h = size
    surf = pygame.Surface(size)
    for y in range(h):
        t = y / max(1, h - 1)
        color = (int(top[0] + (bottom[0] - top[0]) * t),
                 int(top[1] + (bottom[1] - top[1]) * t),
                 int(top[2] + (bottom[2] - top[2]) * t))
        pygame.draw.line(surf, color, (0, y), (w, y))
    return surf


def draw_blob(surface, cx, cy, w, h, t):
    n = 20
    pts = dome_points(cx, cy + h / 2, w / 2, h, n, h * 0.16)
    mid = Vector2(cx, cy + h * 0.1)
    out = []
    for i, p in enumerate(pts):
        a = 2 * math.pi * i / n
        k = 1.0 + 0.04 * math.sin(3 * a + t * 2.4) + 0.025 * math.sin(2 * a - t * 1.7)
        out.append(Vector2(mid.x + (p.x - mid.x) * k, mid.y + (p.y - mid.y) * k))
    poly = [(p.x, p.y) for p in smooth_closed(out, 3)]
    pixel.draw_slime_body(surface, poly, (0.0, 0.0), (t % 3.6) < 0.12)


class Button:

    def __init__(self, rect, label="", on_click=None, size=32, label_fn=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.label_fn = label_fn
        self.on_click = on_click
        self.size = size
        self.pressed = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.pressed = True
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = False
            if was_pressed and self.rect.collidepoint(event.pos):
                if self.on_click:
                    self.on_click()
                return True
        return False

    def draw(self, surface):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        down = self.pressed and hover
        r = self.rect.move(0, 3 if down else 0)
        pygame.draw.rect(surface, UI_BTN_SHADOW, self.rect.move(0, 5), border_radius=14)
        pygame.draw.rect(surface, UI_BTN_HOVER if hover else UI_BTN, r, border_radius=14)
        pygame.draw.rect(surface, UI_BTN_EDGE, r, 2, border_radius=14)
        text = self.label_fn() if self.label_fn else self.label
        draw_text(surface, text, self.size, COLOR_TEXT, r.center)


class ScrollView:
    MIN_THUMB = 44

    def __init__(self, view_rect, track_rect):
        self.view = pygame.Rect(view_rect)
        self.track = pygame.Rect(track_rect)
        self.content_h = 0
        self.offset = 0.0
        self.target = 0.0

    @property
    def max_scroll(self):
        return max(0, self.content_h - self.view.h)

    def _clamp(self, v):
        return max(0.0, min(float(self.max_scroll), v))

    def set_content_height(self, h):
        self.content_h = h
        self.offset = self._clamp(self.offset)
        self.target = self._clamp(self.target)

    def scroll_by(self, delta):
        self.target = self._clamp(self.target + delta)

    def scroll_to(self, value, instant=False):
        self.target = self._clamp(value)
        if instant:
            self.offset = self.target

    def update(self, dt):
        diff = self.target - self.offset
        if abs(diff) < 0.5:
            self.offset = self.target
        else:
            self.offset += diff * min(1.0, 16.0 * dt)

    def thumb_rect(self):
        if self.max_scroll <= 0:
            return None
        th = max(self.MIN_THUMB, int(self.track.h * self.view.h / self.content_h))
        th = min(th, self.track.h)
        travel = self.track.h - th
        ty = self.track.y + int(travel * (self.offset / self.max_scroll))
        return pygame.Rect(self.track.x, ty, self.track.w, th)

    def set_from_thumb_y(self, thumb_top, thumb_h):
        travel = self.track.h - thumb_h
        if travel <= 0:
            return
        frac = max(0.0, min(1.0, (thumb_top - self.track.y) / travel))
        self.offset = self.target = frac * self.max_scroll


def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_glow(surface, rect, color, alpha, grow=6):
    if alpha <= 1:
        return
    g = rect.inflate(grow * 2, grow * 2)
    tmp = pygame.Surface(g.size, pygame.SRCALPHA)
    pygame.draw.rect(tmp, (color[0], color[1], color[2], int(alpha)), tmp.get_rect(),
                     border_radius=g.h // 2)
    surface.blit(tmp, g.topleft)


def draw_pill(surface, rect, fill, edge, shadow=True, edge_w=2):
    radius = rect.h // 2
    if shadow:
        pygame.draw.rect(surface, UI_BTN_SHADOW, rect.move(0, 5), border_radius=radius)
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, edge, rect, edge_w, border_radius=radius)
    shine = pygame.Rect(rect.x + radius, rect.y + 4, max(1, rect.w - radius * 2), 2)
    pygame.draw.rect(surface, lerp_color(fill, (255, 255, 255), 0.22), shine, border_radius=1)


def draw_check(surface, cx, cy, size, color, width=3):
    pygame.draw.lines(surface, color, False,
                      [(cx - size, cy), (cx - size * 0.3, cy + size * 0.7), (cx + size, cy - size * 0.7)], width)


def make_backdrop(screen, dark=150, blur=8):
    snap = screen.copy()
    try:
        w, h = snap.get_size()
        small = pygame.transform.smoothscale(snap, (max(1, w // blur), max(1, h // blur)))
        snap = pygame.transform.smoothscale(small, (w, h))
    except (ValueError, pygame.error):
        pass
    veil = pygame.Surface(snap.get_size(), pygame.SRCALPHA)
    veil.fill((10, 14, 30, dark))
    snap.blit(veil, (0, 0))
    return snap


class MenuButton(Button):

    def __init__(self, rect, label="", on_click=None, size=32, label_fn=None, danger=False):
        super().__init__(rect, label, on_click, size, label_fn)
        self.danger = danger
        self.selected = False
        self.hot = 0.0

    def update(self, dt):
        target = 1.0 if self.selected else 0.0
        self.hot += (target - self.hot) * min(1.0, 14.0 * dt)

    def draw(self, surface):
        down = self.pressed and self.rect.collidepoint(pygame.mouse.get_pos())
        r = self.rect.move(0, 3 if down else 0)
        if self.danger:
            base, hi, edge, edge_hi = (86, 40, 64), (140, 58, 86), (170, 96, 122), (255, 140, 164)
        else:
            base, hi, edge, edge_hi = UI_BTN, UI_BTN_HOVER, UI_BTN_EDGE, UI_ACCENT
        pygame.draw.rect(surface, UI_BTN_SHADOW, self.rect.move(0, 5), border_radius=r.h // 2)
        draw_glow(surface, r, edge_hi, 70 * self.hot, 7)
        draw_pill(surface, r, lerp_color(base, hi, self.hot), lerp_color(edge, edge_hi, self.hot),
                  shadow=False)
        dot = int(6 * self.hot)
        if dot > 0:
            pygame.draw.circle(surface, edge_hi, (r.x + r.h // 2 + 4, r.centery), dot)
            pygame.draw.circle(surface, edge_hi, (r.right - r.h // 2 - 4, r.centery), dot)
        text = self.label_fn() if self.label_fn else self.label
        draw_text(surface, text, self.size, COLOR_TEXT, r.center)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
