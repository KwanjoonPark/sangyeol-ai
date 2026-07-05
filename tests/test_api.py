"""FastAPI 엔드포인트 통합 테스트.

실행:
    python -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from main import app  # noqa: E402

# API 계층(검증/에러/필터링) 테스트는 LLM 호출 없이 결정론적으로 수행한다.
# 실제 Gemini 호출은 gemini_smoke.py 로 별도 검증.
main._enhancer = None

client = TestClient(app)

ENDPOINT = "/restaurant/recommend"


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


class ApiTest(unittest.TestCase):
    def test_health(self):
        res = client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_recommend_success(self):
        res = client.post(ENDPOINT, json=base_request())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("restaurants", body)
        self.assertTrue(len(body["restaurants"]) > 0)
        self.assertEqual(
            set(body["restaurants"][0].keys()),
            {"restaurantName", "description", "foodImages", "address"},
        )

    def test_location_not_found(self):
        res = client.post(ENDPOINT, json=base_request(finishLocation="북한산 우이동 입구"))
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json()["code"], "LOCATION_NOT_FOUND")

    def test_invalid_enum(self):
        res = client.post(ENDPOINT, json=base_request(descentTimeSlot="NIGHT"))
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], "INVALID_ENUM_VALUE")

    def test_invalid_input_negative(self):
        res = client.post(ENDPOINT, json=base_request(actualDuration=-10))
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], "INVALID_INPUT_VALUE")

    def test_invalid_input_missing_field(self):
        raw = base_request()
        del raw["descentTimeSlot"]
        res = client.post(ENDPOINT, json=raw)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], "INVALID_INPUT_VALUE")

    def test_error_body_schema(self):
        res = client.post(ENDPOINT, json=base_request(descentTimeSlot="NIGHT"))
        body = res.json()
        self.assertEqual(
            set(body.keys()),
            {"timestamp", "status", "error", "code", "message", "path"},
        )


if __name__ == "__main__":
    unittest.main()
