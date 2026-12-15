import math
import random
import pygame
import audio
from scenes.base import Scene
from ui import tr, draw_text, text_size
from settings import SCREEN_W, SCREEN_H

PX = 4
LW, LH = SCREEN_W // PX, SCREEN_H // PX

WHITE = (252, 253, 255)
SHADE = (184, 210, 244)
GROUND_Y = 136

BTN_X, BTN_Y, BTN_W, BTN_H, BTN_PITCH = 140, 268, 344, 90, 104


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def build_sky():
    s = pygame.Surface((LW, LH))
    horizon = LH * 0.80
    for y in range(LH):
        t = min(1.0, y / horizon)
        t = round(t * 14) / 14
        pygame.draw.line(s, lerp_col((26, 86, 212), (128, 204, 250), t), (0, y), (LW, y))
    return s


def draw_cloud(surf, cx, base_y, w, h, seed):
    r = random.Random(seed)
    n = max(3, w // 9)
    puffs = []
    for i in range(n):
        u = (i + 0.5) / n
        pr = h * (0.30 + 0.42 * math.sin(math.pi * u)) * r.uniform(0.85, 1.1)
        puffs.append((cx - w / 2 + u * w, base_y - pr * 0.55 - 2, pr))
    base_h = max(3, h // 4)
    left = int(cx - w / 2 + 2)
    for px, py, pr in puffs:
        pygame.draw.circle(surf, SHADE, (int(px), int(py) + 2), int(pr))
    pygame.draw.rect(surf, SHADE, (left, int(base_y - base_h), w - 4, base_h))
    for px, py, pr in puffs:
        pygame.draw.circle(surf, WHITE, (int(px), int(py)), int(pr))
    pygame.draw.rect(surf, WHITE, (left, int(base_y - base_h - 1), w - 4, base_h - 1))


def make_cloud(w, h, seed):
    surf = pygame.Surface((w + 6, h + 6), pygame.SRCALPHA)
    draw_cloud(surf, (w + 6) // 2, h + 2, w, h, seed)
    return surf.convert_alpha()


def blit_cloud(dest, surf, cx, bottom_y):
    dest.blit(surf, (int(cx - surf.get_width() / 2), int(bottom_y - (surf.get_height() - 4))))


def leaf(s, x, y, ang, size, cols):
    dx, dy = math.cos(ang) * size, math.sin(ang) * size
    px, py = -dy * 0.45, dx * 0.45
    pygame.draw.polygon(s, cols[0], [(x - dx, y - dy), (x + px, y + py), (x + dx, y + dy), (x - px, y - py)])
    k = 0.62
    pygame.draw.polygon(s, cols[1], [(x - dx * k - 1, y - dy * k - 1), (x + px * k - 1, y + py * k - 1),
                                     (x + dx * k - 1, y + dy * k - 1), (x - px * k - 1, y - py * k - 1)])
    pygame.draw.line(s, cols[2], (x - dx * 0.5 - 1, y - dy * 0.5 - 1), (x + dx * 0.3 - 1, y + dy * 0.3 - 1))


LEAF_COLORS = (((34, 104, 62), (60, 150, 64), (120, 200, 80)),
               ((50, 130, 56), (110, 184, 62), (180, 222, 96)))


def bush(s, rng, x0, x1, y0, y1, n):
    for _ in range(n):
        leaf(s, rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, math.pi * 2),
             rng.uniform(4, 7), rng.choice(LEAF_COLORS))


def draw_flower(s, x, y):
    pygame.draw.line(s, (60, 140, 60), (x, y + 1), (x, y + 5))
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        pygame.draw.rect(s, (255, 255, 255), (x + dx - 1, y + dy - 1, 2, 2))
    pygame.draw.rect(s, (250, 200, 70), (x - 1, y - 1, 2, 2))


TOWER_CX = int(LW * 0.81)
TOWER_TOP, TOWER_BASE = 18, 144


def tower_half_width(y):
    return lerp(9.5, 30, (y - TOWER_TOP) / (TOWER_BASE - TOWER_TOP))


def draw_tower(s, rng):
    cx = TOWER_CX
    for y in range(TOWER_TOP, TOWER_BASE):
        h = tower_half_width(y)
        x0, x1 = int(cx - h), int(cx + h)
        pygame.draw.line(s, (206, 200, 226), (x0, y), (x1, y))
        pygame.draw.line(s, (166, 160, 196), (int(cx + h * 0.15), y), (x1, y))
        pygame.draw.line(s, (128, 122, 164), (x1 - 2, y), (x1, y))
    for _ in range(260):
        y = rng.randint(TOWER_TOP, TOWER_BASE - 1)
        h = tower_half_width(y)
        s.set_at((int(cx + rng.uniform(-h, h)), y), (182, 176, 208))
    ledges = [34, 52, 70, 88, 106, 124]
    for i, yb in enumerate(ledges):
        h = tower_half_width(yb) + 3
        x0, x1 = int(cx - h), int(cx + h)
        pygame.draw.polygon(s, (132, 126, 170), [(x0, yb + 3), (x1, yb + 8), (x1, yb + 12), (x0, yb + 7)])
        pygame.draw.polygon(s, (240, 236, 248), [(x0, yb - 2), (x1, yb + 3), (x1, yb + 8), (x0, yb + 3)])
        pygame.draw.polygon(s, (214, 208, 232), [(int(cx), yb + 0), (x1, yb + 3), (x1, yb + 8), (int(cx), yb + 5)])
        pygame.draw.line(s, (255, 255, 255), (x0, yb - 2), (x1, yb + 3))
        for off in (-0.5, 0.15):
            wx = int(cx + (off + 0.22 * (i % 2)) * tower_half_width(yb))
            wy = yb + 14
            pygame.draw.rect(s, (66, 60, 102), (wx - 1, wy, 3, 5))
            s.set_at((wx, wy - 1), (66, 60, 102))
    h = tower_half_width(TOWER_TOP) + 4
    x0 = int(cx - h)
    pygame.draw.rect(s, (228, 224, 240), (x0, TOWER_TOP - 6, int(2 * h), 8))
    pygame.draw.rect(s, (176, 170, 204), (int(cx + h * 0.3), TOWER_TOP - 6, int(h * 0.7), 8))
    for k in range(5):
        mx = x0 + k * (int(2 * h) - 3) // 4
        pygame.draw.rect(s, (228, 224, 240) if k < 3 else (176, 170, 204), (mx, TOWER_TOP - 11, 3, 6))
    pygame.draw.rect(s, (66, 60, 102), (int(cx) - 1, TOWER_TOP - 4, 3, 4))


def build_mid_back(rng):
    s = pygame.Surface((LW, LH), pygame.SRCALPHA)
    layers = (
        (104, 34, 0.034, 0.6, 0.11, 1.3, (112, 170, 224), (156, 204, 242), (92, 148, 208)),
        (126, 30, 0.047, 2.1, 0.13, 0.4, (64, 146, 186), (104, 186, 208), (50, 124, 166)),
        (140, 11, 0.040, 4.0, 0.15, 2.2, (62, 158, 102), (112, 196, 104), (46, 130, 92)),
    )
    for idx, (base, amp, f1, p1, f2, p2, body, light, dark) in enumerate(layers):
        if idx == 2:
            draw_tower(s, rng)
        prev = None
        for x in range(LW):
            ridge = base - amp * (1 - abs(math.sin(x * f1 + p1))) ** 1.4 + 3 * math.sin(x * f2 + p2)
            y = int(ridge)
            pygame.draw.line(s, body, (x, y), (x, LH))
            if prev is not None:
                slope = y - prev
                if slope < 0:
                    pygame.draw.line(s, light, (x, y), (x, y + 1 + min(5, -slope * 2)))
                elif slope > 0:
                    pygame.draw.line(s, dark, (x, y), (x, y + 1 + min(4, slope * 2)))
            prev = y
    for x0, x1 in ((70, 130), (190, 250)):
        for _ in range(14):
            pygame.draw.circle(s, (44, 112, 88), (rng.randint(x0, x1), rng.randint(131, 137)), rng.randint(3, 6))
    return s.convert_alpha()


def build_mid_front(rng):
    s = pygame.Surface((LW, LH), pygame.SRCALPHA)
    bands = ((GROUND_Y, (78, 168, 86)), (143, (110, 186, 70)), (152, (136, 200, 62)), (164, (158, 212, 58)))
    for i, (y0, col) in enumerate(bands):
        y1 = bands[i + 1][0] if i + 1 < len(bands) else LH
        pygame.draw.rect(s, col, (0, y0, LW, y1 - y0))
        if i > 0:
            for x in range(0, LW, 3):
                pygame.draw.line(s, col, (x, y0), (x, y0 - rng.randint(1, 2)))
    for _ in range(520):
        x, y = rng.randint(0, LW - 1), rng.randint(GROUND_Y + 2, LH - 1)
        s.set_at((x, y), (190, 232, 90) if rng.random() < 0.5 else (70, 150, 66))
    for x in range(0, LW, 2):
        pygame.draw.line(s, (96, 180, 76), (x, GROUND_Y), (x + rng.randint(-1, 1), GROUND_Y - rng.randint(2, 5)))

    bush(s, rng, -4, 30, 92, 150, 70)
    bush(s, rng, 288, 324, 100, 150, 60)
    bush(s, rng, 0, 40, 160, 180, 30)
    bush(s, rng, 40, 100, 166, 180, 24)
    bush(s, rng, 230, 320, 162, 180, 30)

    pygame.draw.polygon(s, (140, 116, 176), [(0, 146), (14, 140), (34, 144), (48, 154), (58, 176), (0, 176)])
    pygame.draw.polygon(s, (176, 152, 206), [(0, 146), (14, 140), (34, 144), (30, 148), (14, 145), (0, 151)])
    pygame.draw.polygon(s, (58, 44, 92), [(0, 146), (14, 140), (34, 144), (48, 154), (58, 176), (0, 176)], 1)
    pygame.draw.polygon(s, (140, 116, 176), [(320, 142), (300, 142), (286, 150), (279, 162), (274, 176), (320, 176)])
    pygame.draw.polygon(s, (176, 152, 206), [(320, 142), (300, 142), (286, 150), (292, 152), (302, 147), (320, 147)])
    pygame.draw.polygon(s, (58, 44, 92), [(320, 142), (300, 142), (286, 150), (279, 162), (274, 176), (320, 176)], 1)

    for fx, fy in ((60, 168), (80, 162), (26, 166), (100, 172), (250, 172), (272, 168), (190, 170),
                   (6, 134), (16, 118), (308, 125), (312, 164), (46, 158)):
        draw_flower(s, fx, fy)

    pygame.draw.polygon(s, (78, 48, 36), [(0, 0), (44, 0), (34, 5), (18, 16), (9, 32), (0, 52)])
    pygame.draw.polygon(s, (122, 82, 52), [(0, 0), (28, 0), (14, 8), (5, 22), (0, 34)])
    for _ in range(120):
        x = abs(rng.gauss(0, 55))
        y = rng.uniform(-2, 14 + 44 * math.exp(-x / 22))
        leaf(s, x, y, rng.uniform(0, math.pi * 2), rng.uniform(5, 8), rng.choice(LEAF_COLORS))
    return s.convert_alpha()


def draw_slime(low, cx, gy, w, h):
    for i in range(int(h)):
        k = i / h
        half = (w / 2) * math.sqrt(max(0.0, 1 - k * k))
        y = int(gy - 1 - i)
        pygame.draw.line(low, lerp_col((104, 150, 230), (186, 220, 255), k), (int(cx - half), y), (int(cx + half), y))
    pygame.draw.rect(low, (150, 200, 250), (int(cx - w * 0.32), int(gy - 6), int(w * 0.64), 3))
    pts = [(cx + (w / 2) * math.cos(math.pi * j / 40), gy - h * math.sin(math.pi * j / 40)) for j in range(41)]
    pygame.draw.polygon(low, (26, 34, 110), pts, 2)
    pygame.draw.ellipse(low, (238, 248, 255), (int(cx - w * 0.30), int(gy - h * 0.82), int(w * 0.30), int(h * 0.22)))
    pygame.draw.rect(low, (238, 248, 255), (int(cx - w * 0.38), int(gy - h * 0.55), 3, 3))


def draw_gull(low, x, y, flap):
    f = flap * 3
    x, y = int(x), int(y)
    for sgn in (-1, 1):
        pygame.draw.polygon(low, (250, 252, 255), [(x, y), (x + sgn * 4, y - 2 - f * 0.5),
                                                   (x + sgn * 11, y - 4 - f), (x + sgn * 11, y - 2 - f),
                                                   (x + sgn * 5, y + 1)])
        pygame.draw.line(low, (150, 164, 196), (x + sgn * 9, y - 3 - f), (x + sgn * 11, y - 3 - f))
    pygame.draw.rect(low, (250, 252, 255), (x - 2, y - 1, 5, 3))
    low.set_at((x + 3, y - 1), (250, 252, 255))


class MainMenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.t = 0.0
        self.selected = 0
        self.pressed = None
        self.actions = (self.start_game,
                        lambda: app.goto("options"),
                        app.quit)
        self.labels = (tr("시작", "Start"), tr("설정", "Settings"), tr("나가기", "Quit"))
        self.rects = [pygame.Rect(BTN_X, BTN_Y + i * BTN_PITCH, BTN_W, BTN_H) for i in range(3)]

        rng = random.Random(3)
        self.low = pygame.Surface((LW, LH)).convert()
        self.sky = build_sky().convert()
        self.mid_back = build_mid_back(rng)
        self.mid_front = build_mid_front(rng)

        far = ((60, 60, 1.5, 64, 16, 11), (205, 26, 1.8, 72, 20, 12), (300, 52, 1.2, 60, 18, 13),
               (185, 74, 1.0, 80, 18, 14), (120, 30, 2.0, 50, 12, 15))
        self.clouds = [(x, y, make_cloud(w, h, sd)) for x, y, _, w, h, sd in far]

        greens = ((64, 156, 60), (110, 200, 60), (36, 120, 60))
        self.blades = sorted(((rng.randint(0, LW), rng.randint(150, LH), rng.randint(3, 7),
                               rng.uniform(0, 6.28), rng.choice(greens)) for _ in range(140)),
                             key=lambda b: b[1])
        self.title = self.build_title()

    def build_title(self):
        text, size = "R.A.S", 112
        sub, sub_size = "Rope Action Slime", 30
        tw, _ = text_size(text, size)
        W, H = max(tw + 180, 460), 210
        cx, cy = W // 2, 100
        self.title_anchor, self.title_tw = (cx, cy), tw
        surf = pygame.Surface((W, H), pygame.SRCALPHA)

        rect = pygame.Rect(cx - (tw + 110) // 2, cy + 14, tw + 110, 84)
        pygame.draw.arc(surf, (244, 226, 150), rect, 3.3, 6.28, 4)
        pygame.draw.arc(surf, (244, 226, 150), rect, 0.0, 0.8, 4)
        pygame.draw.arc(surf, (255, 246, 205), rect.inflate(-24, -10), 3.5, 6.0, 2)

        draw_text(surf, text, size, (30, 20, 76), (cx, cy + 9), shadow=False)
        for radius in (7, 5):
            for k in range(16):
                a = k * math.pi / 8
                draw_text(surf, text, size, (46, 30, 112),
                          (cx + int(math.cos(a) * radius), cy + int(math.sin(a) * radius)), shadow=False)
        fill = pygame.Surface((W, H), pygame.SRCALPHA)
        draw_text(fill, text, size, (255, 255, 255), (cx, cy), shadow=False)
        grad = pygame.Surface((W, H))
        for y in range(H):
            t = max(0.0, min(1.0, (y - (cy - 50)) / 100))
            pygame.draw.line(grad, lerp_col((255, 255, 255), (255, 214, 160), t), (0, y), (W, y))
        fill.blit(grad, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(fill, (0, 0))

        sx, sy = cx, cy + 70
        draw_text(surf, sub, sub_size, (30, 20, 76), (sx, sy + 3), shadow=False)
        for radius in (3, 2):
            for k in range(12):
                a = k * math.pi / 6
                draw_text(surf, sub, sub_size, (46, 30, 112),
                          (sx + int(math.cos(a) * radius), sy + int(math.sin(a) * radius)), shadow=False)
        draw_text(surf, sub, sub_size, (255, 246, 205), (sx, sy), shadow=False)
        return surf

    def button_at(self, pos):
        for i, rc in enumerate(self.rects):
            if rc.collidepoint(pos):
                return i
        return None

    def start_game(self):
        from scenes.cutscene import start_stage
        app = self.app
        app.refresh_stages()
        if not app.stages:
            return
        last = app.save.last_stage
        idx = next((i for i, st in enumerate(app.stages) if st.file == last), None)
        if idx is None:
            idx = next((i for i, st in enumerate(app.stages) if not app.save.is_cleared(st.file)), 0)
        start_stage(app, idx)

    def _select(self, i):
        if i != self.selected:
            self.selected = i
            audio.play_sfx("maintitle_button_cursormove")

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            i = self.button_at(event.pos)
            if i is not None:
                self._select(i)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pressed = self.button_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            i = self.button_at(event.pos)
            if i is not None and i == self.pressed:
                audio.play_sfx("maintitle_button_click")
                self.actions[i]()
            self.pressed = None
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self._select((self.selected - 1) % 3)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._select((self.selected + 1) % 3)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                audio.play_sfx("maintitle_button_click")
                self.actions[self.selected]()
            elif event.key == pygame.K_ESCAPE:
                self.app.quit()

    def update(self, dt):
        self.t += dt

    def draw_scenery(self, screen):
        low, t = self.low, self.t
        low.blit(self.sky, (0, 0))
        for x, y, surf in self.clouds:
            blit_cloud(low, surf, x, y)
        low.blit(self.mid_back, (0, 0))
        low.blit(self.mid_front, (0, 0))

        s = math.sin(t * 2.4)
        w, h = 52 * (1 + 0.045 * s), 32 * (1 - 0.07 * s)
        cx, gy = int(LW * 0.504), int(LH * 0.905)
        pygame.draw.ellipse(low, (86, 158, 58), (int(cx - w / 2 - 3), gy - 2, int(w + 6), 6))
        draw_slime(low, cx, gy, w, h)

        for x, y, bh, ph, col in self.blades:
            sway = round(math.sin(t * 2.0 + ph) * 1.2)
            pygame.draw.line(low, col, (x, y), (x + sway, y - bh))

        draw_gull(low, 225 + 22 * math.sin(t * 0.45), 38 + 5 * math.sin(t * 0.9 + 1), math.sin(t * 7))
        draw_gull(low, 205 + 16 * math.sin(t * 0.5 + 2), 52 + 4 * math.sin(t * 1.1), math.sin(t * 7 + 2))

        try:
            pygame.transform.scale(low, (SCREEN_W, SCREEN_H), screen)
        except (ValueError, pygame.error):
            screen.blit(pygame.transform.scale(low, (SCREEN_W, SCREEN_H)), (0, 0))

    def draw_sparkle(self, screen, cx, cy, size, phase):
        k = 0.55 + 0.45 * math.sin(self.t * 3.0 + phase)
        r = max(3, int(size * k))
        q = r * 0.25
        pts = [(cx, cy - r), (cx + q, cy - q), (cx + r, cy), (cx + q, cy + q),
               (cx, cy + r), (cx - q, cy + q), (cx - r, cy), (cx - q, cy - q)]
        pygame.draw.polygon(screen, (255, 226, 120), pts)
        pygame.draw.circle(screen, (255, 255, 240), (cx, cy), max(2, r // 4))

    @staticmethod
    def draw_icon(screen, kind, cx, cy):
        if kind == 0:
            pts = [(cx - 10, cy - 17), (cx - 10, cy + 17), (cx + 16, cy)]
            pygame.draw.polygon(screen, (126, 116, 160), pts)
            pygame.draw.polygon(screen, (66, 56, 104), pts, 3)
        elif kind == 1:
            col = (54, 44, 66)
            for k in range(8):
                a = k * math.pi / 4
                pygame.draw.line(screen, col, (cx + math.cos(a) * 10, cy + math.sin(a) * 10),
                                 (cx + math.cos(a) * 19, cy + math.sin(a) * 19), 7)
            pygame.draw.circle(screen, col, (cx, cy), 15)
            pygame.draw.circle(screen, (250, 236, 206), (cx, cy), 6)
        else:
            col = (54, 44, 66)
            pygame.draw.lines(screen, col, False, [(cx + 2, cy - 18), (cx - 16, cy - 18),
                                                   (cx - 16, cy + 18), (cx + 2, cy + 18)], 4)
            pygame.draw.line(screen, col, (cx - 6, cy), (cx + 16, cy), 4)
            pygame.draw.polygon(screen, col, [(cx + 20, cy), (cx + 9, cy - 9), (cx + 9, cy + 9)])

    def draw_button(self, screen, i, active, pressed):
        rect = self.rects[i]
        r = rect.move(0, 3 if pressed else (-3 if active else 0))
        pygame.draw.rect(screen, (24, 16, 56), rect.move(0, 7), border_radius=16)
        if active:
            pygame.draw.rect(screen, (255, 226, 128), r.inflate(10, 10), border_radius=20)
        pygame.draw.rect(screen, (44, 28, 92), r, border_radius=16)
        pygame.draw.rect(screen, (124, 90, 196), r.inflate(-6, -6), border_radius=13)
        inner = r.inflate(-16, -16)
        pygame.draw.rect(screen, (255, 246, 222) if active else (250, 236, 206), inner, border_radius=10)
        pygame.draw.rect(screen, (232, 212, 170), (inner.x + 3, inner.bottom - 14, inner.w - 6, 10), border_radius=5)
        for ox, oy, sx, sy in ((r.left + 8, r.top + 8, 1, 1), (r.right - 8, r.top + 8, -1, 1),
                               (r.left + 8, r.bottom - 8, 1, -1), (r.right - 8, r.bottom - 8, -1, -1)):
            pygame.draw.lines(screen, (226, 168, 52), False,
                              [(ox, oy + sy * 18), (ox, oy), (ox + sx * 18, oy)], 4)
        self.draw_icon(screen, i, r.x + 78, r.centery)
        draw_text(screen, self.labels[i], 44, (70, 44, 60), (r.centerx + 36, r.centery), shadow=False)

    def draw(self, screen):
        self.draw_scenery(screen)

        bob = int(3 * math.sin(self.t * 1.5))
        tx, ty = 338, 135
        ax, ay = self.title_anchor
        screen.blit(self.title, (tx - ax, ty - ay + bob))
        hw = self.title_tw // 2
        self.draw_sparkle(screen, tx + hw + 8, ty - 50 + bob, 18, 0.0)
        self.draw_sparkle(screen, tx + hw + 34, ty - 22 + bob, 11, 1.7)
        self.draw_sparkle(screen, tx - hw - 14, ty + 14 + bob, 12, 3.1)

        for i in range(3):
            self.draw_button(screen, i, i == self.selected, self.pressed == i)
