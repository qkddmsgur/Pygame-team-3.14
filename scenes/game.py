import math
import pygame
import keybinds
import audio
from scenes.base import Scene
from scenes.game_hud import HudMixin, HEART_POP_TIME, HUD_TEXT_SIZE, HUD_LINE_H
import ui
from ui import tr, draw_text
from abilities import abilities_for_stage, ability_name, ABILITIES
from level import Level
from mobs import make_mob
from boss import Boss, DoorFx
from player import Player
from rope import Rope
from camera import Camera
import elements
import skills
from gimmick_fx import GimmickFx
from settings import (TILE, SCREEN_W, SCREEN_H, PHYSICS_SUBSTEPS, ROPE_WHEEL_STEP, JELLY_LEVELS, MAX_HP,
                      STOMP_BOUNCE, STOMP_ZONE, DEATH_DELAY,
                      COLOR_BG, COLOR_TEXT, COLOR_PREVIEW, COLOR_PREVIEW_BAD, COLOR_GOAL, UI_TEXT_DIM,
                      UI_REWARD)


class GameScene(HudMixin, Scene):
    locks_mouse = True
    CLEAR_DELAY = 1.1

    def __init__(self, app, stage_index):
        super().__init__(app)
        self.stage_index = stage_index
        self.stage = app.stages[stage_index]
        app.save.set_last_stage(self.stage.file)
        self.level = Level(self.stage.path)
        self.camera = Camera(SCREEN_W, self.level.pixel_width)
        self.abilities = abilities_for_stage(app.stages, app.save, stage_index)
        self.has_rope = "rope" in self.abilities
        self.player = Player(self.level.player_start, self.abilities)
        jelly = max(0, min(len(JELLY_LEVELS) - 1, app.save.options.get("jelly", 1)))
        self.player.slime.softness = JELLY_LEVELS[jelly]
        self.rope = Rope()
        self.mobs = []
        self.boss = None
        self.level.keep_clear = lambda: [self.player.rect]
        self.skill_fx = []
        self.cleared = False
        self.clear_timer = 0.0
        self.new_ability = None
        self.first_clear = False
        self.dead = False
        self.dead_timer = 0.0
        self.time = 0.0
        self.last_hp = MAX_HP
        self.heart_pop = [0.0] * MAX_HP
        self.hud_surf = self._build_hud()
        self.flash_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.reset()

    def reset(self):
        self.level.reset_gimmicks()
        self.player.respawn(self.level.player_start)
        self.rope.release()
        audio.stop_sfx()
        self.camera.snap(self.player.rect)
        self.mobs = [make_mob(spec) for spec in self.level.mob_specs]
        self.boss = None
        self.player.element_locked = False
        if self.level.boss_spec:
            self.boss = Boss(self.level, self.level.boss_spec)
            self.mobs.append(self.boss)
        self.skill_fx = []
        self.cleared = False
        self.dead = False
        self.last_hp = self.player.hp
        self.heart_pop = [0.0] * MAX_HP

    def leave(self):
        self.app.goto("main_menu")

    def open_pause(self):
        from scenes.pause import PauseScene
        self.app.resume(PauseScene(self.app, self), fade=False)

    def next_stage(self):
        from scenes.cutscene import clear_cutscene_for
        key = clear_cutscene_for(self.app, self.stage, self.first_clear)
        if key:
            self.app.goto("cutscene", key=key, stage_index=self.stage_index)
            return
        nxt = self.stage_index + 1
        if nxt < len(self.app.stages):
            self.app.goto("loading", stage_index=nxt)
        else:
            self.leave()

    def mouse_world(self):
        return self.camera.screen_to_world(pygame.mouse.get_pos())

    # KEYDOWN 은 누른 순간 1번만 발생. 계속 누르는 키(이동 등)는 update 에서 get_pressed 로 확인
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == keybinds.code("pause"):
                self.open_pause()
            elif event.key == pygame.K_r:
                self.reset()
            elif event.key == keybinds.code("skill"):
                self.use_skill()
            elif event.key == keybinds.code("jump"):
                self.player.queue_jump()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.has_rope and not self.cleared and not self.dead:
                self.shoot_rope()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.rope.release()
        elif event.type == pygame.MOUSEWHEEL:
            self.rope.change_length(-event.y * ROPE_WHEEL_STEP)   # 휠 위: 줄 감기

    # ---------- 로프 발사 + 속성 기믹 ----------
    # [동작 순서] 조준 위치 확인 -> 레이캐스트 -> 기믹 블록이면 변환/먼지 효과 -> 아니면 로프 발사
    def shoot_rope(self):
        # 처음 닿는 것이 기믹 블록이면 로프는 붙지 않음
        # 속성이 맞으면 연결된 같은 블록을 한 번에 변환 (DFS, level.convert_cluster)
        p = self.player
        target = self.mouse_world()
        result = Rope.raycast(p.center, target, self.level)
        if result is not None:
            hit, _ = result
            rule = self.level.gimmick_at(hit.x, hit.y)
            if rule is not None:
                if p.element == rule["element"] and rule.get("rope", True):     # 스킬 전용 블록은 제외
                    cells = self.level.convert_cluster(hit.x, hit.y)
                    self.skill_fx.append(GimmickFx(p.center, hit, cells, p.element))
                else:                                      # 조건 불일치: 먼지 효과만
                    self.skill_fx.append(GimmickFx(p.center, hit, [], None))
                return
        self.rope.shoot(p.center, target, self.level)

    def use_skill(self):
        p = self.player
        if self.cleared or self.dead or p.element is None or p.skill_cd > 0:
            return
        fx = skills.cast(p.element, self)
        if fx:
            audio.play_sfx(audio.SKILL_SFX.get(p.element, ""))
            self.skill_fx.extend(fx)
            p.skill_cd_total = elements.skill_cooldown(p.element)
            p.skill_cd = p.skill_cd_total

    def _check_mobs(self):
        p = self.player
        for mob in self.mobs:
            if getattr(mob, "is_boss", False):
                continue
            if mob.dying > 0 or not p.rect.colliderect(mob.hitbox):
                continue
            hb = mob.hitbox
            stomp = p.vel.y > 0 and p.rect.bottom < hb.top + hb.h * STOMP_ZONE
            if stomp:
                mob.kill()
                p.vel.y = -STOMP_BOUNCE
                p.on_ground = False
                p.on_stomp(mob)
            else:
                p.hurt(1.0 if p.rect.centerx >= hb.centerx else -1.0, -1.0)

    def _check_spikes(self):
        p = self.player
        for hit, direction, _ in self.level.spikes:
            if p.rect.colliderect(hit):
                p.hurt(0.0, -1.0 if direction == "up" else 1.0)
                break

    def _check_hazard_blocks(self):
        p = self.player
        t = self.level.touching_hazard(p.rect)
        if t is None:
            return
        if p.rect.bottom <= t.top + 4:
            p.hurt(0.0, -1.0)
        elif p.rect.top >= t.bottom - 4:
            p.hurt(0.0, 1.0)
        else:
            p.hurt(1.0 if p.rect.centerx >= t.centerx else -1.0, -1.0)

    def on_boss_defeated(self, boss):
        door = boss.door
        if door:
            cells = self.level.open_door(int(door["col"]), int(door["row"]))
            self.skill_fx.append(DoorFx(cells, self.level.goal_rect))

    # [동작 순서]
    #  1. 타이머 갱신. 클리어/사망 상태면 연출만 하고 종료
    #  2. 로프 길이 조절
    #  3. 서브스텝 반복: 장력 적용 -> 플레이어 이동/충돌
    #  4. 줄 모양, 카메라, 스킬, 보스 갱신
    #  5. 임시 타일/언 구름 만료 처리. 앵커가 사라지면 로프 해제
    #  6. 몹 이동 -> 피격 판정
    #  7. 사망, 골인, 추락 확인
    def update(self, dt):
        self.time += dt
        for i in range(MAX_HP):
            self.heart_pop[i] = max(0.0, self.heart_pop[i] - dt)

        if self.cleared or self.dead:
            for _ in range(PHYSICS_SUBSTEPS):
                self.player.slime.update(dt / PHYSICS_SUBSTEPS, self.player, self.level)
            if self.dead:
                self.dead_timer -= dt
                if self.dead_timer <= 0:
                    self.reset()
            else:
                self.clear_timer -= dt
                if self.clear_timer <= 0:
                    self.next_stage()
            return

        keys = pygame.key.get_pressed()

        # 창 전환 등으로 버튼 떼기 이벤트를 놓친 경우 대비
        if self.rope.active and not pygame.mouse.get_pressed()[0]:
            self.rope.release()

        self.rope.reel(dt, keys, self.player.on_ground)
        # 서브스텝: dt 를 나눠 여러 번 계산
        #   dt 가 작을수록 스프링 적분이 안정적이고 벽 관통이 줄어듦
        sub_dt = dt / PHYSICS_SUBSTEPS
        for _ in range(PHYSICS_SUBSTEPS):
            self.rope.apply(self.player, sub_dt)
            vy_before = self.player.vel.y
            self.player.update(sub_dt, self.level, keys)
            if vy_before - self.player.vel.y > 300:            # 점프로 위쪽 속도가 급증 -> 로프 장력 감소 조절
                self.rope.soften(self.player)
        self.rope.update_visual(dt, self.player.center, self.level)
        self.camera.update(self.player.rect)

        for fx in list(self.skill_fx):
            fx.update(dt, self)
        self.skill_fx = [f for f in self.skill_fx if f.alive]

        if self.boss is not None:
            self.boss.tick(dt, self)
            self.player.element_locked = self.boss.breath_active
        reverted = self.level.update_temp(dt)
        if reverted and self.rope.active:
            anchor = (int(self.rope.anchor.x // TILE), int(self.rope.anchor.y // TILE))
            if anchor in reverted and not self.level.is_attachable_at(self.rope.anchor.x, self.rope.anchor.y):
                self.rope.release()

        melted = self.level.update(dt)
        if melted:
            if self.rope.active and (int(self.rope.anchor.x // TILE), int(self.rope.anchor.y // TILE)) in melted:
                self.rope.release()
            mid = pygame.math.Vector2(melted[0][0] * TILE + TILE // 2, melted[0][1] * TILE + TILE // 2)
            self.skill_fx.append(GimmickFx(mid, mid, melted, "W", beam=False))

        for mob in self.mobs:
            mob.update(dt, self.level)
        self.mobs = [m for m in self.mobs if m.alive]
        vy_before = self.player.vel.y
        self._check_mobs()
        self._check_spikes()
        self._check_hazard_blocks()
        if vy_before - self.player.vel.y > 300:                # 밟기/피격으로 위쪽 속도 급증
            self.rope.soften(self.player)

        if self.player.hp < self.last_hp:
            for i in range(self.player.hp, self.last_hp):
                self.heart_pop[i] = HEART_POP_TIME
        self.last_hp = self.player.hp
        if self.player.hp <= 0:
            self.dead = True
            self.dead_timer = DEATH_DELAY
            self.rope.release()
            self.player.rope_amt = 0.0
            return

        goal = self.level.goal_rect
        if goal is not None and self.player.rect.colliderect(goal):
            first_clear = not self.app.save.is_cleared(self.stage.file)
            self.first_clear = first_clear
            self.cleared = True
            self.clear_timer = self.CLEAR_DELAY
            self.rope.release()
            self.player.rope_amt = 0.0
            self.app.save.mark_cleared(self.stage.file)
            if self.stage_index + 1 < len(self.app.stages):
                self.app.save.set_last_stage(self.app.stages[self.stage_index + 1].file)
            if first_clear and self.stage.reward:
                self.new_ability = self.stage.reward
                self.clear_timer += 2.0

        if self.player.rect.top > self.level.pixel_height + 300:
            self.reset()

    # [그리기 순서] 배경/맵 -> 조준 표시 -> 몹 -> 로프 -> 플레이어 -> 효과 -> UI (뒤에 그린 것이 위)
    def draw(self, screen):
        p = self.player
        ox = self.camera.offset_x
        if p.hurt_flash > 0:
            ox += int(round(math.sin(self.time * 90) * 6 * p.hurt_flash))
        screen.fill(COLOR_BG)
        screen.blit(self.level.surface, (ox, 0))
        self.level.draw_melt(screen, ox, self.time)
        self.level.draw_temp(screen, ox, self.time)

        if (self.has_rope and self.app.save.options.get("aim_preview") and not self.rope.active
                and not self.cleared and not self.dead):
            result = Rope.raycast(p.center, self.mouse_world(), self.level)
            if result is not None:
                hit, attachable = result
                hx, hy = int(hit.x) + ox, int(hit.y)
                rule = self.level.gimmick_at(hit.x, hit.y)
                if rule is not None and p.element == rule["element"] and rule.get("rope", True):
                    pal = elements.palette(p.element)
                    pygame.draw.circle(screen, pal["shine"], (hx, hy), 8, 2)
                    pygame.draw.circle(screen, pal["body"], (hx, hy), 3)
                elif attachable:
                    pygame.draw.circle(screen, COLOR_PREVIEW, (hx, hy), 5, 1)
                else:
                    pygame.draw.line(screen, COLOR_PREVIEW_BAD, (hx - 5, hy - 5), (hx + 5, hy + 5), 2)
                    pygame.draw.line(screen, COLOR_PREVIEW_BAD, (hx - 5, hy + 5), (hx + 5, hy - 5), 2)

        for mob in self.mobs:
            mob.draw(screen, ox)
        self.rope.draw(screen, ox, p.center, p.draw_palette())
        p.draw(screen, ox)
        if self.boss is not None:
            self.boss.draw_front(screen, ox)
        for fx in self.skill_fx:
            fx.draw(screen, ox)

        if p.hurt_flash > 0:
            self.flash_surf.fill((255, 40, 40, int(95 * p.hurt_flash)))
            screen.blit(self.flash_surf, (0, 0))

        if self.hud_surf is not None:
            box, lines = self.hud_surf
            screen.blit(box, (8, 8))
            for k, line in enumerate(lines):
                draw_text(screen, line, HUD_TEXT_SIZE, COLOR_TEXT, (8 + 14, 8 + 9 + k * HUD_LINE_H), anchor="topleft")
        self._draw_hearts(screen)
        self._draw_skill_icon(screen)
        if self.boss is not None:
            self.boss.draw_hud(screen)
        if self.app.save.options.get("show_fps"):
            info = f"FPS {self.app.clock.get_fps():.0f}"
            if self.rope.active:
                info += f"  rope {self.rope.rest_length:.0f}  tension {self.rope.tension:.0f}"
            draw_text(screen, info, 20, UI_TEXT_DIM, (14, SCREEN_H - 10), anchor="bottomleft")

        if self.dead:
            draw_text(screen, tr("쓰러졌어요!", "DEFEATED"), 80, (255, 120, 130),
                      (SCREEN_W // 2, SCREEN_H // 2 - 20), shadow=True)
            draw_text(screen, tr("스테이지를 다시 시작합니다", "Restarting the stage"), 30, COLOR_TEXT,
                      (SCREEN_W // 2, SCREEN_H // 2 + 40))
        elif self.cleared:
            draw_text(screen, "STAGE CLEAR!", 96, COLOR_GOAL,
                      (SCREEN_W // 2, SCREEN_H // 2 - 40), shadow=True)
            if self.new_ability:
                info = ABILITIES.get(self.new_ability)
                name = ability_name(self.new_ability, ui.fonts_korean())
                key = info["key"] if info else ""
                draw_text(screen, tr("새 능력 획득: ", "New ability: ") + f"{name} ({key})", 40,
                          UI_REWARD, (SCREEN_W // 2, SCREEN_H // 2 + 36), shadow=True)
                desc = info.get("desc_ko" if ui.fonts_korean() else "desc_en", "") if info else ""
                if desc:
                    draw_text(screen, desc, 24, COLOR_TEXT, (SCREEN_W // 2, SCREEN_H // 2 + 78))
                draw_text(screen, tr("다음 스테이지부터 사용할 수 있어요", "Usable from the next stage"), 26,
                          COLOR_TEXT, (SCREEN_W // 2, SCREEN_H // 2 + 112))
