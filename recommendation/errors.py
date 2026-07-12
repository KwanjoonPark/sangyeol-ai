"""RecommandError 정의.

RecommandError.md 스펙의 에러 응답 포맷을 그대로 따른다:
    { timestamp, status, error, code, message, path }
"""

from datetime import datetime, timezone

# 에러 발생 경로. RecommandError.md 스펙의 표기를 그대로 사용한다(원문 오타 포함).
DEFAULT_PATH = "restarurantRecommand"


class ErrorCode:
    """(code, status, error, 기본 message) 튜플 모음."""

    INVALID_INPUT_VALUE = (
        "INVALID_INPUT_VALUE",
        400,
        "Bad Request",
        "잘못된 요청 형식입니다. 입력값을 확인해주세요.",
    )
    INVALID_ENUM_VALUE = (
        "INVALID_ENUM_VALUE",
        400,
        "Bad Request",
        "지원하지 않는 시간대 또는 난이도 코드입니다.",
    )
    UNAUTHORIZED = (
        "UNAUTHORIZED",
        401,
        "Unauthorized",
        "유효한 API 키가 필요합니다.",
    )
    LOCATION_NOT_FOUND = (
        "LOCATION_NOT_FOUND",
        404,
        "Not Found",
        "해당 하산 위치를 찾을 수 없습니다.",
    )
    RESTAURANT_NOT_FOUND = (
        "RESTAURANT_NOT_FOUND",
        404,
        "Not Found",
        "조건에 맞는 음식점이 존재하지 않습니다.",
    )
    INTERNAL_SERVER_ERROR = (
        "INTERNAL_SERVER_ERROR",
        500,
        "Internal Server Error",
        "서버 내부 오류가 발생했습니다. 잠시 후 다시 시도해주세요.",
    )


def _now_iso_millis() -> str:
    """'2026-05-17T20:15:30.123Z' 형식(밀리초 + Z)의 UTC 타임스탬프."""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


class RecommandError(Exception):
    """추천 파이프라인 실패를 표현하는 예외.

    to_dict() 로 RecommandError.md 스펙의 응답 바디를 생성한다.
    """

    def __init__(self, code_tuple, message: str | None = None, path: str = DEFAULT_PATH):
        self.code, self.status, self.error, default_message = code_tuple
        self.message = message or default_message
        self.path = path
        super().__init__(f"[{self.status} {self.code}] {self.message}")

    def to_dict(self) -> dict:
        return {
            "timestamp": _now_iso_millis(),
            "status": self.status,
            "error": self.error,
            "code": self.code,
            "message": self.message,
            "path": self.path,
        }
