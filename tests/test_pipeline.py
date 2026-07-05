"""추천 파이프라인 단위 테스트.

실행:
    python -m unittest discover -s tests
"""

import sys
import unittest
from datetime import date
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from recommendation import (  # noqa: E402
    ErrorCode,
    RecommandError,
    load_restaurants,
    parse_request,
    recommend,
)

# 요일 고정 기준일
SUNDAY = date(2026, 5, 31)   # 모든 음식점 영업
MONDAY = date(2026, 6, 1)    # 무등산주막/무등산버섯 정기휴무


def base_request(**overrides) -> dict:
    req = {
        "selectedCourse": {"difficulty": "HARD", "standardDuration": 180},
        "finishLocation": "무등산 증심사 입구",
        "actualDuration": 210,
        "descentTimeSlot": "LUNCH",
        "partnerServiceType": "NONE",
    }
    req.update(overrides)
    return req


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.restaurants = load_restaurants()

    def _recommend(self, raw, today=SUNDAY):
        return recommend(parse_request(raw), self.restaurants, today=today)

    # --- 정상 케이스 -------------------------------------------------------
    def test_lunch_sunday_returns_restaurants(self):
        resp = self._recommend(base_request(descentTimeSlot="LUNCH"))
        self.assertTrue(len(resp["restaurants"]) > 0)
        # 응답 스키마 키 확인
        item = resp["restaurants"][0]
        self.assertEqual(
            set(item.keys()),
            {"restaurantName", "description", "foodImages", "address"},
        )

    def test_limit_caps_at_three(self):
        resp = self._recommend(base_request(descentTimeSlot="LUNCH"))
        self.assertLessEqual(len(resp["restaurants"]), 3)

    def test_partner_lunch_includes_all_partnered(self):
        resp = self._recommend(base_request(partnerServiceType="LUNCH"))
        self.assertTrue(len(resp["restaurants"]) > 0)

    # --- 영업시간 필터 -----------------------------------------------------
    def test_break_time_excludes_closed_kitchens(self):
        # 부곡정 라스트오더 19:30, BREAK_TIME(14:30-17:00) 와 겹침 → 포함
        resp = self._recommend(base_request(descentTimeSlot="BREAK_TIME"))
        names = [r["restaurantName"] for r in resp["restaurants"]]
        self.assertIn("부곡정", names)

    def test_monday_dinner_excludes_regular_holiday(self):
        # 월요일 저녁: 무등산주막/무등산버섯 휴무. 영업 중인 곳만 후보.
        resp = self._recommend(
            base_request(descentTimeSlot="DINNER", partnerServiceType="NONE"),
            today=MONDAY,
        )
        names = [r["restaurantName"] for r in resp["restaurants"]]
        self.assertNotIn("무등산주막", names)
        self.assertNotIn("무등산버섯", names)

    # --- 위치 에러 ---------------------------------------------------------
    def test_unknown_location_raises_location_not_found(self):
        with self.assertRaises(RecommandError) as ctx:
            self._recommend(base_request(finishLocation="북한산 우이동 입구"))
        self.assertEqual(ctx.exception.code, ErrorCode.LOCATION_NOT_FOUND[0])
        self.assertEqual(ctx.exception.status, 404)

    # --- 0건 에러 ----------------------------------------------------------
    def test_no_match_raises_restaurant_not_found(self):
        # 전북식당(10:00-21:00)만 무등산 권역에서 LUNCH 외 시간 가능하지만
        # 가게가 모두 닫힌 시간대를 강제하기 위해 월요일 + DINNER + DINNER 제휴 조합 중
        # 무등산버섯/주막 휴무, 나머지는 DINNER 제휴라 포함될 수 있으므로
        # 여기서는 location 은 맞고 시간 조건만 0건이 되는 케이스를 별도 구성.
        # 무등산버섯만 존재한다고 가정한 좁은 데이터로 검증.
        only_beoseot = [r for r in self.restaurants if r.id == "mudeungsan-beoseot"]
        with self.assertRaises(RecommandError) as ctx:
            recommend(
                parse_request(base_request(descentTimeSlot="DINNER")),
                only_beoseot,
                today=MONDAY,  # 무등산버섯 월요일 휴무
            )
        self.assertEqual(ctx.exception.code, ErrorCode.RESTAURANT_NOT_FOUND[0])

    # --- 입력/Enum 검증 ----------------------------------------------------
    def test_invalid_enum_value(self):
        with self.assertRaises(RecommandError) as ctx:
            parse_request(base_request(descentTimeSlot="NIGHT"))
        self.assertEqual(ctx.exception.code, ErrorCode.INVALID_ENUM_VALUE[0])

    def test_negative_duration_is_invalid_input(self):
        with self.assertRaises(RecommandError) as ctx:
            parse_request(base_request(actualDuration=-5))
        self.assertEqual(ctx.exception.code, ErrorCode.INVALID_INPUT_VALUE[0])

    def test_missing_required_field_is_invalid_input(self):
        raw = base_request()
        del raw["finishLocation"]
        with self.assertRaises(RecommandError) as ctx:
            parse_request(raw)
        self.assertEqual(ctx.exception.code, ErrorCode.INVALID_INPUT_VALUE[0])

    def test_error_to_dict_schema(self):
        err = RecommandError(ErrorCode.RESTAURANT_NOT_FOUND)
        body = err.to_dict()
        self.assertEqual(
            set(body.keys()),
            {"timestamp", "status", "error", "code", "message", "path"},
        )
        self.assertTrue(body["timestamp"].endswith("Z"))


if __name__ == "__main__":
    unittest.main()
