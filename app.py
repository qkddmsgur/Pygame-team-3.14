# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
# 앱 전체(창, 화면 전환, 저장 데이터, 마우스 커서)를 관리.
import pygame
import audio
import ui
from settings import SCREEN_W, SCREEN_H, FPS, BASE_DIR, LEVEL_DIR, SAVE_PATH
from save_data import SaveData
from stages import discover_stages


CURSOR_R = 10
CURSOR_SIZE = 44


def make_cursor_surface():
    # 파란 조준선 커서: 원 + 위/아래/왼/오른쪽으로 삐져나온 짧은 선 4개. 가운데가 클릭 지점.
    # 어두운 벽돌에서도 밝은 하늘에서도 보이도록 짙은 남색 테두리를 한 겹 깔았다.
    c = CURSOR_SIZE // 2
    surf = pygame.Surface((CURSOR_SIZE, CURSOR_SIZE), pygame.SRCALPHA)
    ticks = [((c, c - 6), (c, c - 18)), ((c, c + 6), (c, c + 18)),
             ((c - 6, c), (c - 18, c)), ((c + 6, c), (c + 18, c))]
    for color, width, extra in (((8, 28, 60), 2, 2), ((28, 160, 235), 2, 0)):
        pygame.draw.circle(surf, color, (c, c), CURSOR_R, width + extra)
        for a, b in ticks:
            pygame.draw.line(surf, color, a, b, width + extra)
    return surf


_RAW_MOUSE_GET_POS = pygame.mouse.get_pos
_ACTIVE_APP = None


def _logical_mouse_pos():
    app = _ACTIVE_APP
    pos = _RAW_MOUSE_GET_POS()
    if app is None:
        return pos
    return app._to_logical(pos)



