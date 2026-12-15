# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import pygame
import keybinds
from scenes.base import Scene
import ui
from ui import MenuButton, tr, draw_text, draw_glow, draw_check
from settings import (SCREEN_W, SCREEN_H, UI_PANEL, UI_PANEL_EDGE, UI_ACCENT, UI_TEXT_DIM,
                      UI_STAGE, UI_BTN_SHADOW)

CELL_H = 170
LEFT_CX = 400
BTN_W, BTN_H, BTN_PITCH = 380, 66, 86
BTN_Y0 = 238
CLEARED_COLOR = (96, 224, 190)


class PauseScene(Scene):
    APPEAR = 0.22

    def __init__(self, app, game):
        super().__init__(app)
        self.game = game
        self.t = 0.0
        self.raw = app.screen.copy()
        self.backdrop = ui.make_backdrop(app.screen)
        self.sel = 0

        x = LEFT_CX - BTN_W // 2
        items = [(tr("재개", "Resume"), self.resume),
                 (tr("설정", "Settings"), self.open_settings),
                 (tr("메인 화면으로", "Main menu"), lambda: app.goto("main_menu")),
                 (tr("종료", "Quit"), app.quit)]
        self.buttons = [MenuButton((x, BTN_Y0 + i * BTN_PITCH, BTN_W, BTN_H), label, fn, size=32)
                        for i, (label, fn) in enumerate(items)]
        self.tower = pygame.Rect(860, (SCREEN_H - 3 * CELL_H) // 2, 250, 3 * CELL_H)

    def resume(self):
        self.app.resume(self.game, fade=False)

    def open_settings(self):
        from scenes.options_menu import OptionsScene
        self.t = max(self.t, self.APPEAR)
        scene = OptionsScene(self.app, back_to=self, backdrop=self.backdrop)
        self.app.resume(scene, fade=False)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, keybinds.code("pause")):
                self.resume()
                return
            if event.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % len(self.buttons)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.buttons[self.sel].on_click()
                return
        elif event.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(event.pos):
                    self.sel = i
        for b in self.buttons:
            if b.handle_event(event):
                return

    def update(self, dt):
        self.t += dt
        for i, b in enumerate(self.buttons):
            b.selected = i == self.sel
            b.update(dt)

    def draw_tower(self, screen):
        t = self.tower
        cur = self.game.stage.number
        total = len(self.app.stages)
        pygame.draw.rect(screen, UI_BTN_SHADOW, t.move(0, 8), border_radius=16)
        pygame.draw.rect(screen, UI_PANEL, t, border_radius=16)

        for slot in range(3):
            floor = cur + 1 - slot
            cell = pygame.Rect(t.x, t.y + slot * CELL_H, t.w, CELL_H)
            inner = cell.inflate(-24, -16)
            is_cur = slot == 1
            if is_cur:
                draw_glow(screen, inner, UI_ACCENT, 40, 6)
                pygame.draw.rect(screen, UI_STAGE, inner, border_radius=12)
                pygame.draw.rect(screen, UI_ACCENT, inner, 2, border_radius=12)

            if 1 <= floor <= total:
                draw_text(screen, f"{floor}F", 40, UI_ACCENT if is_cur else UI_TEXT_DIM,
                          (cell.x + 30, cell.y + 26), anchor="topleft")
                if self.app.save.is_cleared(self.app.stages[floor - 1].file):
                    draw_check(screen, cell.right - 40, cell.y + 46, 11, CLEARED_COLOR)
            elif floor > total:
                draw_text(screen, tr("정상", "TOP"), 30, UI_TEXT_DIM, cell.center)
            else:
                pygame.draw.rect(screen, UI_BTN_SHADOW, inner, border_radius=12)
                screen.set_clip(inner.inflate(-6, -6))
                for gx in range(inner.x - inner.h, inner.right, 22):
                    pygame.draw.line(screen, (30, 38, 66), (gx, inner.bottom), (gx + inner.h, inner.y), 3)
                screen.set_clip(None)

        for k in (1, 2):
            y = t.y + k * CELL_H
            pygame.draw.rect(screen, UI_PANEL_EDGE, (t.x + 10, y - 3, t.w - 20, 6), border_radius=3)

        cur_inner = pygame.Rect(t.x, t.y + CELL_H, t.w, CELL_H).inflate(-24, -16)
        bw, bh = 92, 66
        ui.draw_blob(screen, cur_inner.centerx + 6, cur_inner.bottom - 3 - bh // 2, bw, bh, self.t)

        pygame.draw.rect(screen, UI_PANEL_EDGE, t, 4, border_radius=16)
        draw_text(screen, f"{cur} / {total}F", 24, UI_TEXT_DIM, (t.centerx, t.bottom + 30))

    def draw(self, screen):
        k = min(1.0, self.t / self.APPEAR)
        k = 1.0 - (1.0 - k) ** 3
        if k < 1.0:
            screen.blit(self.raw, (0, 0))
        self.backdrop.set_alpha(int(255 * k))
        screen.blit(self.backdrop, (0, 0))

        stage = self.game.stage
        draw_text(screen, tr("일시정지", "PAUSED"), 60, UI_ACCENT, (LEFT_CX, 158), shadow=True)
        sub = f'{tr("스테이지", "STAGE")} {stage.number}'
        if stage.name and stage.name != stage.file:
            sub += f"  ·  {stage.name}"
        draw_text(screen, sub, 24, UI_TEXT_DIM, (LEFT_CX, 208))

        for b in self.buttons:
            b.draw(screen)
        self.draw_tower(screen)
        draw_text(screen, tr("Esc 를 누르면 재개합니다", "Press Esc to resume"), 20, UI_TEXT_DIM,
                  (LEFT_CX, 620))
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
