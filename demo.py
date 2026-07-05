"""추천 파이프라인 데모.

실행:
    python demo.py
"""

import json
import logging
from datetime import date

from recommendation import RecommandError, load_restaurants, parse_request, recommend

logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")


def run(label: str, raw_request: dict, today: date) -> None:
    print(f"\n=== {label} (기준일: {today:%Y-%m-%d %a}) ===")
    print("요청:", json.dumps(raw_request, ensure_ascii=False))
    try:
        request = parse_request(raw_request)
        restaurants = load_restaurants()
        response = recommend(request, restaurants, today=today)
        print("응답:", json.dumps(response, ensure_ascii=False, indent=2))
    except RecommandError as e:
        print("에러:", json.dumps(e.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # 2026-05-31 은 일요일. 무등산 모든 음식점이 일요일 영업.
    sunday = date(2026, 5, 31)
    # 2026-06-01 은 월요일. 무등산주막/무등산버섯은 월요일 정기휴무.
    monday = date(2026, 6, 1)

    # 1) 정상 - 점심 하산, 점심 제휴, 무등산 증심사
    run(
        "정상: 무등산 점심 하산",
        {
            "selectedCourse": {"difficulty": "HARD", "standardDuration": 180},
            "finishLocation": "무등산 증심사 입구",
            "actualDuration": 210,
            "descentTimeSlot": "LUNCH",
            "partnerServiceType": "LUNCH",
        },
        sunday,
    )

    # 2) 위치 없음 - 북한산은 데이터에 없음 → LOCATION_NOT_FOUND
    run(
        "위치 없음: 북한산",
        {
            "selectedCourse": {"difficulty": "NORMAL", "standardDuration": 120},
            "finishLocation": "북한산 우이동 입구",
            "actualDuration": 130,
            "descentTimeSlot": "LUNCH",
            "partnerServiceType": "NONE",
        },
        sunday,
    )

    # 3) 조건 0건 - 월요일 저녁이면 일부 휴무, 영업시간 윈도우 밖 가능 → RESTAURANT_NOT_FOUND 가능
    run(
        "조건 0건 가능: 월요일 저녁 (대부분 마감/휴무)",
        {
            "selectedCourse": {"difficulty": "EASY", "standardDuration": 90},
            "finishLocation": "무등산 증심사",
            "actualDuration": 90,
            "descentTimeSlot": "DINNER",
            "partnerServiceType": "DINNER",
        },
        monday,
    )

    # 4) Enum 오류 - 정의 외 시간대 → INVALID_ENUM_VALUE
    run(
        "Enum 오류: descentTimeSlot=NIGHT",
        {
            "selectedCourse": {"difficulty": "HARD", "standardDuration": 180},
            "finishLocation": "무등산 증심사",
            "actualDuration": 200,
            "descentTimeSlot": "NIGHT",
            "partnerServiceType": "NONE",
        },
        sunday,
    )

    # 5) 입력 오류 - 음수 소요시간 → INVALID_INPUT_VALUE
    run(
        "입력 오류: actualDuration 음수",
        {
            "selectedCourse": {"difficulty": "HARD", "standardDuration": 180},
            "finishLocation": "무등산 증심사",
            "actualDuration": -10,
            "descentTimeSlot": "LUNCH",
            "partnerServiceType": "NONE",
        },
        sunday,
    )
