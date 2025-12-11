"""Simple CLI to check today's rain forecast for a city using Open-Meteo."""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Optional


GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@dataclass
class Location:
    name: str
    latitude: float
    longitude: float
    country: Optional[str] = None


def fetch_json(url: str) -> dict:
    """Fetch JSON from a URL with minimal dependencies."""
    with urllib.request.urlopen(url) as response:
        if response.status != 200:
            raise RuntimeError(f"Request failed with status {response.status}")
        body = response.read().decode("utf-8")
        return json.loads(body)


def geocode_city(city: str) -> Optional[Location]:
    """Resolve a city name to coordinates using Open-Meteo's geocoding API."""
    query = urllib.parse.urlencode({"name": city, "count": 1})
    data = fetch_json(f"{GEOCODE_URL}?{query}")
    results = data.get("results") or []
    if not results:
        return None
    first = results[0]
    return Location(
        name=first.get("name", city),
        latitude=first["latitude"],
        longitude=first["longitude"],
        country=first.get("country"),
    )


def get_today_precip_probability(location: Location) -> Optional[float]:
    """Return today's max precipitation probability (0-100) for the location."""
    params = urllib.parse.urlencode(
        {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "daily": "precipitation_probability_max",
            "forecast_days": 1,
            "timezone": "auto",
        }
    )
    data = fetch_json(f"{FORECAST_URL}?{params}")
    daily = data.get("daily") or {}
    probs = daily.get("precipitation_probability_max") or []
    if not probs:
        return None
    return float(probs[0])


def make_recommendation(probability: float) -> str:
    """Convert precipitation probability into a simple recommendation."""
    if probability >= 70:
        return "High chance of rain. Bring an umbrella ☔!"
    if probability >= 40:
        return "Rain possible. Pack a light rain jacket just in case."
    return "Low chance of rain. No umbrella needed today."


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check today's rain chances for a city."
    )
    parser.add_argument(
        "city",
        help="City name to check (e.g., 'London', 'San Francisco').",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    location = geocode_city(args.city)
    if not location:
        print(f"Could not find coordinates for '{args.city}'.")
        return 1

    probability = get_today_precip_probability(location)
    if probability is None:
        print("Could not retrieve today's precipitation probability.")
        return 1

    place = location.name
    if location.country:
        place = f"{place}, {location.country}"
    print(f"Location: {place}")
    print(f"Today's max rain probability: {probability:.0f}%")
    print(make_recommendation(probability))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

