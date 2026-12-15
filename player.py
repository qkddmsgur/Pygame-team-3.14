# 플레이어: 이동, 점프, 슬라이딩, 중력, 타일 충돌, HP, 속성
# 화면에 보이는 몸 모양은 SlimeBody 담당. 여기는 충돌용 사각형 기준
#
# [적분 방식] 반암시적 오일러 (semi-implicit Euler)
#   v(t+dt) = v(t) + a * dt
#   x(t+dt) = x(t) + v(t+dt) * dt
#   속도를 먼저 갱신하고, 갱신된 속도로 위치를 옮기는 순서
#
# [프레임 독립 마찰]
#   v = v * damp ^ (dt * 60)
#   damp 는 1/60초 동안 남는 속도 비율. 지수에 dt*60 을 두어 FPS 가 달라도 같은 감속
import pygame
from pygame.math import Vector2
import elements
import audio
from settings import (PLAYER_W, PLAYER_H, SLIDE_H, SLIDE_BOOST_SPEED, SLIDE_ACCEL_MULT,
                      SLIDE_SPEED_MULT, SLIDE_DAMP_FAST, TUNNEL_SPEED_MULT, TUNNEL_ACCEL,
                      SLIDE_STILL_SPEED, FALL_OVERSPEED_DECEL,
                      GRAVITY, MAX_FALL_SPEED, RUN_ACCEL_GROUND, RUN_ACCEL_AIR,
                      MAX_RUN_SPEED, GROUND_DAMP, JUMP_SPEED, COYOTE_TIME, JUMP_BUFFER_TIME,
                      MAX_HP, INVULN_TIME, HURT_FLASH_TIME, KNOCKBACK_X, KNOCKBACK_Y, CLOUD_DRAG)
import keybinds
from player_fx import PlayerFxMixin
from slime import SlimeBody


def _float_palette(pal):
    # 색을 서서히 바꾸려면 소수점이 필요해서 float 로 변환
    result = {}
    for name, color in pal.items():
        result[name] = (float(color[0]), float(color[1]), float(color[2]))
    return result


def _hits_any(rect, tiles):
    # tiles 중 하나라도 겹치는지 확인
    for tile in tiles:
        if rect.colliderect(tile):
            return True
    return False


