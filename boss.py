# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import os
import random
import pygame
from pygame.math import Vector2
import elements
import audio
from ui import draw_text, tr, fonts_korean
from skills import Effect
from settings import (BASE_DIR, TILE, SCREEN_W, PIXEL_SIZE, BOSS_HP, BOSS_WIDTH_TILES, BOSS_INTRO_TIME,
                      BOSS_BREATHS_PER_CYCLE, BOSS_TELEGRAPH_TIME, BOSS_BREATH_TIME, BOSS_BREATH_GAP,
                      BOSS_REST_TIME, BOSS_RECOVER_TIME, BOSS_BREATH_RANGE, BOSS_BREATH_HALF_ANGLE,
                      BOSS_TILE_TIME, BOSS_DEATH_TIME, BOSS_BREATH_IMMUNE, COLOR_GOAL)

SPRITE_PATH = os.path.join(BASE_DIR, "assets", "boss.png")
MOUTH_FRAC = (0.075, 0.44)
AIM_LOCK_TIME = 0.5
ELEMENT_ORDER = ("F", "W", "A", "I")
PURPLE = ((160, 60, 230), (210, 110, 255), (90, 30, 150), (240, 190, 255))


def _ease_out(u):
    return 1.0 - (1.0 - u) ** 2


def _load_sprites(width_px):
    src = pygame.image.load(SPRITE_PATH).convert_alpha()
    q = PIXEL_SIZE
    w = max(q, int(width_px) // q * q)
    h = max(q, int(round(src.get_height() * w / src.get_width())) // q * q)
    small = pygame.transform.smoothscale(src, (w // q, h // q))
    base = pygame.transform.scale(small, (w, h))
    flip = pygame.transform.flip(base, True, False)
    tired = base.copy()
    tired.fill((125, 110, 150), special_flags=pygame.BLEND_RGB_MULT)
    tired_flip = pygame.transform.flip(tired, True, False)
    return {"base": base, "flip": flip, "tired": tired, "tired_flip": tired_flip}


class Boss:
    is_boss = True
    kind = "ground"

    def __init__(self, level, spec):
        self.spec = spec
        self.max_hp = float(spec.get("hp", BOSS_HP))
        self.hp = self.max_hp
        self.hp_trail = self.hp
        self.sprites = _load_sprites(float(spec.get("width", BOSS_WIDTH_TILES)) * TILE)
        w, h = self.sprites["base"].get_size()
        cx = float(spec.get("center_col", level.col_count / 2.0)) * TILE
        floor_y = (int(spec.get("floor_row", level.row_count - 3)) + 1) * TILE
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.midbottom = (int(cx), floor_y)
        self.door = spec.get("door")
        self.alive = True
        self.dying = 0.0
        self.hit_flash = 0.0
        self.deflect = 0.0
        self.time = 0.0
        self.state = "intro"
        self.timer = BOSS_INTRO_TIME
        self.shots_left = 0
        self.element = None
        self.last_element = None
        self.facing = -1
        self.aim = math.pi
        self.aim_locked = False
        self.breath_t = 0.0
        self.hit_player = False
        self.shield_shown = False
        self.parts = []
        self.dead_timer = 0.0
        self.defeated = False
        self.banner_time = 0.0

    @property
    def hitbox(self):
        hb = pygame.Rect(0, 0, int(self.rect.w * 0.88), int(self.rect.h * 0.92))
        hb.midbottom = self.rect.midbottom
        return hb

    @property
    def breath_active(self):
        return self.state == "breath"

    def update(self, dt, level):
        pass

    def kill(self):
        pass

    def damage(self, amount=1):
        if self.dying > 0 or self.state in ("dying", "dead"):
            return False
        if self.state != "rest":
            self.deflect = 0.22
            return False
        self.hp = max(0.0, self.hp - amount)
        self.hit_flash = 0.18
        if self.hp <= 0:
            self._start_dying()
        return True

    def mouth(self):
        fx = MOUTH_FRAC[0] if self.facing < 0 else 1.0 - MOUTH_FRAC[0]
        return Vector2(self.rect.x + fx * self.rect.w, self.rect.y + MOUTH_FRAC[1] * self.rect.h + self._bob())

    def _bob(self):
        if self.state == "rest":
            return 10.0 + math.sin(self.time * 1.6) * 2.0
        if self.state in ("dying", "dead"):
            return 0.0
        return math.sin(self.time * 2.2) * 3.0

    def _pick_element(self):
        choices = [e for e in ELEMENT_ORDER if e != self.last_element]
        self.element = random.choice(choices)
        self.last_element = self.element

    def _start_cycle(self):
        self.shots_left = BOSS_BREATHS_PER_CYCLE
        audio.play_sfx("dragon_roar")
        self._start_telegraph()

    def _start_telegraph(self):
        self._pick_element()
        self.state = "telegraph"
        self.timer = BOSS_TELEGRAPH_TIME
        self.aim_locked = False

    def _start_breath(self, scene):
        self.state = "breath"
        audio.play_sfx("dragon_breath")
        self.breath_t = 0.0
        self.hit_player = False
        self.shield_shown = False

    def _end_breath(self):
        self.shots_left -= 1
        if self.shots_left > 0:
            self.state = "gap"
            self.timer = BOSS_BREATH_GAP
        else:
            self.state = "rest"
            self.timer = BOSS_REST_TIME
            self.element = None

    def _start_dying(self):
        self.state = "dying"
        self.dying = 1.0
        self.dead_timer = BOSS_DEATH_TIME
        self.defeated = True

    def tick(self, dt, scene):
        self.time += dt
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.deflect = max(0.0, self.deflect - dt)
        self.banner_time = max(0.0, self.banner_time - dt)
        self.hp_trail += (self.hp - self.hp_trail) * min(1.0, 2.5 * dt)
        if self.hp_trail - self.hp < 0.02:
            self.hp_trail = self.hp
        player = scene.player

        if self.state not in ("breath", "dying", "dead") and not self.aim_locked:
            self.facing = -1 if player.center.x < self.rect.centerx else 1

        if self.state == "intro":
            self.timer -= dt
            if self.timer <= 0:
                self._start_cycle()
        elif self.state == "telegraph":
            self.timer -= dt
            self._telegraph_fx(dt)
            if self.timer <= AIM_LOCK_TIME and not self.aim_locked:
                m = self.mouth()
                d = player.center - m
                self.aim = math.atan2(d.y, d.x)
                self.aim_locked = True
            if self.timer <= 0:
                self._start_breath(scene)
        elif self.state == "breath":
            self.breath_t += dt
            self._breath_update(dt, scene)
            if self.breath_t >= BOSS_BREATH_TIME:
                self.aim_locked = False
                self._end_breath()
        elif self.state == "gap":
            self.timer -= dt
            if self.timer <= 0:
                self._start_telegraph()
        elif self.state == "rest":
            self.timer -= dt
            if random.random() < 0.15:
                m = self.mouth()
                self.parts.append([m.x, m.y, random.uniform(-20, 20), random.uniform(-50, -20), 0.6, 0.6, 5, PURPLE[2]])
            if self.timer <= 0:
                self.state = "recover"
                self.timer = BOSS_RECOVER_TIME
        elif self.state == "recover":
            self.timer -= dt
            if self.timer <= 0:
                self._start_cycle()
        elif self.state == "dying":
            self._dying_update(dt, scene)

        self._update_parts(dt, scene.level)

    def _update_parts(self, dt, level):
        for pt in self.parts:
            pt[0] += pt[2] * dt
            pt[1] += pt[3] * dt
            pt[4] -= dt
        self.parts = [pt for pt in self.parts if pt[4] > 0]

    def _telegraph_fx(self, dt):
        el = self.element
        pal = elements.palette(el)
        m = self.mouth()
        u = 1.0 - max(0.0, self.timer) / BOSS_TELEGRAPH_TIME
        cols = (pal["body"], pal["light"], pal["shine"])
        for _ in range(2):
            ang = random.uniform(0, 2 * math.pi)
            dist = random.uniform(50, 110)
            pos = m + Vector2(math.cos(ang), math.sin(ang)) * dist
            v = (m - pos) / 0.35
            self.parts.append([pos.x, pos.y, v.x, v.y, 0.35, 0.35, random.choice((4, 6, 8)), random.choice(cols)])

        if el == "F":
            if random.random() < 0.55 + 0.4 * u:
                life = random.uniform(0.5, 0.9)
                self.parts.append([m.x + random.uniform(-14, 14), m.y + random.uniform(-8, 6), random.uniform(-30, 30),
                                   random.uniform(-150, -70), life, life, random.choice((4, 6, 8)),
                                   random.choice((pal["body"], pal["light"], pal["shine"], pal["dark"]))])
        elif el == "W":
            if random.random() < 0.5 + 0.3 * u:
                ang = random.uniform(-math.pi, 0)
                sp = random.uniform(60, 130)
                life = random.uniform(0.45, 0.8)
                self.parts.append([m.x + random.uniform(-10, 10), m.y, math.cos(ang) * sp, math.sin(ang) * sp,
                                   life, life, random.choice((4, 6)), random.choice((pal["light"], pal["shine"]))])
            if random.random() < 0.25:
                ang = random.uniform(0, 2 * math.pi)
                d = random.uniform(24, 56)
                self.parts.append([m.x + math.cos(ang) * d, m.y + math.sin(ang) * d, 0.0, -10.0, 0.4, 0.4, 6, pal["shine"]])
        elif el == "A":
            if random.random() < 0.22 + 0.25 * u:
                life = random.uniform(0.8, 1.3)
                self.parts.append([m.x + random.uniform(-18, 18), m.y + random.uniform(-6, 8), random.uniform(-14, 14),
                                   random.uniform(-70, -35), life, life, random.choice((8, 10, 12)),
                                   random.choice((pal["light"], pal["shine"]))])
        elif el == "I":
            if random.random() < 0.5 + 0.3 * u:
                life = random.uniform(0.8, 1.3)
                self.parts.append([m.x + random.uniform(-44, 44), m.y + random.uniform(-44, -8), random.uniform(-22, 22),
                                   random.uniform(15, 55), life, life, random.choice((4, 6)),
                                   random.choice((pal["shine"], pal["light"], (255, 255, 255)))])

    def _front(self):
        u = min(1.0, self.breath_t / BOSS_BREATH_TIME)
        return BOSS_BREATH_RANGE * _ease_out(u)

    def _los_clear(self, level, a, b):
        d = b - a
        n = max(1, int(d.length() // 8))
        for i in range(3, n):
            p = a + d * (i / n)
            if level.is_solid_at(p.x, p.y):
                return False
        return True

    def _breath_update(self, dt, scene):
        lv = scene.level
        pal = elements.palette(self.element)
        m = self.mouth()
        half = math.radians(BOSS_BREATH_HALF_ANGLE)
        r = self._front()

        cells = set()
        a = -half
        while a <= half + 1e-6:
            ang = self.aim + a
            dx, dy = math.cos(ang), math.sin(ang)
            dist = 0.0
            while dist < r:
                dist += 8.0
                x, y = m.x + dx * dist, m.y + dy * dist
                if lv.is_solid_at(x, y):
                    cells.add((int(x // TILE), int(y // TILE)))
                    break
            a += math.radians(3.0)
        if cells:
            lv.temp_convert(sorted(cells), self.element, BOSS_TILE_TIME)

        p = scene.player
        v = p.center - m
        dist = v.length()
        if dist > 1.0:
            diff = abs((math.atan2(v.y, v.x) - self.aim + math.pi) % (2 * math.pi) - math.pi)
            inside = diff <= half + 24.0 / dist and dist <= r + 20.0
            if inside and self._los_clear(lv, m, p.center):
                if p.element == BOSS_BREATH_IMMUNE[self.element]:
                    if not self.shield_shown:
                        self.shield_shown = True
                        scene.skill_fx.append(ShieldFx(p, self.element))
                elif not self.hit_player:
                    if p.hurt(1.0 if v.x >= 0 else -1.0, -1.0):
                        self.hit_player = True

        speed = BOSS_BREATH_RANGE / BOSS_BREATH_TIME
        keys = (pal["body"], pal["light"], pal["shine"], pal["dark"])
        for _ in range(14):
            ang = self.aim + random.uniform(-half, half) * 0.96
            sp = speed * random.uniform(0.5, 1.05)
            life = random.uniform(0.3, 0.6)
            self.parts.append([m.x + random.uniform(-6, 6), m.y + random.uniform(-6, 6),
                               math.cos(ang) * sp, math.sin(ang) * sp, life, life,
                               random.choice((6, 8, 10, 14)), random.choice(keys)])

    def _dying_update(self, dt, scene):
        self.dead_timer -= dt
        for _ in range(3):
            x = self.rect.x + random.uniform(0.1, 0.9) * self.rect.w
            y = self.rect.y + random.uniform(0.1, 0.9) * self.rect.h
            life = random.uniform(0.4, 0.9)
            self.parts.append([x, y, random.uniform(-90, 90), random.uniform(-160, -20), life, life,
                               random.choice((4, 6, 8)), random.choice(PURPLE)])
        if self.dead_timer <= 0:
            self.state = "dead"
            self.dying = 999.0
            self.banner_time = 4.0
            for _ in range(90):
                ang = random.uniform(0, 2 * math.pi)
                sp = random.uniform(80, 420)
                life = random.uniform(0.5, 1.2)
                self.parts.append([self.rect.centerx + random.uniform(-80, 80), self.rect.centery + random.uniform(-50, 50),
                                   math.cos(ang) * sp, math.sin(ang) * sp - 60, life, life,
                                   random.choice((4, 6, 8, 10)), random.choice(PURPLE)])
            scene.on_boss_defeated(self)

    def _sprite(self):
        tired = self.state in ("rest", "dying")
        key = ("tired" if tired else "base") if self.facing < 0 else ("tired_flip" if tired else "flip")
        img = self.sprites[key]
        if self.hit_flash > 0:
            img = img.copy()
            img.fill((200, 200, 200, 0), special_flags=pygame.BLEND_RGB_ADD)
        return img

    def draw(self, screen, ox):
        if self.state == "dead":
            return
        img = self._sprite()
        x, y = self.rect.x + ox, self.rect.y + self._bob()
        if self.state in ("recover", "dying"):
            amp = 4.0 if self.state == "recover" else 7.0
            x += math.sin(self.time * 70) * amp
        if self.state == "dying":
            p = 1.0 - max(0.0, self.dead_timer) / BOSS_DEATH_TIME
            h = int(img.get_height() * (1.0 - 0.35 * p))
            img = pygame.transform.scale(img, (img.get_width(), max(1, h)))
            y = self.rect.bottom - h
            if p > 0.55:
                img.set_alpha(int(255 * (1.0 - (p - 0.55) / 0.45)))
            if int(self.time * 18) % 2 == 0:
                img = img.copy()
                img.fill((120, 120, 120, 0), special_flags=pygame.BLEND_RGB_ADD)
        screen.blit(img, (int(x), int(y)))
        if self.deflect > 0:
            pygame.draw.rect(screen, (225, 225, 255), self.hitbox.move(ox, 0), 2, border_radius=22)
        if self.state == "rest":
            cx, cy = self.rect.centerx + ox, self.rect.y + 22
            for k in range(3):
                a = self.time * 3.0 + k * 2.094
                sx, sy = cx + math.cos(a) * 46, cy + math.sin(a) * 10
                pygame.draw.circle(screen, (255, 226, 110), (int(sx), int(sy)), 5)
                pygame.draw.circle(screen, (255, 250, 200), (int(sx), int(sy)), 2)

    def draw_front(self, screen, ox):
        if self.state == "dead" and not self.parts:
            return
        m = self.mouth()
        if self.state == "telegraph" and self.element:
            pal = elements.palette(self.element)
            u = 1.0 - max(0.0, self.timer) / BOSS_TELEGRAPH_TIME
            rad = int(8 + 30 * u + math.sin(self.time * 14) * 2.5 * u)
            c = (int(m.x + ox), int(m.y))
            pygame.draw.circle(screen, pal["dark"], c, rad + 6)
            pygame.draw.circle(screen, pal["body"], c, rad)
            pygame.draw.circle(screen, pal["shine"], c, max(2, rad // 2))
            self._draw_mouth_decor(screen, c, pal, u, rad)
            if self.aim_locked and int(self.time * 16) % 2 == 0:
                self._draw_cone(screen, ox, m, pal["shine"], BOSS_BREATH_RANGE * 0.9)
        elif self.state == "breath" and self.element:
            pal = elements.palette(self.element)
            c = (int(m.x + ox), int(m.y))
            pygame.draw.circle(screen, pal["body"], c, 30)
            pygame.draw.circle(screen, pal["shine"], c, 16)
        for x, y, _, _, life, total, size, color in self.parts:
            s = max(2, int(size * (0.4 + 0.6 * life / total)))
            q = PIXEL_SIZE
            pygame.draw.rect(screen, color, (int(x // q) * q + ox, int(y // q) * q, s // q * q or q, s // q * q or q))

    def _draw_mouth_decor(self, screen, c, pal, u, rad):
        el, t = self.element, self.time
        cx, cy = c
        if el == "F":
            for k in range(5):
                a = -math.pi / 2 + (k - 2) * 0.42
                length = rad + 10 + 22 * u + math.sin(t * 18 + k * 1.7) * 7
                w = 0.30
                tip = (cx + math.cos(a) * length, cy + math.sin(a) * length)
                p1 = (cx + math.cos(a - w) * rad * 0.8, cy + math.sin(a - w) * rad * 0.8)
                p2 = (cx + math.cos(a + w) * rad * 0.8, cy + math.sin(a + w) * rad * 0.8)
                pygame.draw.polygon(screen, pal["light"] if k % 2 else pal["dark"], (p1, tip, p2))
                inner = (cx + math.cos(a) * (length * 0.62), cy + math.sin(a) * (length * 0.62))
                pygame.draw.polygon(screen, pal["shine"], (p1, inner, p2))
        elif el == "W":
            for k in range(4):
                a = k * math.pi / 2 + t * 0.8
                length = rad + 8 + 14 * u
                pygame.draw.line(screen, pal["shine"], (cx, cy),
                                 (cx + math.cos(a) * length, cy + math.sin(a) * length), 3)
        elif el == "I":
            for k in range(8):
                a = k * math.pi / 4 + t * 0.5
                length = rad + (16 if k % 2 == 0 else 9) + 10 * u
                end = (cx + math.cos(a) * length, cy + math.sin(a) * length)
                pygame.draw.line(screen, pal["shine"], (cx, cy), end, 2)
                if k % 2 == 0:
                    for sgn in (-1, 1):
                        b = a + sgn * 0.6
                        mid = (cx + math.cos(a) * (length - 7), cy + math.sin(a) * (length - 7))
                        pygame.draw.line(screen, pal["light"], mid,
                                         (mid[0] + math.cos(b) * 6, mid[1] + math.sin(b) * 6), 2)
        elif el == "A":
            for k in range(3):
                a = t * 2.4 + k * 2.094
                bx, by = cx + math.cos(a) * (rad + 8), cy + math.sin(a) * (rad + 8)
                r = int(5 + 3 * u)
                pygame.draw.circle(screen, pal["light"], (int(bx), int(by)), r, 2)
                pygame.draw.circle(screen, pal["shine"], (int(bx) - r // 3, int(by) - r // 3), 2)

    def _draw_cone(self, screen, ox, m, color, length):
        half = math.radians(BOSS_BREATH_HALF_ANGLE)
        pts = [(m.x + ox, m.y)]
        for k in range(9):
            ang = self.aim - half + 2 * half * k / 8
            pts.append((m.x + ox + math.cos(ang) * length, m.y + math.sin(ang) * length))
        pygame.draw.lines(screen, color, True, pts, 2)

    def draw_hud(self, screen):
        ko = fonts_korean()
        w, h = 560, 22
        x, y = (SCREEN_W - w) // 2, 16
        pygame.draw.rect(screen, (10, 8, 22), (x - 4, y - 4, w + 8, h + 8), border_radius=8)
        pygame.draw.rect(screen, (60, 30, 90), (x, y, w, h), border_radius=5)
        if self.hp_trail > self.hp:
            pygame.draw.rect(screen, (255, 235, 245), (x, y, int(w * self.hp_trail / self.max_hp), h), border_radius=5)
        if self.hp > 0:
            pygame.draw.rect(screen, (170, 60, 240), (x, y, int(w * self.hp / self.max_hp), h), border_radius=5)
            pygame.draw.rect(screen, (225, 140, 255), (x, y, int(w * self.hp / self.max_hp), h // 3), border_radius=5)
        pygame.draw.rect(screen, (150, 110, 200), (x, y, w, h), 2, border_radius=5)
        draw_text(screen, "BOSS", 20, (240, 220, 255), (x - 16, y + h // 2), anchor="midright", shadow=True)
        draw_text(screen, f"{math.ceil(self.hp)} / {int(self.max_hp)}", 18, (240, 230, 255), (x + w // 2, y + h // 2), shadow=True)

        msg, color = None, (255, 255, 255)
        if self.state in ("telegraph", "breath") and self.element:
            pal = elements.palette(self.element)
            need = BOSS_BREATH_IMMUNE[self.element]
            msg = tr(f"{elements.name(self.element, True)} 브레스!  {elements.name(need, True)} 속성이면 막을 수 있어요",
                     f"{elements.name(self.element, False)} breath!  Be {elements.name(need, False)} to block it")
            color = pal["shine"]
        elif self.state == "rest":
            msg = tr(f"지쳤다! 지금 공격하세요!  {max(0.0, self.timer):.1f}초", f"Exhausted! Attack now!  {max(0.0, self.timer):.1f}s")
            color = (255, 226, 110)
        elif self.state == "recover":
            msg = tr("보스가 일어난다!", "The boss is getting up!")
            color = (255, 160, 150)
        elif self.banner_time > 0 and self.state == "dead":
            msg = tr("보스를 쓰러뜨렸다! 문이 열렸어요", "Boss defeated! The door has opened")
            color = COLOR_GOAL
        if msg:
            draw_text(screen, msg, 28, color, (SCREEN_W // 2, y + h + 30), shadow=True)


class ShieldFx(Effect):
    DUR = 0.5

    def __init__(self, player, element):
        self.player = player
        self.pal = elements.palette(element)
        self.t = 0.0

    def update(self, dt, scene):
        self.t += dt
        if self.t >= self.DUR:
            self.alive = False

    def draw(self, screen, ox):
        u = self.t / self.DUR
        c = self.player.center
        pos = (int(c.x + ox), int(c.y))
        pygame.draw.circle(screen, self.pal["shine"], pos, int(24 + 22 * u), 3)
        pygame.draw.circle(screen, self.pal["body"], pos, int(18 + 34 * u), 2)


class DoorFx(Effect):
    DUR = 1.8

    def __init__(self, cells, door_rect):
        self.t = 0.0
        self.door = pygame.Rect(door_rect)
        self.parts = []
        for c, r in cells:
            for _ in range(14):
                life = random.uniform(0.5, 1.2)
                self.parts.append([c * TILE + random.uniform(0, TILE), r * TILE + random.uniform(0, TILE),
                                   random.uniform(-220, 20), random.uniform(-160, 60), life,
                                   random.choice(((112, 122, 156), (60, 68, 94), (92, 98, 122), (255, 240, 170)))])

    def update(self, dt, scene):
        self.t += dt
        for pt in self.parts:
            pt[3] += 700.0 * dt
            pt[0] += pt[2] * dt
            pt[1] += pt[3] * dt
            pt[4] -= dt
        self.parts = [pt for pt in self.parts if pt[4] > 0]
        if self.t >= self.DUR and not self.parts:
            self.alive = False

    def draw(self, screen, ox):
        u = min(1.0, self.t / self.DUR)
        pulse = 0.5 + 0.5 * math.sin(self.t * 9.0)
        glow = self.door.inflate(int(26 + 30 * pulse), int(26 + 30 * pulse)).move(ox, 0)
        pygame.draw.rect(screen, (255, 235, 150), glow, 3, border_radius=10)
        if u < 1.0:
            pygame.draw.rect(screen, (255, 255, 255), self.door.move(ox, 0), 2, border_radius=6)
        for x, y, _, _, life, color in self.parts:
            pygame.draw.rect(screen, color, (int(x) + ox, int(y), 5, 5))
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