class App:
    def __init__(self):
        global _ACTIVE_APP
        _ACTIVE_APP = self
        pygame.mouse.get_pos = _logical_mouse_pos
        pygame.init()
        pygame.display.set_caption("R.A.S - Rope Action Slime")
        self.save = SaveData(SAVE_PATH)
        audio.bind(self.save)
        self.fonts = ui.Fonts(BASE_DIR)
        ui.set_fonts(self.fonts)

        self._mouse_grabbed = None
        self.cursor_surf = make_cursor_surface()
        self.software_cursor = False
        self.cursor_mode = "default"
        self.screen = None
        self.window = None
        self.canvas = None
        self._view = None
        self._win_size = (0, 0)
        self._view_integer = True
        self._dest = None
        self.apply_display()
        self.clock = pygame.time.Clock()
        self.running = True

        self.stages = discover_stages(LEVEL_DIR)
        self.scene = None
        self.fade = 0.0
        self._fade_surf = pygame.Surface((SCREEN_W, SCREEN_H))
        self._fade_surf.fill((0, 0, 0))
        self.goto("main_menu")

    def _desktop_size(self):
        try:
            return pygame.display.get_desktop_sizes()[0]
        except (AttributeError, IndexError, pygame.error):
            info = pygame.display.Info()
            return info.current_w, info.current_h

    def apply_display(self):
        # 저장된 화면 설정에 맞춰 창을 다시 만든다. 게임은 항상 1280x704 화면(canvas)에 그리고,
        # 그것을 창 크기에 맞춰 비율을 지켜 늘려서 보여 준다 (남는 곳은 검은 띠). 글자는 늘리지 않고 실제 해상도로 따로 그림(ui.py).
        # fullscreen  전체 화면 (모니터 전체)
        # windowed    창 모드 (제목 줄이 있는 창, 끌어서 크기를 바꿀 수 있음)
        # borderless  테두리 없는 창 (제목 줄 없이 화면 전체를 덮는 창)
        mode = self.save.options.get("display_mode", "windowed")
        dw, dh = self._desktop_size()
        try:
            if mode == "fullscreen":
                self.window = pygame.display.set_mode((dw, dh), pygame.FULLSCREEN)
            elif mode == "borderless":
                self.window = pygame.display.set_mode((dw, dh), pygame.NOFRAME)
            else:
                k = max(1, int(min(dw * 0.92 / SCREEN_W, dh * 0.86 / SCREEN_H)))
                self.window = pygame.display.set_mode((SCREEN_W * k, SCREEN_H * k), pygame.RESIZABLE)
        except pygame.error:
            self.window = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.canvas = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
        self.screen = self.canvas
        self._layout()
        self.apply_mouse_lock()
        self.apply_cursor()

    def _layout(self):
        # 창 크기에 맞춰 게임 화면이 들어갈 영역(_view)을 다시 계산.
        surf = pygame.display.get_surface()
        if surf is not None:
            self.window = surf
        ww, wh = self.window.get_size()
        scale = min(ww / SCREEN_W, wh / SCREEN_H)
        vw, vh = max(1, int(SCREEN_W * scale)), max(1, int(SCREEN_H * scale))
        self._view = pygame.Rect((ww - vw) // 2, (wh - vh) // 2, vw, vh)
        self._win_size = (ww, wh)
        self._view_integer = (vw % SCREEN_W == 0 and vh % SCREEN_H == 0)
        self._dest = self.window.subsurface(self._view) if self._view.size != (SCREEN_W, SCREEN_H) else None
        self.window.fill((0, 0, 0))
        ui.setup_text_layer(self.canvas, self._view.size, vw / SCREEN_W)

    def _to_logical(self, pos):
        # 창 안 마우스 좌표 -> 게임 화면(1280x704) 좌표.
        v = self._view
        if v is None:
            return pos
        x = (pos[0] - v.x) * SCREEN_W / v.w
        y = (pos[1] - v.y) * SCREEN_H / v.h
        return (int(max(0, min(SCREEN_W - 1, x))), int(max(0, min(SCREEN_H - 1, y))))

    def apply_cursor(self):
        # 현재 커서 모드를 실제 마우스에 적용. 창을 다시 만들 때도 호출.
        mode = self.cursor_mode
        self.software_cursor = False
        try:
            if mode == "hidden":
                pygame.mouse.set_visible(False)
            elif mode == "crosshair":
                c = self.cursor_surf.get_width() // 2
                pygame.mouse.set_visible(True)
                pygame.mouse.set_cursor(pygame.cursors.Cursor((c, c), self.cursor_surf))
            else:
                pygame.mouse.set_visible(True)
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
        except (AttributeError, TypeError, pygame.error):
            if mode == "crosshair":
                pygame.mouse.set_visible(False)
                self.software_cursor = True
            else:
                pygame.mouse.set_visible(mode != "hidden")

    def desired_cursor_mode(self):
        # 지금 화면에 맞는 커서.
        # 게임 플레이 화면(GameScene)이 아니면 항상 기본 화살표: 메인 화면, 스테이지 선택, 설정, Esc 일시정지, 로딩, 컷신.
        # 플레이 중에는 로프 능력이 없으면(1~2스테이지) 숨김, 있으면 조준선 (단, 로프가 벽에 붙어 있는 동안은 숨김).
        scene = self.scene
        rope = getattr(scene, "rope", None)
        if rope is None or getattr(scene, "stage", None) is None:
            return "default"
        if not getattr(scene, "has_rope", False):
            return "hidden"
        if getattr(rope, "active", False):
            return "hidden"
        return "crosshair"

    def update_cursor(self):
        mode = self.desired_cursor_mode()
        if mode != self.cursor_mode:
            self.cursor_mode = mode
            self.apply_cursor()

    def draw_software_cursor(self):
        if self.software_cursor and self.cursor_mode == "crosshair" and pygame.mouse.get_focused():
            mx, my = pygame.mouse.get_pos()
            c = self.cursor_surf.get_width() // 2
            self.screen.blit(self.cursor_surf, (mx - c, my - c))

    def _want_mouse_lock(self):
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        # 가둬야 하는 상황인지: 설정이 켜져 있고, 지금 화면이 게임 플레이 중일 때만.
        scene = getattr(self, "scene", None)
        return bool(self.save.options.get("mouse_lock")) and bool(getattr(scene, "locks_mouse", False))

    def apply_mouse_lock(self):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # '마우스 가두기' 설정 + 현재 화면에 맞춰 마우스를 창 안에 가둠/풀어 줌.
        # 플레이 중이 아닌 화면(메인 화면, Esc 일시정지, 설정, 스테이지 선택 등)에서는 설정이 켜져 있어도 풀어 둠.
        want = self._want_mouse_lock()
        try:
            pygame.event.set_grab(want)
        except pygame.error:
            pass
        self._mouse_grabbed = want

    def present(self):
        # 그린 화면을 모니터에 내보냄: 게임 화면을 늘려 붙이고, 그 위에 글자를 실제 해상도로 얹음.
        surf = pygame.display.get_surface()
        if surf is not None and surf.get_size() != self._win_size:
            self._layout()
        v = self._view
        if self._dest is None:
            self.window.blit(self.canvas, v.topleft)
        else:
            scaler = pygame.transform.scale if self._view_integer else pygame.transform.smoothscale
            try:
                scaler(self.canvas, v.size, self._dest)
            except (ValueError, pygame.error):
                self.window.blit(scaler(self.canvas, v.size), v.topleft)
        ui.flush_text(self.window, v.topleft)
        pygame.display.flip()

    def refresh_stages(self):
        # levels 폴더를 다시 훑어 새 스테이지를 반영.
        self.stages = discover_stages(LEVEL_DIR)

    def goto(self, name, **kwargs):
        from scenes import SCENES
        self.scene = SCENES[name](self, **kwargs)
        self.fade = 1.0
        self.apply_mouse_lock()

    def resume(self, scene, fade=True):
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        # 이미 만들어 둔 화면 객체로 바꿈 (게임 일시정지 -> 설정 -> 다시 게임처럼 진행 상황을 유지해야 할 때).
        # fade=False 면 어두워졌다 밝아지는 전환 없이 바로 바뀜 (일시정지/설정처럼 같은 흐린 배경을 공유하는 화면끼리).
        self.scene = scene
        self.fade = 1.0 if fade else 0.0
        self.apply_mouse_lock()

    def apply_audio(self):
        # 설정의 볼륨(마스터/BGM)을 지금 재생 중인 소리에 적용.
        audio.apply(self.save.options)

    def update_bgm(self):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 지금 화면에 맞는 BGM 을 틀어 줌 (타이틀 / 1~39스테이지 / 40스테이지). 화면이 바뀔 때만 곡이 바뀜.
        track = audio.track_for_scene(self.scene)
        if track:
            audio.play_bgm(self.save.options, track)

    def quit(self):
        self.running = False
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
                continue
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                try:
                    event.pos = self._to_logical(event.pos)          # 창 좌표 -> 게임 화면 좌표
                except AttributeError:
                    pass
            if event.type == getattr(pygame, "WINDOWFOCUSGAINED", -1):
                self.apply_mouse_lock()                              # 창으로 돌아오면 다시 가둠
            self.scene.handle_event(event)

    def _draw_fade(self, dt):
        # 화면 전환 직후 서서히 밝아지는 효과
        if self.fade <= 0:
            return
        self.fade = max(0.0, self.fade - dt * 4.5)
        alpha = int(255 * self.fade)
        self._fade_surf.set_alpha(alpha)
        self.screen.blit(self._fade_surf, (0, 0))
        ui.dim_text((0, 0, 0), alpha)                                # 글자도 같이 적용

    def run(self):
        # [동작 순서] 시간 측정 -> 입력 -> 갱신 -> 커서/BGM/가두기 -> 그리기 -> 출력
        while self.running:
            # dt 상한 1/30초: 창이 멈췄다 돌아와도 물리가 튀지 않게 함
            dt = min(self.clock.tick(FPS) / 1000.0, 1 / 30)
            self._handle_events()
            self.scene.update(dt)
            self.update_cursor()
            self.update_bgm()
            if self._want_mouse_lock() != self._mouse_grabbed:
                self.apply_mouse_lock()
            self.scene.draw(self.screen)
            self._draw_fade(dt)
            # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
            self.draw_software_cursor()
            self.present()
        pygame.quit()
            # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