class Player(PlayerFxMixin):
    def __init__(self, start_pos, abilities=None):
        self.abilities = set(abilities or ())   # 이 스테이지에서 쓸 수 있는 능력
        self.w = PLAYER_W
        self.h = PLAYER_H
        self.rect = pygame.Rect(0, 0, PLAYER_W, PLAYER_H)
        self.pos = Vector2()      # 실수 좌표. Rect 는 정수만 저장 가능해서 따로 관리
        self.vel = Vector2()      # 속도 (px/s)
        self.on_ground = False
        self.still_slide = False  # 정지 상태에서 S 를 눌러 납작해진 상태
        self.sliding = False      # 충돌 상자가 낮은 상태
        self.facing = 1           # 바라보는 방향 (1 오른쪽, -1 왼쪽)
        self.coyote = 0.0         # 발판을 벗어난 뒤 점프 가능한 남은 시간
        self.jump_buffer = 0.0    # 미리 누른 점프 입력의 남은 시간
        self.contacts = {"floor": False, "ceil": False, "left": False, "right": False}
        self.impacts = []         # (법선x, 법선y, 충돌 속도). 몸 찌그러짐 연출용
        # 로프 정보 (Rope.apply 에서 채움)
        self.rope_dir = Vector2(0.0, -1.0)   # 앵커 방향 단위벡터
        self.rope_amt = 0.0                  # 0 이면 로프 없음, 클수록 팽팽함
        self.rope_launching = False          # 로프가 날아가는 중
        # HP / 피격
        self.hp = MAX_HP
        self.invuln = 0.0         # 남은 무적 시간
        self.hurt_flash = 0.0     # 피격 연출 세기 (1 -> 0)
        # 속성
        self.element = None       # None, 'F', 'W', 'A', 'I'
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        self.element_locked = False   # 보스 브레스 중에는 속성 변경 금지
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        self.params = elements.params(None)
        self.pal = _float_palette(elements.palette(None))
        self.fx = []              # 속성 이펙트 입자 목록
        self._fx_acc = {}         # 이펙트 생성 개수 누적값
        self.time = 0.0
        self.skill_cd = 0.0       # 스킬 남은 쿨타임
        self.skill_cd_total = 1.0
        self.pos.update(start_pos[0], start_pos[1])
        self.slime = SlimeBody(self)
        self.respawn(start_pos)

    def respawn(self, start_pos):
        # 시작 위치에서 처음 상태로 초기화
        self.w = PLAYER_W
        self.h = PLAYER_H
        self.rect.w = PLAYER_W
        self.rect.h = PLAYER_H
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        self.pos.update(start_pos[0], start_pos[1])
        self.vel.update(0, 0)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))
        self.on_ground = False
        self.sliding = False
        self.still_slide = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.rope_amt = 0.0
        self.impacts = []
        self.contacts = {"floor": False, "ceil": False, "left": False, "right": False}
        self.hp = MAX_HP
        self.invuln = 0.0
        self.hurt_flash = 0.0
        self.fx = []
        self._fx_acc = {}
        self.skill_cd = 0.0
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        self.set_element(None, instant=True)
        self.slime.snap(self)

    @property
    def center(self):
        # 몸 중심 좌표 (로프 시작점)
        return Vector2(self.pos.x + self.w / 2, self.pos.y + self.h / 2)

    def queue_jump(self):
        # 점프 키를 누른 순간 호출. 착지 직전에 눌러도 점프되게 잠깐 저장
        self.jump_buffer = JUMP_BUFFER_TIME

    def consume_impacts(self):
        # 쌓인 충돌 정보를 넘겨주고 비움
        result = self.impacts
        self.impacts = []
        return result

    # ---------- 피격 ----------
    def hurt(self, kx=0.0, ky=-1.0):
        # HP 1 감소 + 무적 시간 + 넉백. (kx, ky)는 튕기는 방향
        # 실제로 맞았으면 True
        if self.invuln > 0 or self.hp <= 0:
            return False
        self.hp -= 1
        self.invuln = INVULN_TIME
        self.hurt_flash = 1.0
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 넉백은 힘을 더하는 게 아니라 속도를 바로 덮어쓰는 방식
        if kx:
            self.vel.x = kx * KNOCKBACK_X
        if ky:
            self.vel.y = ky * KNOCKBACK_Y
            if ky < 0:
                self.on_ground = False
                self.coyote = 0.0
        return True

    def on_stomp(self, mob):
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        # 몹을 밟았을 때 호출. 속성별 추가 공격을 넣을 자리
        pass

    # ---------- 속성 ----------
    def set_element(self, element, instant=False):
        old = self.element
        self.element = element
        self.params = elements.params(element)    # 속성별 이동/점프/중력 배율
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        if instant:
            self.pal = _float_palette(elements.palette(element))
            return
        self._burst()
        if element is not None:
            audio.play_sfx("slime_element_change")
        self.on_element_changed(old, element)

    def on_element_changed(self, old, new):
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        # 속성별 특수 능력을 넣을 자리
        pass

    def draw_palette(self):
        # 지금 그릴 색 (피격 직후에는 흰색 쪽으로 번쩍임)
        pal = {}
        for name, c in self.pal.items():
            pal[name] = (int(c[0]), int(c[1]), int(c[2]))
        f = self.hurt_flash
        if f > 0.6:
            t = (f - 0.6) / 0.4 * 0.85
            for name, c in pal.items():
                # 선형 보간: c + (255 - c) * t
                pal[name] = (int(c[0] + (255 - c[0]) * t),
                             int(c[1] + (255 - c[1]) * t),
                             int(c[2] + (255 - c[2]) * t))
        return pal

    def _update_palette(self, dt):
        # 현재 색을 목표 색에 조금씩 접근시킴
        target = elements.palette(self.element)
        rate = min(1.0, 9.0 * dt)
        for name, cur in self.pal.items():
            tgt = target[name]
            self.pal[name] = (cur[0] + (tgt[0] - cur[0]) * rate,
                              cur[1] + (tgt[1] - cur[1]) * rate,
                              cur[2] + (tgt[2] - cur[2]) * rate)

    # ---------- 슬라이딩 ----------
    def _can_stand(self, level):
        # 일어섰을 때 머리가 천장에 겹치는지 검사
        test = pygame.Rect(self.rect.x, self.rect.bottom - PLAYER_H, self.rect.w, PLAYER_H)
        return not _hits_any(test, level.solids_near(test))

    def _set_sliding(self, on):
        # 충돌 상자 높이 변경
        if on == self.sliding:
            return
        if on:
            new_h = SLIDE_H
        else:
            new_h = PLAYER_H
        self.pos.y += self.h - new_h    # 발 위치는 고정, 윗변만 이동
        self.h = new_h
        self.rect.h = new_h
        self.rect.y = round(self.pos.y)
        self.sliding = on
        if not on:
            self.still_slide = False

    def _set_slide_start(self, move):
        self._set_sliding(True)
        # 거의 멈춰 있고 방향 입력도 없으면 제자리에서 눌리기만 함
        if not move and abs(self.vel.x) < SLIDE_STILL_SPEED:
            self.vel.x = 0.0
            self.still_slide = True
            return
        self.still_slide = False

        # 진행 방향 결정. 속도 방향 우선, 정지 상태면 입력/바라보는 방향
        if self.vel.x > 0:
            d = 1
        elif self.vel.x < 0:
            d = -1
        else:
            d = move or self.facing
        self.facing = d

        # 진행 방향 속도 성분 (반대 방향이면 0)
        if self.vel.x * d > 0:
            cur = abs(self.vel.x)
        else:
            cur = 0.0
        run = MAX_RUN_SPEED * self.params["run_speed"]
        # 현재 속도, 최소 보장 속도, 달리기 속도 x 배율 중 가장 큰 값으로 시작
        target = max(cur, SLIDE_BOOST_SPEED, run * SLIDE_SPEED_MULT)
        self.vel.x = d * target

    # ---------- 매 프레임 갱신 ----------
    # [동작 순서] 입력 -> 타이머 -> 슬라이딩 -> 점프 -> 수평 속도 -> 중력
    #            -> X 이동 -> Y 이동 -> 접촉면 -> 속성 -> 몸 모양
    def update(self, dt, level, keys):
        key_down = bool(keys[keybinds.code("down")])
        # 오른쪽(1) - 왼쪽(1). 둘 다 누르면 0
        move = int(keys[keybinds.code("right")]) - int(keys[keybinds.code("left")])

        self._update_timers(dt)

        slide_active = self._update_slide(level, key_down, move)
        # 낮은 자세인데 일어설 수 없으면 통로 안
        in_tunnel = self.sliding and not self._can_stand(level)

        if move and not slide_active:
            self.facing = move

        self._update_jump(dt, level)
        self._update_run(dt, move, slide_active, in_tunnel)
        self._update_gravity(dt, level)

        # X축, Y축을 따로 이동시켜야 어느 면에 부딪혔는지 구분 가능
        self._move_x(dt, level)
        self._move_y(dt, level)
        self._check_contacts(level)

        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 속성 타일에 닿으면 속성 변경
        el = level.touching_element(self.rect)
        if el is not None and el != self.element and not self.element_locked:
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
            self.set_element(el)

        self.slime.update(dt, self, level)

    def _update_timers(self, dt):
        self.invuln = max(0.0, self.invuln - dt)
        self.skill_cd = max(0.0, self.skill_cd - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt / HURT_FLASH_TIME)
        self._update_palette(dt)
        self._update_fx(dt)

    def _update_slide(self, level, key_down, move):
        # 슬라이딩 조건: 능력 보유 + S 누름 + 로프 없음
        want = ("slide" in self.abilities and key_down and self.rope_amt <= 0
                and not self.rope_launching)

        if want and not self.sliding and self.on_ground:
            self._set_slide_start(move)
        elif want and self.sliding and self.still_slide and move and self.on_ground:
            # 제자리에서 눌린 상태로 A/D 입력 -> 그 방향으로 출발
            self._set_slide_start(move)
        elif self.sliding and not (want and self.on_ground):
            # 머리 위가 막혀 있으면 낮은 자세 유지
            if self._can_stand(level):
                self._set_sliding(False)

        # True 면 미끄러지는 중, sliding 만 True 면 기어가는 중
        return self.sliding and want

    def _update_jump(self, dt, level):
        # 코요테 타임: 발판을 벗어나도 잠깐은 점프 허용
        if self.on_ground:
            self.coyote = COYOTE_TIME
        else:
            self.coyote = self.coyote - dt
        self.jump_buffer -= dt

        if self.jump_buffer > 0 and self.coyote > 0:
            if not self.sliding or self._can_stand(level):
                self._set_sliding(False)
                # 점프는 위쪽 초기 속도를 주는 방식 (화면 y 는 아래가 +)
                #   최고점 시간 t = v0 / g      = 640 / 1800   = 약 0.36초
                #   최고 높이   h = v0^2 / (2g) = 640^2 / 3600 = 약 114px
                #   (기본 속성 기준)
                self.vel.y = -JUMP_SPEED * self.params["jump"]
                audio.play_sfx("slime_jump")
                self.jump_buffer = 0.0
                self.coyote = 0.0
                self.on_ground = False

    def _update_run(self, dt, move, slide_active, in_tunnel):
        P = self.params
        max_run = MAX_RUN_SPEED * P["run_speed"]
        tunnel_speed = max_run * TUNNEL_SPEED_MULT
        if in_tunnel:
            max_run = max(max_run, tunnel_speed)

        # 지상과 공중의 가속도를 다르게 설정. 공중은 작게 해서 스윙 관성 유지
        if self.on_ground:
            accel = RUN_ACCEL_GROUND * P["accel_ground"]
        else:
            accel = RUN_ACCEL_AIR * P["accel_air"]
        if slide_active:
            accel *= SLIDE_ACCEL_MULT

        # v = v + a * dt
        # 입력 방향 속도가 상한보다 작을 때만 가속. 스윙으로 얻은 속도를 깎지 않기 위함
        if move and self.vel.x * move < max_run:
            v = self.vel.x + move * accel * dt
            if v * move > max_run:
                v = move * max_run
            self.vel.x = v

        if slide_active and in_tunnel and not (self.still_slide and not move):
            # 통로 안: 마찰 없이 목표 속도까지 등가속
            if self.vel.x > 0:
                d = 1
            elif self.vel.x < 0:
                d = -1
            else:
                d = self.facing
            if self.vel.x * d < tunnel_speed:
                self.vel.x = d * min(tunnel_speed, abs(self.vel.x) + TUNNEL_ACCEL * dt)
        elif slide_active:
            # 슬라이딩 마찰: v = v * damp^(dt*60)
            self.vel.x *= (P["slide_damp"] or SLIDE_DAMP_FAST) ** (dt * 60)
        elif self.on_ground and (move == 0 or abs(self.vel.x) > max_run):
            # 지상 마찰: 입력이 없거나 상한 초과일 때만 적용
            self.vel.x *= (P["ground_damp"] or GROUND_DAMP) ** (dt * 60)

    def _update_gravity(self, dt, level):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 구름 안에서는 속도 전체에 저항 적용
        if level.in_cloud(self.rect):
            self.vel *= CLOUD_DRAG ** (dt * 60)
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

        # 중력 가속: vy = vy + g * dt
        self.vel.y += GRAVITY * self.params["gravity"] * dt
        # 낙하 속도 상한 초과 시 바로 자르지 않고 서서히 감속
        if self.vel.y > MAX_FALL_SPEED:
            self.vel.y = max(MAX_FALL_SPEED, self.vel.y - FALL_OVERSPEED_DECEL * dt)

    def _move_x(self, dt, level):
        # x = x + vx * dt
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        for tile in level.solids_near(self.rect):
            if self.rect.colliderect(tile):
                # 법선은 진행 방향의 반대
                if self.vel.x > 0:
                    nx = -1.0
                else:
                    nx = 1.0
                self.impacts.append((nx, 0.0, abs(self.vel.x)))
                if self.vel.x > 0:
                    self.rect.right = tile.left
                elif self.vel.x < 0:
                    self.rect.left = tile.right
                self.pos.x = float(self.rect.x)
                self.vel.x = 0.0       # 완전 비탄성 충돌 (반발 계수 0)

    def _move_y(self, dt, level):
        # y = y + vy * dt
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        self.on_ground = False
        for tile in level.solids_near(self.rect):
            if self.rect.colliderect(tile):
                if self.vel.y > 0:
                    ny = -1.0
                else:
                    ny = 1.0
                self.impacts.append((0.0, ny, abs(self.vel.y)))
                # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
                if self.vel.y > 0:
                    self.rect.bottom = tile.top
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.rect.top = tile.bottom
                self.pos.y = float(self.rect.y)
                self.vel.y = 0.0
                # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

    def _check_contacts(self, level):
        near = level.solids_near(self.rect)

        # 서 있을 때의 아주 작은 낙하는 반올림에 묻혀 충돌이 안 잡힘
        # -> 1px 아래를 따로 검사해서 on_ground 깜빡임 방지
        if not self.on_ground and self.vel.y >= 0:
            if _hits_any(self.rect.move(0, 1), near):
                self.on_ground = True
                self.vel.y = 0.0
                self.pos.y = float(self.rect.y)

        # 상하좌우로 1px 옮겨 보고 닿는 면 확인
        self.contacts = {
            "floor": self.on_ground,
            "ceil": _hits_any(self.rect.move(0, -1), near),
            "left": _hits_any(self.rect.move(-1, 0), near),
            "right": _hits_any(self.rect.move(1, 0), near),
        }

    # ---------- 그리기 ----------
    def draw(self, screen, offset_x):
        # 무적 시간에는 깜빡임
        visible = not (self.invuln > 0 and int(self.invuln * 18) % 2 == 1)
        pal = self.draw_palette()
        cfg = elements.ELEMENTS.get(self.element, {}).get("fx") or {}
        if visible:
            self._draw_glow(screen, offset_x, pal)
            crown = cfg.get("crown")
            if crown == "icicle":
                self._draw_icicle_crown(screen, offset_x, pal)
            elif crown:
                self._draw_crown(screen, offset_x, pal)
            self.slime.draw(screen, offset_x, self.facing, self.vel, pal)
        self._draw_fx(screen, offset_x, pal)
