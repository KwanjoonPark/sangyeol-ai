"""규칙 기반 추천 파이프라인.

흐름:
    parse_request → [위치 필터] → [영업시간 필터] → [제휴 필터] → [랭킹·문구 생성] → 응답

- 위치를 인식할 수 없으면 LOCATION_NOT_FOUND
- 시간/제휴 필터 결과가 0건이면 RESTAURANT_NOT_FOUND
- 랭킹·description 단계는 enhancer(예: GeminiEnhancer)로 위임할 수 있으며,
  enhancer 실패 시 정적 순서/description 으로 폴백한다.
"""

from __future__ import annotations

import logging
from datetime import date, time
from typing import Callable, Optional

from .enums import DescentTimeSlot, PartnerServiceType, SLOT_WINDOWS
from .errors import ErrorCode, RecommandError
from .models import RecommandRequest, Restaurant

logger = logging.getLogger(__name__)

_WEEKDAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

# enhancer(랭커) 시그니처: (요청, 후보, 상한) → 추천 순서로 정렬된 음식점 리스트.
# AI 는 순서(추천)만 결정하며, 긴 텍스트를 생성하지 않아 빠르다.
Enhancer = Callable[[RecommandRequest, list[Restaurant], int], list[Restaurant]]

# 응답으로 내려줄 최대 음식점 수 (RecommandResponse 예시가 3개).
DEFAULT_LIMIT = 3


# ---------------------------------------------------------------------------
# 개별 필터
# ---------------------------------------------------------------------------
def matches_location(restaurant: Restaurant, finish_location: str) -> bool:
    """finishLocation 문자열에 음식점의 산/권역 이름이 포함되면 매칭."""
    keys = [restaurant.mountain, restaurant.trail_area]
    return any(k and k in finish_location for k in keys)


def is_open_during_slot(
    restaurant: Restaurant, slot: DescentTimeSlot, day_key: str
) -> bool:
    """해당 요일에 음식점 영업 윈도우가 하산 시간대 윈도우와 겹치는지."""
    hours = restaurant.business_hours.get(day_key)
    if hours is None or not hours.is_open or hours.open is None:
        return False

    cutoff: Optional[time] = hours.order_cutoff
    if cutoff is None:
        return False

    slot_start, slot_end = SLOT_WINDOWS[slot]
    # [open, cutoff] 와 [slot_start, slot_end] 의 겹침 여부
    return hours.open < slot_end and cutoff > slot_start


def matches_partner(restaurant: Restaurant, partner_type: PartnerServiceType) -> bool:
    """제휴 구분 필터. NONE 이면 전체 통과."""
    if partner_type == PartnerServiceType.NONE:
        return True
    return partner_type in restaurant.partner_service_types


# ---------------------------------------------------------------------------
# 랭킹
# ---------------------------------------------------------------------------
def _static_ranking(candidates: list[Restaurant], limit: int) -> list[Restaurant]:
    """폴백 랭킹: 큐레이션 순서 유지."""
    return list(candidates[:limit])


def _build_response(ranked: list[Restaurant]) -> dict:
    """정적 description 을 사용해 응답을 구성한다."""
    return {
        "restaurants": [
            {
                "restaurantName": r.name,
                "description": r.description,
                "foodImages": list(r.food_images),
                "address": r.address,
            }
            for r in ranked
        ]
    }


# ---------------------------------------------------------------------------
# 메인 파이프라인
# ---------------------------------------------------------------------------
def recommend(
    request: RecommandRequest,
    restaurants: list[Restaurant],
    today: Optional[date] = None,
    limit: int = DEFAULT_LIMIT,
    enhancer: Optional[Enhancer] = None,
) -> dict:
    """추천 실행. RecommandResponse 형태의 dict 반환.

    하산 날짜/요일은 별도 입력이 아니라 '요청 수신 시각'을 기준으로 한다.
    today: 영업시간 판정 기준 날짜(요일). 실제 운영에서는 생략 → 요청 수신 시각
           (서버 로컬 날짜)을 사용한다. 테스트에서만 고정 날짜를 주입해
           결정론적으로 검증한다.
    enhancer: 후보를 추천 순서로 재정렬하는 랭커(예: GeminiEnhancer).
              미지정 시 정적(큐레이션) 순서 사용. 실패 시 정적 폴백.
    """
    # 1) 위치 필터 — 인식 가능한 위치인지 먼저 확인
    located = [r for r in restaurants if matches_location(r, request.finishLocation)]
    logger.info(
        "위치 필터: 전체 %d곳 중 %d곳이 '%s' 매칭",
        len(restaurants),
        len(located),
        request.finishLocation,
    )
    if not located:
        raise RecommandError(ErrorCode.LOCATION_NOT_FOUND)

    # 2) 영업시간 + 제휴 필터 (요청 수신 시각의 요일 기준)
    target_day = (today or date.today())
    day_key = _WEEKDAY_KEYS[target_day.weekday()]

    candidates = [
        r
        for r in located
        if is_open_during_slot(r, request.descentTimeSlot, day_key)
        and matches_partner(r, request.partnerServiceType)
    ]
    logger.info(
        "영업시간+제휴 필터: %d곳 중 %d곳 통과 (day=%s, slot=%s, partner=%s) → 후보: %s",
        len(located),
        len(candidates),
        day_key,
        request.descentTimeSlot.value,
        request.partnerServiceType.value,
        [r.name for r in candidates],
    )
    if not candidates:
        raise RecommandError(ErrorCode.RESTAURANT_NOT_FOUND)

    # 3) 추천 순서 결정 (AI 랭커 위임, 실패 시 정적 폴백)
    if enhancer is not None:
        try:
            ranked = enhancer(request, candidates, limit)
        except Exception:
            logger.warning("AI 랭커 실패 — 정적(큐레이션) 순서로 폴백", exc_info=True)
            ranked = _static_ranking(candidates, limit)
    else:
        ranked = _static_ranking(candidates, limit)

    logger.info("최종 추천 %d곳 반환 (limit=%d)", len(ranked), limit)
    return _build_response(ranked)
