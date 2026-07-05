# RecommandRequest

API 분류: API Request
태그: Request

```json
{
  "selectedCourse": {
    "difficulty": "HARD",
    "standardDuration": 180
  },
  "finishLocation": "북한산 우이동 입구",
  "actualDuration": 210,
  "descentTimeSlot": "LUNCH",
  "partnerServiceType": "LUNCH_SPECIAL"
}
```

difficulty (난이도)

| **Enum Code** | **명칭** | **설명** |
| --- | --- | --- |
| `EASY` | 쉬움 | 초보자 코스 (산책로 위주) |
| `NORMAL` | 보통 | 일반적인 등산 코스 |
| `HARD` | 어려움 | 경사가 가파르거나 바위가 많은 코스 |
| `EXPERT` | 매우 어려움 | 전문가 및 숙련자용 코스 |

descentTimeSlot (하산시간대)

| **Enum Code** | **명칭** | **일반적인 시간 기준 (예시)** |
| --- | --- | --- |
| `LUNCH` | 점심 | 11:30 ~ 14:30 |
| `BREAK_TIME` | 브레이크 타임 | 14:30 ~ 17:00 |
| `DINNER` | 저녁 | 17:00 ~ 21:00 |

partnerServiceType (제휴구분)

| **Enum Code** | **명칭** | **설명** |
| --- | --- | --- |
| `LUNCH` | 점심 제휴 | 점심 특선, 낮 시간대 제휴 할인 등 적용 |
| `DINNER` | 저녁 제휴 | 저녁 메인 요리, 주류 연계 제휴 등 적용 |
| `NONE` | 제휴 없음 | 제휴 여부와 상관없이 전체 검색할 경우 |