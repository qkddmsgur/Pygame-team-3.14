# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import os
import pygame

BGM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "bgm")
BGM_FILES = {"main": "bgm_main.mp3", "stage": "bgm_stage39.mp3", "boss": "bgm_boss1.mp3"}
BOSS_STAGE_NUMBERS = (40,)
MENU_SCENES = ("MainMenuScene",)
BGM_FADE_MS = 700
_playing = None

SFX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sfx")
SFX_NAMES = (
    "maintitle_button_click", "maintitle_button_cursormove",
    "skill_fire", "skill_water", "skill_poison", "skill_ice",
    "slime_rope_shoot", "slime_rope_attach", "slime_element_change", "slime_jump",
    "dragon_breath", "dragon_roar", "enemy_death",
)
SKILL_SFX = {"F": "skill_fire", "W": "skill_water", "A": "skill_poison", "I": "skill_ice"}
_save = None
_sfx_cache = {}


def _clamp(v):
    return max(0.0, min(1.0, float(v)))


def master_volume(options):
    return _clamp(options.get("master_volume", 0.8))


def bgm_volume(options):
    return master_volume(options) * _clamp(options.get("bgm_volume", 0.7))


def se_volume(options):
    return master_volume(options) * _clamp(options.get("se_volume", 0.8))


def apply(options):
    try:
        pygame.mixer.music.set_volume(bgm_volume(options))
    except (pygame.error, AttributeError):
        pass


def stage_track(stage_number):
    return "boss" if stage_number in BOSS_STAGE_NUMBERS else "stage"


def track_for_scene(scene):
    name = type(scene).__name__
    if name in MENU_SCENES:
        return "main"
    if hasattr(scene, "stage") and hasattr(scene, "rope"):
        return stage_track(scene.stage.number)
    if name == "PauseScene":
        return track_for_scene(scene.game)
    if name == "OptionsScene":
        back = getattr(scene, "back_to", None)
        return track_for_scene(back) if back is not None else "main"
    return None


def play_bgm(options, track):
    global _playing
    if track == _playing:
        return
    _playing = track
    stop_sfx()
    path = os.path.join(BGM_DIR, BGM_FILES.get(track, ""))
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(bgm_volume(options))
        pygame.mixer.music.play(-1, fade_ms=BGM_FADE_MS)
    except (pygame.error, OSError, AttributeError):
        pass


def bind(save):
    global _save
    _save = save


def _sfx(name):
    if name not in _sfx_cache:
        try:
            _sfx_cache[name] = pygame.mixer.Sound(os.path.join(SFX_DIR, name + ".mp3"))
        except (pygame.error, OSError, AttributeError):
            _sfx_cache[name] = None
    return _sfx_cache[name]


def play_sfx(name):
    snd = _sfx(name)
    if snd is None:
        return
    try:
        options = _save.options if _save is not None else {}
        snd.set_volume(se_volume(options))
        snd.play()
    except (pygame.error, AttributeError):
        pass


def stop_sfx():
    try:
        pygame.mixer.stop()
    except (pygame.error, AttributeError):
        pass
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
