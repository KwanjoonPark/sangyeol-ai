"""음식점 추천 파이프라인 패키지.

RecommandRequest 를 입력받아 규칙 기반 필터링 후 RecommandResponse 를 반환한다.
실패 시 RecommandError 예외를 발생시킨다.
"""

from .enums import Difficulty, DescentTimeSlot, PartnerServiceType
from .errors import RecommandError, ErrorCode
from .models import RecommandRequest, SelectedCourse, Restaurant, parse_request
from .repository import load_restaurants
from .pipeline import recommend
from .llm import GeminiEnhancer

__all__ = [
    "Difficulty",
    "DescentTimeSlot",
    "PartnerServiceType",
    "RecommandError",
    "ErrorCode",
    "RecommandRequest",
    "SelectedCourse",
    "Restaurant",
    "parse_request",
    "load_restaurants",
    "recommend",
    "GeminiEnhancer",
]
