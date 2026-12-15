# 조작 키 설정 (기능 이름 -> 키 코드)
#  - 설정 화면에서 변경, save.json 의 options["keys"] 에 저장
#  - code("left") 처럼 기능 이름으로 현재 키를 가져오는 방식
#  - 한 키를 두 기능에 배정 불가. 겹치면 서로 맞바꿈
#  - 마우스 왼쪽 버튼(로프)과 R(재시작)은 고정 키
import pygame

# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
# (기능 이름, 한글, 영어). 설정 화면에 보이는 순서
ACTIONS = (
    ("pause", "일시정지", "Pause"),
    ("left", "왼쪽 이동", "Move left"),
    ("right", "오른쪽 이동", "Move right"),
    ("jump", "점프", "Jump"),
    ("rope_in", "로프 줄이기", "Shorten rope"),
    ("down", "슬라이딩 / 로프 늘리기", "Slide / Lengthen rope"),
    ("skill", "스킬 사용", "Use skill"),
)

DEFAULTS = {
    "pause": pygame.K_ESCAPE,
    "left": pygame.K_a,
    "right": pygame.K_d,
    "jump": pygame.K_SPACE,
    "rope_in": pygame.K_w,
    "down": pygame.K_s,
    "skill": pygame.K_e,
}
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

# 바꿀 수 없는 키 (스테이지 재시작)
RESERVED = {pygame.K_r: "R"}

# 지금 사용 중인 키. SaveData 가 use() 로 자기 options["keys"] 를 연결함
_keys = dict(DEFAULTS)


def use(keys):
    # 넘겨받은 dict 를 그대로 사용 (복사 X). 여기서 바꾸면 저장 데이터도 같이 바뀜
    global _keys
    _keys = keys


def sanitize(raw):
    # 저장 파일에서 읽은 값 검사. 이상한 값은 기본 키로 대체
    result = dict(DEFAULTS)
    if isinstance(raw, dict):
        for action in DEFAULTS:
            value = raw.get(action)
            # bool 은 int 로도 취급되므로 따로 제외
            if isinstance(value, int) and not isinstance(value, bool):
                if value > 0 and value not in RESERVED:
                    result[action] = value

    # set 으로 바꿨을 때 개수가 줄면 중복 키가 있다는 뜻 -> 전부 기본값
    if len(set(result.values())) != len(result):
        result = dict(DEFAULTS)
    return result


def code(action):
    return _keys.get(action, DEFAULTS[action])


def action_using(key_code, except_action=None):
    # key_code 를 쓰고 있는 기능 찾기 (except_action 은 제외)
    for action in DEFAULTS:
        if action != except_action and code(action) == key_code:
            return action
    return None


def set_key(action, key_code):
    # action 의 키 변경. 이미 쓰는 기능이 있으면 서로 교환
    # 반환: 교환한 상대 기능 이름 (없으면 None)
    if key_code in RESERVED:
        raise ValueError(RESERVED[key_code])
    old_key = code(action)
    other = action_using(key_code, except_action=action)
    _keys[action] = key_code
    if other is not None:
        _keys[other] = old_key
    return other


def reset(action):
    # 기본 키로 복원
    return set_key(action, DEFAULTS[action])


def is_default(action):
    return code(action) == DEFAULTS[action]


# pygame 키 이름 -> 화면 표시용 이름
_NAMES = {
    "escape": "ESC", "return": "ENTER", "space": "SPACE",
    "left shift": "L-SHIFT", "right shift": "R-SHIFT",
    "left ctrl": "L-CTRL", "right ctrl": "R-CTRL",
    "left alt": "L-ALT", "right alt": "R-ALT",
    "backspace": "BACKSPACE", "tab": "TAB", "caps lock": "CAPS",
}


def label(key_code):
    # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
    # 화면에 보여줄 키 이름 (A, SPACE, ESC ...)
    try:
        name = pygame.key.name(key_code)
    except Exception:
        name = ""
    if not name:
        return "?"
    return _NAMES.get(name, name.upper())
    # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
