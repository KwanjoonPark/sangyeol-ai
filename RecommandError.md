# RecommandError

API 분류: API Response
태그: Error

Body / Parameter / Header / Query

```json
{
  "timestamp": "2026-05-17T20:15:30.123Z",
  "status": 400,
  "error": "Bad Request",
  "code": "INVALID_INPUT_VALUE",
  "message": "잘못된 요청 형식입니다. 입력값을 확인해주세요.",
  "path": "restarurantRecommand"
}
```

| **HTTP Status** | **Error Code** | **에러 메시지 예시** | **발생 사유** |
| --- | --- | --- | --- |
| **400 Bad Request** | `INVALID_INPUT_VALUE` | "잘못된 요청 형식입니다. 입력 값을 확인해주세요." | 필수 값이 누락되었거나 숫자가 음수인 경우 |
| **400 Bad Request** | `INVALID_ENUM_VALUE` | "지원하지 않는 시간대 또는 난이도 코드입니다." | Enum 정의 외의 문자열이 들어온 경우 (예: `LUNCH` 대신 `NIGHT`) |
| **404 Not Found** | `LOCATION_NOT_FOUND` | "해당 하산 위치를 찾을 수 없습니다." | `finishLocation`에 입력된 이름이 DB에 없을 때 |
| **404 Not Found** | `RESTAURANT_NOT_FOUND` | "조건에 맞는 음식점이 존재하지 않습니다." | 하산 시간, 제휴 여부 필터링 결과가 0건일 때 |
| **500 Server Error** | `INTERNAL_SERVER_ERROR` | "서버 내부 오류가 발생했습니다. 잠시 후 다시 시도해주세요." | DB 연동 실패, 오픈 API 장애 등 서버 자체 오류 |