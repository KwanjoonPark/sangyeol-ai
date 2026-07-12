"""음식점 추천 FastAPI 엔드포인트.

실행:
    uvicorn main:app --reload
문서:
    http://127.0.0.1:8000/docs
"""

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader

import logging
import os
import secrets

from dotenv import load_dotenv

# .env 의 GEMINI_API_KEY 등을 환경변수로 로드 (다른 import/사용보다 먼저).
load_dotenv()

# 파이프라인의 INFO 로그(필터 통과 후보 수 등)가 uvicorn 환경에서도 보이도록
# recommendation 로거에 핸들러를 직접 부착한다.
_pkg_logger = logging.getLogger("recommendation")
if not _pkg_logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s:%(message)s"))
    _pkg_logger.addHandler(_handler)
_pkg_logger.setLevel(logging.INFO)
_pkg_logger.propagate = False

from recommendation import (
    ErrorCode,
    GeminiEnhancer,
    RecommandError,
    SelectedCourse,
    RecommandRequest,
    load_restaurants,
    recommend,
)
from recommendation.schemas import (
    RecommandErrorSchema,
    RecommandRequestSchema,
    RecommandResponseSchema,
)

app = FastAPI(title="음식점 추천 API", version="1.0.0")

# 음식점 데이터는 앱 기동 시 1회 로드해 메모리에 유지한다.
_restaurants = load_restaurants()

# Gemini enhancer. GEMINI_API_KEY 가 없으면 None → 정적 description 으로 동작.
_enhancer = GeminiEnhancer() if os.environ.get("GEMINI_API_KEY") else None


# ---------------------------------------------------------------------------
# API 키 인증 — 추천 엔드포인트 보호
# ---------------------------------------------------------------------------
# 클라이언트는 `X-API-Key: <키>` 헤더로 호출한다.
# 기대 키는 환경변수 API_KEY 로 주입한다. API_KEY 가 없으면 인증 비활성
# (로컬 개발 편의; 운영/Render 에서는 반드시 설정할 것).
_API_KEY = os.environ.get("API_KEY")
if not _API_KEY:
    logging.getLogger("recommendation").warning(
        "API_KEY 미설정 — 추천 엔드포인트 인증이 비활성화됩니다. "
        "운영 환경에서는 API_KEY 환경변수를 반드시 설정하세요."
    )

# auto_error=False: 헤더 누락도 우리 스펙 에러(UNAUTHORIZED)로 직접 변환하기 위함.
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(api_key: str | None = Depends(_api_key_header)) -> None:
    """X-API-Key 헤더를 검증한다. 실패 시 RecommandError(UNAUTHORIZED)."""
    if not _API_KEY:  # 인증 비활성 상태 → 통과
        return
    if not api_key or not secrets.compare_digest(api_key, _API_KEY):
        raise RecommandError(ErrorCode.UNAUTHORIZED)


# ---------------------------------------------------------------------------
# 예외 핸들러 — 모든 실패를 RecommandError.md 스펙 포맷으로 변환
# ---------------------------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Pydantic 검증 실패를 스펙 에러 코드로 매핑.

    - Enum 정의 외 값(type='enum') → INVALID_ENUM_VALUE
    - 그 외(필수 누락/타입 불일치/음수 등) → INVALID_INPUT_VALUE
    """
    is_enum_error = any(err.get("type") == "enum" for err in exc.errors())
    code = ErrorCode.INVALID_ENUM_VALUE if is_enum_error else ErrorCode.INVALID_INPUT_VALUE
    error = RecommandError(code)
    return JSONResponse(status_code=error.status, content=error.to_dict())


@app.exception_handler(RecommandError)
async def handle_recommand_error(request: Request, exc: RecommandError) -> JSONResponse:
    """RecommandError → 스펙 에러 응답."""
    return JSONResponse(status_code=exc.status, content=exc.to_dict())


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """예상치 못한 서버 오류 → 500 INTERNAL_SERVER_ERROR."""
    error = RecommandError(ErrorCode.INTERNAL_SERVER_ERROR)
    return JSONResponse(status_code=error.status, content=error.to_dict())


# ---------------------------------------------------------------------------
# 엔드포인트
# ---------------------------------------------------------------------------
@app.post(
    "/restaurant/recommend",
    response_model=RecommandResponseSchema,
    responses={
        400: {"model": RecommandErrorSchema, "description": "잘못된 요청 / Enum 오류"},
        401: {"model": RecommandErrorSchema, "description": "API 키 누락/불일치"},
        404: {"model": RecommandErrorSchema, "description": "위치 없음 / 조건 0건"},
        500: {"model": RecommandErrorSchema, "description": "서버 내부 오류"},
    },
    summary="하산 조건 기반 음식점 추천",
    dependencies=[Depends(require_api_key)],
)
async def recommend_endpoint(payload: RecommandRequestSchema):
    """RecommandRequest 를 받아 RecommandResponse 를 반환한다."""
    request = RecommandRequest(
        selectedCourse=SelectedCourse(
            difficulty=payload.selectedCourse.difficulty,
            standardDuration=payload.selectedCourse.standardDuration,
        ),
        finishLocation=payload.finishLocation,
        actualDuration=payload.actualDuration,
        descentTimeSlot=payload.descentTimeSlot,
        partnerServiceType=payload.partnerServiceType,
    )
    return recommend(request, _restaurants, enhancer=_enhancer)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "restaurants": len(_restaurants),
        "llm": "gemini" if _enhancer is not None else "off",
    }
