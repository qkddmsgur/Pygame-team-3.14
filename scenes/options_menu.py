# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import pygame
from scenes.base import Scene
import ui
from ui import tr, draw_text
from widgets import Checkbox, Slider, StepSlider, Dropdown, ColorButton
from settings import (SCREEN_W, SCREEN_H, UI_BG_TOP, UI_BG_BOTTOM, UI_ACCENT, UI_TEXT_DIM, COLOR_TEXT, UI_PANEL,
                      UI_PANEL_EDGE, UI_BTN, UI_BTN_HOVER, UI_BTN_EDGE)

RESET_COLORS = ((150, 52, 66), (190, 68, 84), (255, 150, 162))
BACK_COLORS = ((84, 90, 108), (110, 116, 138), (186, 192, 212))
MENU_COLORS = (UI_BTN, UI_BTN_HOVER, UI_BTN_EDGE)


class OptionsScene(Scene):
    def __init__(self, app, back_to=None, backdrop=None):
        super().__init__(app)
        self.back_to = back_to
        if backdrop is not None:
            backdrop.set_alpha(255)
            self.bg = backdrop
        else:
            self.bg = ui.make_gradient((SCREEN_W, SCREEN_H), UI_BG_TOP, UI_BG_BOTTOM)
        self.confirm_reset = False
        self.view = "main"
        opts = app.save.options

        W, GAP = 640, 20
        x0 = (SCREEN_W - W) // 2
        half = (W - GAP) // 2
        xr = x0 + half + GAP

        y = 130
        self.display_cell = pygame.Rect(x0, y, half, 50)
        modes = [("fullscreen", tr("전체 화면", "Fullscreen")), ("windowed", tr("창 모드", "Windowed")),
                 ("borderless", tr("테두리 없는 창", "Borderless"))]
        dd_w, dd_h = 164, 34
        self.dropdown = Dropdown((x0 + half - 12 - dd_w, y + (50 - dd_h) // 2, dd_w, dd_h), modes,
                                 get=lambda: opts["display_mode"], set_=self.set_display, size=19)
        self.fps_box = Checkbox((xr, y, half, 50), tr("FPS 표시", "Show FPS"),
                                lambda: opts["show_fps"], lambda v: self.set_flag("show_fps", v))
        y += 60
        self.lock_box = Checkbox((x0, y, half, 50), tr("커서 가두기", "Lock cursor"),
                                 lambda: opts["mouse_lock"], self.set_mouse_lock)
        self.rope_box = Checkbox((xr, y, half, 50), tr("로프 지점 표시", "Rope aim marker"),
                                 lambda: opts["aim_preview"], lambda v: self.set_flag("aim_preview", v))
        y += 60
        self.volume_button = ColorButton((x0, y, half, 50), tr("볼륨 설정", "Volume"), self.open_volume,
                                         MENU_COLORS, COLOR_TEXT, size=24)
        self.keys_button = ColorButton((xr, y, half, 50), tr("조작 키 설정", "Controls"), self.open_keys,
                                       MENU_COLORS, COLOR_TEXT, size=24)
        y += 60
        self.sliders = []
        sy = 170
        for key, label in (("master_volume", tr("마스터 볼륨", "Master volume")), ("bgm_volume", "BGM"),
                           ("se_volume", tr("효과음 (SE)", "SE"))):
            self.sliders.append(Slider((x0, sy, W, 44), label, (lambda k=key: opts[k]),
                                       (lambda v, k=key: self.set_volume(k, v)), on_release=app.save.save))
            sy += 60
        self.volume_back = ColorButton((x0, sy + 20, W, 50), tr("뒤로", "Back"), self.close_volume, BACK_COLORS,
                                       (246, 248, 252), size=28)
        names = [tr("단단함", "Firm"), tr("보통", "Normal"), tr("말랑함", "Jelly")]
        self.jelly = StepSlider((x0, y, W, 64), tr("슬라임 탄성", "Slime jiggle"), names,
                                lambda: opts["jelly"], self.set_jelly)
        y += 78
        self.reset_button = ColorButton((x0, y, W, 50), "", self.reset_progress, RESET_COLORS, (255, 240, 244), size=26,
                                        label_fn=lambda: (tr("정말 초기화할까요? 한 번 더 누르세요", "Really reset? Click again")
                                                          if self.confirm_reset else tr("진행 상황 초기화", "Reset progress")))
        self.back_button = ColorButton((x0, y + 62, W, 50), tr("뒤로", "Back"), self.back, BACK_COLORS, (246, 248, 252), size=28)

        self.widgets = [self.fps_box, self.lock_box, self.rope_box, self.volume_button, self.keys_button,
                        self.jelly, self.reset_button, self.back_button]
        self.volume_widgets = [*self.sliders, self.volume_back]

    def set_flag(self, key, value):
        self.app.save.options[key] = bool(value)
        self.app.save.save()

    def set_mouse_lock(self, value):
        self.set_flag("mouse_lock", value)
        self.app.apply_mouse_lock()

    def set_display(self, mode):
        if self.app.save.options["display_mode"] == mode:
            return
        self.app.save.options["display_mode"] = mode
        self.app.save.save()
        self.app.apply_display()

    def set_volume(self, key, value):
        self.app.save.options[key] = max(0.0, min(1.0, value))
        self.app.apply_audio()

    def open_volume(self):
        self.view = "volume"

    def close_volume(self):
        self.view = "main"
        self.app.save.save()

    def open_keys(self):
        from scenes.keys_menu import KeysScene
        self.app.resume(KeysScene(self.app, parent=self), fade=False)

    def set_jelly(self, index):
        self.app.save.options["jelly"] = index
        self.app.save.save()

    def reset_progress(self):
        if self.confirm_reset:
            self.app.save.reset_progress()
            self.confirm_reset = False
        else:
            self.confirm_reset = True

    def back(self):
        if self.back_to is not None:
            self.app.resume(self.back_to, fade=False)
        else:
            self.app.goto("main_menu")

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.view == "volume":
                self.close_volume()
            elif self.dropdown.open:
                self.dropdown.open = False
            else:
                self.back()
            return
        if self.view == "volume":
            for w in self.volume_widgets:
                if w.handle_event(event):
                    return
            return
        if self.dropdown.handle_event(event):
            self.confirm_reset = False
            return
        for w in self.widgets:
            if w.handle_event(event):
                if w is not self.reset_button:
                    self.confirm_reset = False
                return

    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        if self.view == "volume":
            draw_text(screen, tr("볼륨 설정", "Volume"), 54, UI_ACCENT, (SCREEN_W // 2, 72), shadow=True)
            for w in self.volume_widgets:
                w.draw(screen)
            draw_text(screen, tr("설정은 자동으로 저장됩니다", "Settings are saved automatically"), 19,
                      UI_TEXT_DIM, (SCREEN_W // 2, SCREEN_H - 30))
            return
        draw_text(screen, tr("설정", "Settings"), 54, UI_ACCENT, (SCREEN_W // 2, 72), shadow=True)
        pygame.draw.rect(screen, UI_PANEL, self.display_cell, border_radius=12)
        pygame.draw.rect(screen, UI_PANEL_EDGE, self.display_cell, 2, border_radius=12)
        draw_text(screen, tr("화면 설정", "Display"), 22, COLOR_TEXT,
                  (self.display_cell.x + 18, self.display_cell.centery), anchor="midleft")
        self.dropdown.draw(screen)
        for w in self.widgets:
            w.draw(screen)
        self.dropdown.draw_list(screen)
        draw_text(screen, tr("커서 가두기를 켜면 마우스가 창 밖으로 나갈 수 없어요 (풀려면 끄거나 Alt+Tab)",
                             "With cursor lock on, the mouse can't leave the window (turn it off or Alt+Tab)"),
                  19, UI_TEXT_DIM, (SCREEN_W // 2, SCREEN_H - 58))
        draw_text(screen, tr("설정은 자동으로 저장됩니다", "Settings are saved automatically"), 19,
                  UI_TEXT_DIM, (SCREEN_W // 2, SCREEN_H - 30))
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
