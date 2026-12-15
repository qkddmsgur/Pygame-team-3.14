# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVEL_DIR = os.path.join(BASE_DIR, "levels")
SAVE_PATH = os.path.join(BASE_DIR, "save.json")

SCREEN_W = 1280
SCREEN_H = 704
FPS = 120
TILE = 32
PIXEL_SIZE = 2
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

GRAVITY = 1800.0          # 중력 가속도 g (px/s^2), 아래 방향
MAX_FALL_SPEED = 1400.0   # 낙하 속도 상한 (타일 관통 방지)
PHYSICS_SUBSTEPS = 4      # 한 프레임을 나눠 계산하는 횟수 (로프 안정성, 터널링 방지)

# ---------- 플레이어 (충돌용 상자. 보이는 모양과는 별개) ----------
PLAYER_W, PLAYER_H = 36, 28
RUN_ACCEL_GROUND = 3200.0  # 지상 가속도 (px/s^2)
RUN_ACCEL_AIR = 900.0      # 공중 가속도. 스윙 조작감에 큰 영향
MAX_RUN_SPEED = 380.0      # 입력으로 낼 수 있는 최대 수평 속도
GROUND_DAMP = 0.80         # 지상 마찰 (1/60초당 남는 속도 비율)
JUMP_SPEED = 640.0
COYOTE_TIME = 0.10         # 발판을 벗어난 뒤 점프 허용 시간(초)
JUMP_BUFFER_TIME = 0.10    # 착지 전에 누른 점프를 기억하는 시간(초)

# ---------- 슬라이딩 (능력 획득 후, 로프 없을 때 S) ----------
SLIDE_H = 14               # 슬라이딩 중 충돌 상자 높이
SLIDE_BOOST_SPEED = 520.0  # 슬라이딩 시작 최소 속도
SLIDE_ACCEL_MULT = 0.10    # 슬라이딩 중 입력 가속도 배율
SLIDE_DAMP = 0.988         # 슬라이딩 마찰 (1에 가까울수록 오래 미끄러짐)

# ---------- 로프 (물리) ----------
ROPE_LAUNCH_TIME = 0.1     # 로프 사출 시간
ROPE_MAX_LEN = 560.0       # 발사 최대 거리
ROPE_MIN_LEN = 40.0        # 줄 최소 길이
ROPE_INIT_SLACK = 0.75     # 휴지 길이 = 거리 * 이 값 (작을수록 처음에 세게 당김)
ROPE_STIFFNESS = 38.0      # 스프링 상수 k
ROPE_DAMPING = 2.8         # 감쇠 계수 c
ROPE_REEL_SPEED = 260.0    # 줄 감기/풀기 속도 (px/s)
ROPE_WHEEL_STEP = 30.0     # 휠 한 칸당 길이 변화

# ---------- 로프 (곡선 표현) ----------
ROPE_NODES = 16            # 줄을 이루는 점 개수
ROPE_VIS_GRAVITY = 1400.0  # 장력이 없을 때의 처짐 정도
ROPE_VIS_DAMP = 0.985      # 줄 흔들림 감쇠
ROPE_W_SLACK = 14.0        # 장력 최소일 때 줄 굵기
ROPE_W_TAUT = 7.0          # 장력 최대일 때 줄 굵기
ROPE_FULL_TENSION = 160.0  # 장력 최대로 보는 늘어난 길이
ROPE_FLARE = 22.0          # 앵커 쪽에서 줄이 퍼지는 정도
ROPE_FLARE_LEN = 14.0      # 퍼짐이 사라지는 거리(px)

