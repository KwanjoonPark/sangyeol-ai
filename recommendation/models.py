"""요청/음식점/응답 도메인 모델과 요청 검증 파서."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from typing import Any, Optional

from .enums import Difficulty, DescentTimeSlot, PartnerServiceType
from .errors import ErrorCode, RecommandError


# ---------------------------------------------------------------------------
# 요청 모델
# ---------------------------------------------------------------------------
@dataclass
class SelectedCourse:
    difficulty: Difficulty
    standardDuration: int  # 분


@dataclass
class RecommandRequest:
    selectedCourse: SelectedCourse
    finishLocation: str
    actualDuration: int  # 분
    descentTimeSlot: DescentTimeSlot
    partnerServiceType: PartnerServiceType


# ---------------------------------------------------------------------------
# 음식점 모델
# ---------------------------------------------------------------------------
@dataclass
class DayHours:
    is_open: bool
    open: Optional[time]
    close: Optional[time]
    last_order: Optional[time]
    note: Optional[str]

    @property
    def order_cutoff(self) -> Optional[time]:
        """주문 가능 마감 시각. 라스트오더가 있으면 그 값, 없으면 마감 시각."""
        return self.last_order or self.close


@dataclass
class Restaurant:
    id: str
    name: str
    main_menu: str
    description: str
    address: str
    phone: Optional[str]
    directions: Optional[str]
    amenities: list[str]
    food_images: list[str]
    mountain: str
    trail_area: str
    partner_service_types: list[PartnerServiceType]
    business_hours: dict[str, DayHours]
    hours_note: Optional[str]


# ---------------------------------------------------------------------------
# 요청 검증 파서
# ---------------------------------------------------------------------------
def _parse_time(value: Optional[str]) -> Optional[time]:
    if value is None:
        return None
    hh, mm = value.split(":")
    return time(int(hh), int(mm))


def _require(data: dict, key: str) -> Any:
    if key not in data or data[key] is None:
        raise RecommandError(ErrorCode.INVALID_INPUT_VALUE)
    return data[key]


def _parse_enum(enum_cls, value):
    """Enum 변환. 정의 외 값이면 INVALID_ENUM_VALUE."""
    try:
        return enum_cls(value)
    except ValueError:
        raise RecommandError(ErrorCode.INVALID_ENUM_VALUE)


def _parse_non_negative_int(value: Any) -> int:
    """음수가 아닌 정수로 변환. 타입 불일치/음수면 INVALID_INPUT_VALUE."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise RecommandError(ErrorCode.INVALID_INPUT_VALUE)
    if value < 0:
        raise RecommandError(ErrorCode.INVALID_INPUT_VALUE)
    return value


def parse_request(data: Any) -> RecommandRequest:
    """dict 형태의 요청 바디를 검증하며 RecommandRequest 로 변환.

    실패 시 RecommandError(INVALID_INPUT_VALUE / INVALID_ENUM_VALUE) 발생.
    """
    if not isinstance(data, dict):
        raise RecommandError(ErrorCode.INVALID_INPUT_VALUE)

    course_raw = _require(data, "selectedCourse")
    if not isinstance(course_raw, dict):
        raise RecommandError(ErrorCode.INVALID_INPUT_VALUE)

    difficulty = _parse_enum(Difficulty, _require(course_raw, "difficulty"))
    standard_duration = _parse_non_negative_int(_require(course_raw, "standardDuration"))

    finish_location = _require(data, "finishLocation")
    if not isinstance(finish_location, str) or not finish_location.strip():
        raise RecommandError(ErrorCode.INVALID_INPUT_VALUE)

    actual_duration = _parse_non_negative_int(_require(data, "actualDuration"))
    descent_time_slot = _parse_enum(DescentTimeSlot, _require(data, "descentTimeSlot"))
    partner_service_type = _parse_enum(PartnerServiceType, _require(data, "partnerServiceType"))

    return RecommandRequest(
        selectedCourse=SelectedCourse(
            difficulty=difficulty,
            standardDuration=standard_duration,
        ),
        finishLocation=finish_location.strip(),
        actualDuration=actual_duration,
        descentTimeSlot=descent_time_slot,
        partnerServiceType=partner_service_type,
    )
