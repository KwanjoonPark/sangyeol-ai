"""Gemini 기반 추천 랭커(ranker).

필터링을 통과한 후보들에 대해, 하산 컨텍스트(난이도/소요시간/시간대 등)를 고려해
**추천 우선순위 순서만** 결정한다. (코멘트 등 긴 텍스트를 생성하지 않으므로
출력 토큰이 작아 빠르다.)

음식점 원본 description 은 그대로 응답에 쓰이며, 이 모듈은 텍스트를
생성하지 않고 추천 순서만 결정한다.

Gemini 호출 실패/키 없음/응답 파싱 실패 시에는 예외를 발생시키며,
폴백(정적 순서)은 pipeline 측에서 처리한다.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from pydantic import BaseModel

from .enums import DescentTimeSlot, Difficulty, PartnerServiceType
from .models import RecommandRequest, Restaurant

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-2.5-flash"
ENV_API_KEY = "GEMINI_API_KEY"

_DIFFICULTY_LABEL = {
    Difficulty.EASY: "쉬움(산책로 위주)",
    Difficulty.NORMAL: "보통",
    Difficulty.HARD: "어려움(경사·바위 많음)",
    Difficulty.EXPERT: "매우 어려움(전문가용)",
}
_SLOT_LABEL = {
    DescentTimeSlot.LUNCH: "점심",
    DescentTimeSlot.BREAK_TIME: "브레이크 타임(오후)",
    DescentTimeSlot.DINNER: "저녁",
}


class RankedId(BaseModel):
    """Gemini 구조화 출력의 한 항목 — 추천 순서대로의 음식점 id."""

    id: str


# ---------------------------------------------------------------------------
# 프롬프트 구성
# ---------------------------------------------------------------------------
SYSTEM_INSTRUCTION = (
    "너는 등산객에게 하산 후 식사할 음식점을 추천하는 도우미다. "
    "주어진 후보 음식점들을 등산객의 코스 난이도와 실제 소요시간, 하산 시간대를 고려해 "
    "추천 우선순위가 높은 순서대로 정렬한다. "
    "힘든 코스나 오래 걸린 등산이라면 든든하고 회복에 좋은 메뉴를 우선한다. "
    "출력은 음식점 id 의 정렬된 목록만 낸다(설명·코멘트는 작성하지 않는다). "
    "반드시 입력으로 주어진 후보의 id 만 사용하고, 모든 후보를 한 번씩 포함한다."
)


def build_prompt(request: RecommandRequest, candidates: list[Restaurant]) -> str:
    course = request.selectedCourse
    overtime = request.actualDuration - course.standardDuration
    pace = (
        f"표준보다 {overtime}분 더 걸림" if overtime > 0
        else f"표준보다 {-overtime}분 빠름" if overtime < 0
        else "표준 소요시간과 동일"
    )

    lines = [
        "## 등산객 상황",
        f"- 코스 난이도: {_DIFFICULTY_LABEL.get(course.difficulty, course.difficulty.value)}",
        f"- 표준 소요시간: {course.standardDuration}분 / 실제 소요시간: {request.actualDuration}분 ({pace})",
        f"- 하산 시간대: {_SLOT_LABEL.get(request.descentTimeSlot, request.descentTimeSlot.value)}",
        f"- 하산 지점: {request.finishLocation}",
        "",
        "## 후보 음식점",
    ]
    for r in candidates:
        lines.append(
            f"- id={r.id} | 이름={r.name} | 대표메뉴={r.main_menu} | 소개={r.description}"
        )
    lines.append("")
    lines.append("위 후보들을 추천 우선순위 순서대로 정렬해 id 목록으로만 응답해줘.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 응답 정합화(pure) — 네트워크 없이 테스트 가능
# ---------------------------------------------------------------------------
def reconcile(
    candidates: list[Restaurant],
    ranked_ids: list[RankedId],
    limit: int,
) -> list[Restaurant]:
    """LLM 이 준 id 순서와 실제 후보를 대조해 정렬된 음식점 리스트로 정합화.

    - LLM 이 준 순서를 따르되, 후보에 없는 id 는 무시
    - LLM 이 빠뜨린 후보는 원래 순서대로 뒤에 보충
    - 중복 id 는 첫 등장만 사용
    """
    by_id = {r.id: r for r in candidates}
    ordered: list[Restaurant] = []
    used: set[str] = set()

    for item in ranked_ids:
        restaurant = by_id.get(item.id)
        if restaurant is None or item.id in used:
            continue
        ordered.append(restaurant)
        used.add(item.id)

    # LLM 이 누락한 후보 보충(원래 순서)
    for restaurant in candidates:
        if restaurant.id not in used:
            ordered.append(restaurant)

    return ordered[:limit]


# ---------------------------------------------------------------------------
# Gemini ranker
# ---------------------------------------------------------------------------
class GeminiEnhancer:
    """Gemini 를 호출해 후보를 추천 순서로 재정렬하는 랭커.

    호출 결과는 추천 순서대로 정렬된 Restaurant 리스트(상위 limit 개).
    """

    def __init__(self, api_key: Optional[str] = None, model: str = DEFAULT_MODEL):
        self.model = model
        self._api_key = api_key or os.environ.get(ENV_API_KEY)
        self._client = None  # 지연 초기화

    def _get_client(self):
        if self._client is None:
            if not self._api_key:
                raise RuntimeError(f"{ENV_API_KEY} 환경변수가 설정되지 않았습니다.")
            from google import genai  # 지연 import

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def __call__(
        self,
        request: RecommandRequest,
        candidates: list[Restaurant],
        limit: int,
    ) -> list[Restaurant]:
        from google.genai import types

        client = self._get_client()
        prompt = build_prompt(request, candidates)

        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=list[RankedId],
                temperature=0.4,
                # 단순 랭킹 작업이므로 내부 추론(thinking)을 꺼 latency 를 줄인다.
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )

        ranked_ids: list[RankedId] = response.parsed or []
        if not ranked_ids:
            raise RuntimeError("Gemini 응답을 파싱하지 못했습니다.")

        return reconcile(candidates, ranked_ids, limit)