# ---------- 슬라임 몸체 ----------
SLIME_POINTS = 22          # 몸 윤곽 점 개수
SLIME_MARGIN = 3.0         # 충돌 상자보다 살짝 크게 (벽에 닿으면 눌려 보임)
SLIME_BASE_ROUND = 5.0     # 돔 바닥의 둥근 정도
SLIME_K = 1100.0           # 모양 복원 스프링 상수
SLIME_C = 26.0             # 감쇠 계수 (작을수록 오래 출렁임)
SLIME_SMOOTH = 260.0       # 이웃 점끼리 당기는 힘
SLIME_MAX_DEV = 36.0       # 목표 모양에서 벗어날 수 있는 최대 거리
SQUASH_K = 260.0           # 찌그러짐 복원 스프링 상수
SQUASH_C = 13.0
SLIME_IMPACT_GAIN = 0.0075  # 충돌 속도 -> 찌그러짐 세기
SLIME_IMPACT_MIN = 140.0    # 이보다 약한 충돌은 무시
SLIME_STRETCH_PER_SPEED = 0.00022  # 속도에 비례해 늘어나는 비율
SLIME_STRETCH_MAX = 0.35
SLIME_FLAT_SPEED = 18.0    # 납작해지고 돌아오는 속도
# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
SLIME_FLAT_SX = 1.28
SLIME_FLAT_SY = 0.50
SLIME_TIP_LENGTH = 22.0
SLIME_TIP_TAPER = 0.66
SLIME_TIP_REACH = 16.0
JELLY_LEVELS = (1.6, 1.0, 0.55)

CAMERA_LEFT_RATIO = 0.40
CAMERA_RIGHT_RATIO = 0.60

COLOR_SLIME = (64, 156, 255)
COLOR_SLIME_DARK = (34, 98, 222)
COLOR_SLIME_EDGE = (14, 34, 112)
COLOR_SLIME_LIGHT = (150, 214, 255)
COLOR_SLIME_SHINE = (232, 247, 255)
COLOR_EYE = (10, 12, 24)
COLOR_EYE_SHINE = (255, 255, 255)

COLOR_BG = (22, 24, 36)
COLOR_STICKY = (92, 98, 122)
COLOR_STICKY_MORTAR = (56, 60, 80)
COLOR_STICKY_TOP = (134, 142, 170)
COLOR_SLICK = (40, 44, 62)
COLOR_SLICK_EDGE = (22, 26, 42)
COLOR_SLICK_STRIPE = (60, 68, 94)
COLOR_SLICK_RIVET = (112, 122, 156)
COLOR_GOAL = (240, 200, 70)
COLOR_TEXT = (220, 224, 235)
COLOR_PREVIEW = (255, 255, 255)
COLOR_PREVIEW_BAD = (255, 90, 90)

UI_BG_TOP = (30, 40, 72)
UI_BG_BOTTOM = (12, 16, 30)
UI_PANEL = (24, 30, 52)
UI_PANEL_EDGE = (74, 92, 140)
UI_BTN = (52, 70, 116)
UI_BTN_HOVER = (74, 100, 160)
UI_BTN_EDGE = (120, 150, 210)
UI_BTN_SHADOW = (10, 14, 26)
UI_ACCENT = (120, 200, 255)
UI_TEXT_DIM = (150, 160, 190)
UI_STAGE = (52, 66, 104)
UI_STAGE_CLEARED = (34, 104, 130)
UI_REWARD = (255, 214, 90)

CUTSCENE_FIRST_TIME_ONLY = False

MAX_HP = 3
INVULN_TIME = 1.0
HURT_FLASH_TIME = 0.35
KNOCKBACK_X = 300.0
KNOCKBACK_Y = 380.0
STOMP_BOUNCE = 520.0
DEATH_DELAY = 1.1

GROUND_MOB_SIZE = (28, 24)
GROUND_MOB_SPEED = 70.0
AIR_MOB_SIZE = (28, 20)
AIR_MOB_SPEED = 90.0
AIR_MOB_RANGE = 4.0
AIR_MOB_BOB = 6.0
AIR_MOB_BOB_SPEED = 3.0
MOB_HITBOX_SCALE = 2.0
MOB_DEATH_TIME = 0.35
STOMP_ZONE = 0.75

