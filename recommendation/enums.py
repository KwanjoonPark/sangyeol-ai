"""RecommandRequest 에 쓰이는 Enum 정의와 하산 시간대별 시간 윈도우."""

from datetime import time
from enum import Enum


class Difficulty(str, Enum):
    """코스 난이도."""

    EASY = "EASY"
    NORMAL = "NORMAL"
    HARD = "HARD"
    EXPERT = "EXPERT"


class DescentTimeSlot(str, Enum):
    """하산 시간대."""

    LUNCH = "LUNCH"
    BREAK_TIME = "BREAK_TIME"
    DINNER = "DINNER"


class PartnerServiceType(str, Enum):
    """제휴 구분. NONE 은 제휴 여부와 무관하게 전체 검색."""

    LUNCH = "LUNCH"
    DINNER = "DINNER"
    NONE = "NONE"


# 하산 시간대별 시간 윈도우 (RecommandRequest 스펙의 "일반적인 시간 기준" 기반).
# 음식점 영업시간이 이 윈도우와 겹치는지로 영업 여부를 판정한다.
SLOT_WINDOWS: dict[DescentTimeSlot, tuple[time, time]] = {
    DescentTimeSlot.LUNCH: (time(11, 30), time(14, 30)),
    DescentTimeSlot.BREAK_TIME: (time(14, 30), time(17, 0)),
    DescentTimeSlot.DINNER: (time(17, 0), time(21, 0)),
}
