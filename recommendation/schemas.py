"""API 입출력용 Pydantic 스키마.

FastAPI 의 /docs(OpenAPI) 에 요청/응답 파라미터를 노출하기 위한 계층.
검증 실패는 main.py 의 RequestValidationError 핸들러에서
RecommandError 코드(INVALID_INPUT_VALUE / INVALID_ENUM_VALUE)로 변환된다.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .enums import DescentTimeSlot, Difficulty, PartnerServiceType


# ---------------------------------------------------------------------------
# 요청 스키마
# ---------------------------------------------------------------------------
class SelectedCourseSchema(BaseModel):
    difficulty: Difficulty = Field(description="코스 난이도")
    standardDuration: int = Field(ge=0, description="코스 표준 소요시간(분)")


class RecommandRequestSchema(BaseModel):
    selectedCourse: SelectedCourseSchema = Field(description="선택한 코스 정보")
    finishLocation: str = Field(min_length=1, description="하산 지점 이름")
    actualDuration: int = Field(ge=0, description="실제 소요시간(분)")
    descentTimeSlot: DescentTimeSlot = Field(description="하산 시간대")
    partnerServiceType: PartnerServiceType = Field(description="제휴 구분")

    model_config = {
        "json_schema_extra": {
            "example": {
                "selectedCourse": {"difficulty": "HARD", "standardDuration": 180},
                "finishLocation": "무등산 증심사 입구",
                "actualDuration": 210,
                "descentTimeSlot": "LUNCH",
                "partnerServiceType": "LUNCH",
            }
        }
    }


# ---------------------------------------------------------------------------
# 응답 스키마
# ---------------------------------------------------------------------------
class RestaurantItemSchema(BaseModel):
    restaurantName: str
    description: str
    foodImages: list[str]
    address: str


class RecommandResponseSchema(BaseModel):
    restaurants: list[RestaurantItemSchema]


class RecommandErrorSchema(BaseModel):
    """에러 응답 스키마(문서화용)."""

    timestamp: str
    status: int
    error: str
    code: str
    message: str
    path: str
