# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import pygame
import audio
from pygame.math import Vector2
import sprites
from settings import (TILE, GRAVITY, MAX_FALL_SPEED, GROUND_MOB_SIZE, GROUND_MOB_SPEED,
                      AIR_MOB_SIZE, AIR_MOB_SPEED, AIR_MOB_RANGE, AIR_MOB_BOB, AIR_MOB_BOB_SPEED,
                      MOB_DEATH_TIME, MOB_HITBOX_SCALE)


class Mob:
    kind = "ground"

    def __init__(self, spec, size, default_speed):
        self.w, self.h = size
        self.speed = float(spec.get("speed") or default_speed)
        self.dir = -1 if spec.get("dir", -1) < 0 else 1
        rng = spec.get("range")
        self.range_px = float(rng) * TILE if rng else None
        self.origin_x = float(spec["x"])
        self.time = 0.0
        self.alive = True
        self.hit_flash = 0.0
        self.dying = 0.0
        self.rect = pygame.Rect(0, 0, self.w, self.h)
        self.pos = Vector2()

    @property
    def hitbox(self):
        w = max(1, round((self.rect.w - 4) * MOB_HITBOX_SCALE))
        h = max(1, round((self.rect.h - 4) * MOB_HITBOX_SCALE))
        hb = pygame.Rect(0, 0, w, h)
        if self.kind == "ground":
            hb.midbottom = (self.rect.centerx, self.rect.bottom - 2)
        else:
            hb.center = self.rect.center
        return hb

    def kill(self):
        if self.dying <= 0:
            self.dying = MOB_DEATH_TIME
            audio.play_sfx("enemy_death")

    def damage(self, amount=1):
        if self.dying > 0:
            return False
        self.hit_flash = 0.18
        self.kill()
        return True

    def _flashed(self, sprite):
        if self.hit_flash <= 0:
            return sprite
        img = sprite.copy()
        img.fill((190, 190, 190, 0), special_flags=pygame.BLEND_RGB_ADD)
        return img

    def _tick_dying(self, dt):
        self.dying -= dt
        if self.dying <= 0:
            self.alive = False

    def _check_range(self):
        if self.range_px is None:
            return
        off = self.rect.centerx - self.origin_x
        if abs(off) > self.range_px and off * self.dir > 0:
            self.dir = -self.dir

    def _draw_dying(self, screen, ox, sprite, bottom_anchor=True):
        u = 1.0 - max(0.0, self.dying) / MOB_DEATH_TIME
        w = int(self.w * (1.0 + 0.45 * u))
        h = max(2, int(self.h * (1.0 - 0.8 * u)))
        img = pygame.transform.scale(sprite, (w, h))
        img.set_alpha(int(255 * (1.0 - u * 0.9)))
        screen.blit(img, (self.rect.centerx - w // 2 + ox, self.rect.bottom - h))


class GroundMob(Mob):
    kind = "ground"

    def __init__(self, spec):
        super().__init__(spec, GROUND_MOB_SIZE, GROUND_MOB_SPEED)
        self.pos.update(spec["x"] - self.w / 2, spec["y"] - self.h)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))
        self.vel_y = 0.0
        self.on_ground = False

    # [동작 순서] 사망 연출 확인 -> 중력 -> X 이동/벽 -> Y 이동/바닥 -> 벽이나 낭떠러지면 방향 전환
    #  중력: vy = vy + g * dt (상한 MAX_FALL_SPEED)
    def update(self, dt, level):
        self.time += dt
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.dying > 0:
            self._tick_dying(dt)
            return
        self.vel_y = min(self.vel_y + GRAVITY * dt, MAX_FALL_SPEED)

        hit_wall = False
        self.pos.x += self.dir * self.speed * dt
        self.rect.x = round(self.pos.x)
        for t in level.solids_near(self.rect):
            if self.rect.colliderect(t):
                if self.dir > 0:
                    self.rect.right = t.left
                else:
                    self.rect.left = t.right
                self.pos.x = float(self.rect.x)
                hit_wall = True

        self.pos.y += self.vel_y * dt
        self.rect.y = round(self.pos.y)
        self.on_ground = False
        for t in level.solids_near(self.rect):
            if self.rect.colliderect(t):
                if self.vel_y > 0:
                    self.rect.bottom = t.top
                    self.on_ground = True
                else:
                    self.rect.top = t.bottom
                self.pos.y = float(self.rect.y)
                self.vel_y = 0.0

        if hit_wall:
            self.dir = -self.dir
        elif self.on_ground:
            front = self.rect.right + 3 if self.dir > 0 else self.rect.left - 3
            if not level.is_solid_at(front, self.rect.bottom + 3):
                self.dir = -self.dir
        self._check_range()

    def draw(self, screen, ox):
        sprite = sprites.ascii_surface(sprites.GROUND_MOB, sprites.GROUND_PAL,
                                       (self.w, self.h), flip=self.dir > 0)
        if self.dying > 0:
            self._draw_dying(screen, ox, sprite)
            return
        bob = 1 if int(self.time * 6) % 2 else 0
        screen.blit(self._flashed(sprite), (self.rect.x + ox, self.rect.y - bob))


class AirMob(Mob):
    kind = "air"

    def __init__(self, spec):
        super().__init__(spec, AIR_MOB_SIZE, AIR_MOB_SPEED)
        if self.range_px is None:
            self.range_px = AIR_MOB_RANGE * TILE
        self.base_y = float(spec["y"]) - self.h / 2
        self.phase = (spec["x"] * 0.013) % (2 * math.pi)
        self.pos.update(spec["x"] - self.w / 2, self.base_y)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))

    # [동작 순서] 사망 연출 확인 -> 좌우 이동 + 사인파 상하 이동 -> 벽이면 방향 전환
    #  y = base_y + A * sin(w * t + phase)
    def update(self, dt, level):
        self.time += dt
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.dying > 0:
            self._tick_dying(dt)
            return
        step = self.dir * self.speed * dt
        self.pos.x += step
        self.pos.y = self.base_y + math.sin(self.time * AIR_MOB_BOB_SPEED + self.phase) * AIR_MOB_BOB
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))
        if any(self.rect.colliderect(t) for t in level.solids_near(self.rect)):
            self.pos.x -= step
            self.rect.x = round(self.pos.x)
            self.dir = -self.dir
        self._check_range()

    def draw(self, screen, ox):
        frame = sprites.AIR_MOB_UP if int(self.time * 9) % 2 == 0 else sprites.AIR_MOB_DOWN
        sprite = sprites.ascii_surface(frame, sprites.AIR_PAL, (self.w, self.h), flip=self.dir > 0)
        if self.dying > 0:
            self._draw_dying(screen, ox, sprite)
            return
        screen.blit(self._flashed(sprite), (self.rect.x + ox, self.rect.y))


def make_mob(spec):
    return AirMob(spec) if spec["type"] == "air" else GroundMob(spec)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
