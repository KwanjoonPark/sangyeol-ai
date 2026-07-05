"""restaurants.json 을 Restaurant 객체 목록으로 로드한다."""

from __future__ import annotations

import json
from pathlib import Path

from .enums import PartnerServiceType
from .models import DayHours, Restaurant, _parse_time

# 기본 데이터 파일: 프로젝트 루트의 restaurants.json
DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "restaurants.json"

_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _parse_day_hours(raw: dict) -> DayHours:
    return DayHours(
        is_open=bool(raw.get("isOpen", False)),
        open=_parse_time(raw.get("open")),
        close=_parse_time(raw.get("close")),
        last_order=_parse_time(raw.get("lastOrder")),
        note=raw.get("note"),
    )


def _parse_restaurant(raw: dict) -> Restaurant:
    location = raw.get("location", {})
    business_hours = {
        day: _parse_day_hours(raw["businessHours"][day])
        for day in _DAYS
        if day in raw.get("businessHours", {})
    }
    return Restaurant(
        id=raw["id"],
        name=raw["restaurantName"],
        main_menu=raw.get("mainMenu", ""),
        description=raw.get("description", ""),
        address=raw.get("address", ""),
        phone=raw.get("phone"),
        directions=raw.get("directions"),
        amenities=list(raw.get("amenities", [])),
        food_images=list(raw.get("foodImages", [])),
        mountain=location.get("mountain", ""),
        trail_area=location.get("trailArea", ""),
        partner_service_types=[
            PartnerServiceType(p) for p in raw.get("partnerServiceTypes", [])
        ],
        business_hours=business_hours,
        hours_note=raw.get("hoursNote"),
    )


def load_restaurants(path: str | Path | None = None) -> list[Restaurant]:
    """restaurants.json 을 읽어 Restaurant 리스트를 반환."""
    data_path = Path(path) if path is not None else DEFAULT_DATA_PATH
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    return [_parse_restaurant(r) for r in data.get("restaurants", [])]
