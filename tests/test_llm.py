"""AI 랭커 정합화/폴백 로직 테스트 (네트워크 호출 없음)."""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from recommendation import load_restaurants, parse_request, recommend  # noqa: E402
from recommendation.llm import RankedId, reconcile  # noqa: E402

SUNDAY = date(2026, 5, 31)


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


class ReconcileTest(unittest.TestCase):
    def setUp(self):
        self.restaurants = load_restaurants()

    def test_reorders_by_llm_order(self):
        cands = self.restaurants[:3]  # 부곡정, 대호식당, 무등산주막
        ids = [RankedId(id=cands[2].id), RankedId(id=cands[0].id), RankedId(id=cands[1].id)]
        result = reconcile(cands, ids, limit=3)
        self.assertEqual([r.id for r in result], [cands[2].id, cands[0].id, cands[1].id])

    def test_unknown_id_ignored(self):
        cands = self.restaurants[:2]
        ids = [RankedId(id="존재하지않는id"), RankedId(id=cands[0].id)]
        result = reconcile(cands, ids, limit=3)
        result_ids = [r.id for r in result]
        self.assertNotIn("존재하지않는id", result_ids)
        self.assertIn(cands[0].id, result_ids)

    def test_missing_candidate_appended(self):
        cands = self.restaurants[:3]
        # LLM 이 1개만 반환 → 나머지는 원래 순서로 뒤에 보충
        ids = [RankedId(id=cands[2].id)]
        result = reconcile(cands, ids, limit=3)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0].id, cands[2].id)
        # 나머지는 원래 순서(0, 1)로 보충
        self.assertEqual([r.id for r in result[1:]], [cands[0].id, cands[1].id])

    def test_duplicate_id_used_once(self):
        cands = self.restaurants[:2]
        ids = [RankedId(id=cands[0].id), RankedId(id=cands[0].id), RankedId(id=cands[1].id)]
        result = reconcile(cands, ids, limit=3)
        self.assertEqual([r.id for r in result], [cands[0].id, cands[1].id])

    def test_limit_applied(self):
        cands = self.restaurants[:5]
        ids = [RankedId(id=r.id) for r in cands]
        result = reconcile(cands, ids, limit=2)
        self.assertEqual(len(result), 2)


class PipelineRankerTest(unittest.TestCase):
    """recommend() 에 랭커를 주입했을 때 동작/폴백 검증 (가짜 랭커 사용)."""

    def setUp(self):
        self.restaurants = load_restaurants()

    def test_ranker_order_used_description_static(self):
        def fake_ranker(request, candidates, limit):
            # 마지막 후보를 맨 앞으로
            return ([candidates[-1]] + candidates[:-1])[:limit]

        resp = recommend(
            parse_request(base_request()),
            self.restaurants,
            today=SUNDAY,
            enhancer=fake_ranker,
        )
        first = resp["restaurants"][0]
        # 랭커가 맨 앞으로 올린 후보(=원래 마지막)가 1순위
        self.assertEqual(first["restaurantName"], self.restaurants[:5][-1].name)
        self.assertTrue(first["description"])  # description 은 원본(정적) 유지

    def test_ranker_failure_falls_back(self):
        def broken_ranker(request, candidates, limit):
            raise RuntimeError("Gemini 장애")

        resp = recommend(
            parse_request(base_request()),
            self.restaurants,
            today=SUNDAY,
            enhancer=broken_ranker,
        )
        # 폴백: 결과가 비지 않고 정적 순서/description 유지
        self.assertTrue(len(resp["restaurants"]) > 0)
        bugok = next(r for r in resp["restaurants"] if r["restaurantName"] == "부곡정")
        self.assertIn("무등산 한식 맛집", bugok["description"])

    def test_no_ranker_uses_static_order(self):
        resp = recommend(parse_request(base_request()), self.restaurants, today=SUNDAY)
        names = [r["restaurantName"] for r in resp["restaurants"]]
        # 큐레이션 순서(데이터 순) 유지
        self.assertEqual(names[0], "부곡정")


if __name__ == "__main__":
    unittest.main()
