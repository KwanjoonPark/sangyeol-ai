"""실제 Gemini 호출 스모크 테스트.

GEMINI_API_KEY 를 설정한 뒤 실행:
    # PowerShell
    $env:GEMINI_API_KEY = "발급받은_키"
    python gemini_smoke.py

키가 없으면 안내만 출력하고 종료한다.
"""

import json
import logging
import os
import time
from datetime import date

from dotenv import load_dotenv

load_dotenv()  # .env 의 GEMINI_API_KEY 로드
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")

from recommendation import GeminiEnhancer, load_restaurants, parse_request, recommend


def main() -> None:
    if not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY 가 설정되지 않았습니다. 키를 설정한 뒤 다시 실행하세요.")
        print('  PowerShell:  $env:GEMINI_API_KEY = "발급받은_키"')
        return

    restaurants = load_restaurants()
    enhancer = GeminiEnhancer()

    raw = {
        "selectedCourse": {"difficulty": "EXPERT", "standardDuration": 240},
        "finishLocation": "무등산 증심사 입구",
        "actualDuration": 320,  # 표준보다 80분 더 걸린 빡센 산행
        "descentTimeSlot": "DINNER",
        "partnerServiceType": "DINNER",
    }
    request = parse_request(raw)

    print("=== 입력 ===")
    print(json.dumps(raw, ensure_ascii=False, indent=2))

    print("\n=== Gemini 적용 추천 (AI 랭킹 전용) ===")
    start = time.perf_counter()
    resp = recommend(request, restaurants, today=date(2026, 5, 31), enhancer=enhancer)
    elapsed = time.perf_counter() - start
    print(json.dumps(resp, ensure_ascii=False, indent=2))
    print(f"\n소요 시간: {elapsed * 1000:.0f} ms")


if __name__ == "__main__":
    main()