HALF_TILE_H = TILE // 2

COLOR_SPIKE = (206, 212, 232)
COLOR_SPIKE_EDGE = (58, 64, 92)
COLOR_SPIKE_BASE = (84, 90, 120)
COLOR_HALF_STRIPE_A = (240, 196, 60)
COLOR_HALF_STRIPE_B = (40, 44, 62)


SKILL_COOLDOWN = 3.0

CLOUD_DRAG = 0.985
CLOUD_MELT_TIME = 20.0
CLOUD_MELT_WARN = 4.0

FIRE_SLASH_RADIUS = PLAYER_W * 3
FIRE_SLASH_TIME = 0.40
FIRE_DAMAGE = 3
FIRE_TICK = 0.1

WATER_JET_RANGE = 540.0
WATER_JET_TIME = 0.30
WATER_JET_WIDTH = 6.0
WATER_JET_HIT_WIDTH = 14.0
WATER_DAMAGE = 3

ACID_ORB_RANGE = 480.0
ACID_ORB_GRAVITY = 1000.0
ACID_ORB_RADIUS = 7
ACID_BURST_RADIUS = 72.0
ACID_DAMAGE = 1
ACID_PUDDLE_TIME = 3.0
ACID_PUDDLE_WIDTH = 124.0
ACID_PUDDLE_TICK = 0.5
ACID_PUDDLE_TOTAL = 2.0
ACID_PUDDLE_DAMAGE = ACID_PUDDLE_TOTAL / max(1, round(ACID_PUDDLE_TIME / ACID_PUDDLE_TICK))

ICE_COUNT = 3
ICE_WINDUP = 0.28
ICE_INTERVAL = 0.20
ICE_SPEED = 820.0
ICE_DAMAGE = 1

BOSS_HP = 30
BOSS_WIDTH_TILES = 10
BOSS_INTRO_TIME = 3.0
BOSS_BREATHS_PER_CYCLE = 3
BOSS_TELEGRAPH_TIME = 2.0
BOSS_BREATH_TIME = 1.0
BOSS_BREATH_GAP = 2.0
BOSS_REST_TIME = 10.0
BOSS_RECOVER_TIME = 1.0
BOSS_BREATH_RANGE = 1100.0
BOSS_BREATH_HALF_ANGLE = 50.0
BOSS_TILE_TIME = 3.0
BOSS_DEATH_TIME = 3.0
BOSS_BREATH_IMMUNE = {"I": "F", "A": "I", "W": "A", "F": "W"}
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

# ---------- 슬라이딩 / 로프 세부 값 ----------
SLIDE_SPEED_MULT = 1.5   # 슬라이딩 시작 속도 = 최대 달리기 속도 * 이 값
SLIDE_DAMP_FAST = 0.993   # 실제 적용되는 슬라이딩 마찰
TUNNEL_SPEED_MULT = 1.8   # 낮은 통로 안 목표 속도 배율
TUNNEL_ACCEL = 1800.0   # 낮은 통로 안 가속도
FALL_OVERSPEED_DECEL = 3000.0   # 낙하 속도 초과분 감속도
SLIDE_STILL_SPEED = 30.0   # 이보다 느리면 정지로 판단
ROPE_MAX_ACCEL = 5000.0   # 줄이 당기는 가속도 상한
ROPE_IMPULSE_KEEP = 0.5   # 점프/피격 직후 남기는 늘어남 비율
ROPE_SAG_FADE = 24.0   # 남는 줄이 이보다 적으면 처짐이 서서히 사라짐
ROPE_NODE_MAX_STEP = 30.0   # 줄 점의 1회 최대 이동 거리
ROPE_SAG_AMOUNT = 0.3   # 처짐 표시 비율
ROPE_SAG_MAX = 14.0   # 처짐 최대 거리(px)
ROPE_FOOT_MAX = 17.0   # 앵커 자국 최대 반폭(px)
