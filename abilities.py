# 능력(해금) 목록과 적용 규칙
#  - 레벨 JSON 의 "reward" 값이 클리어 보상
#  - 얻은 능력은 그 스테이지보다 뒤 번호의 스테이지에서만 사용 가능
#    (앞 스테이지를 다시 해도 설계한 난이도 유지)

# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
ABILITIES = {
    "rope": {"ko": "로프", "en": "Rope", "key": "LMB",
             "desc_ko": "마우스 왼쪽 버튼을 누르고 있으면 그 방향으로 로프를 쏩니다",
             "desc_en": "Hold the left mouse button to shoot a rope"},
    "slide": {"ko": "슬라이딩", "en": "Slide", "key": "S",
              "desc_ko": "로프가 없을 때 S: 납작해져서 미끄러집니다",
              "desc_en": "Hold S without a rope to flatten and slide"},
}


def ability_name(ability_id, korean):
    info = ABILITIES.get(ability_id)
    if info is None:
        return ability_id
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
    if korean:
        return info["ko"]
    return info["en"]


def abilities_for_stage(stages, save, stage_index):
    # 현재 스테이지보다 앞에서 클리어한 보상만 모음
    owned = set()
    for stage in stages[:stage_index]:
        if stage.reward and save.is_cleared(stage.file):
            owned.add(stage.reward)
    return owned


def owned_abilities(stages, save):
    # 지금까지 얻은 전체 능력 (화면 표시용)
    owned = []
    for stage in stages:
        if stage.reward and save.is_cleared(stage.file):
            owned.append(stage.reward)
    return owned
