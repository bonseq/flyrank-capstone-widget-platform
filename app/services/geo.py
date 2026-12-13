import ipaddress
import json
import re

import httpx2 as httpx

from app.core.config import Settings, get_settings


class GeoUnavailable(Exception):
    pass


class GeoEnricher:
    def __init__(self, settings: Settings):
        self.settings = settings

    def lookup(self, ip: str) -> dict | None:
        if self.settings.geo_mode == "real":
            try:
                if not ipaddress.ip_address(ip).is_global:
                    return None
            except ValueError:
                return None
        for provider in ("a", "b"):
            try:
                result = self.provider(provider, ip)
                country, city = result["country_code"], result["city"]
                if not isinstance(country, str) or not re.fullmatch(r"[A-Z]{2}", country):
                    raise GeoUnavailable
                if not isinstance(city, str) or len(city) > 100:
                    raise GeoUnavailable
                return {
                    "country_code": country,
                    "city": city,
                    "provider": provider,
                    "simulated": self.settings.geo_mode == "mock",
                }
            except (GeoUnavailable, httpx.HTTPError, ValueError, KeyError, TypeError):
                continue
        return None

    def provider(self, name: str, ip: str) -> dict:
        if self.settings.geo_mode == "mock":
            if getattr(self.settings, f"geo_mock_{name}_down"):
                raise GeoUnavailable
            return {"country_code": "AR", "city": "Córdoba"}
        url = (
            f"http://ip-api.com/json/{ip}?fields=status,countryCode,city"
            if name == "a"
            else f"https://ipapi.co/{ip}/json/"
        )
        with httpx.Client(timeout=self.settings.geo_timeout_seconds, trust_env=False) as client:
            with client.stream("GET", url) as response:
                response.raise_for_status()
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > 16384:
                        raise GeoUnavailable
                payload = json.loads(body)
        if not isinstance(payload, dict):
            raise GeoUnavailable
        if name == "a":
            if payload.get("status") != "success":
                raise GeoUnavailable
            return {"country_code": payload.get("countryCode"), "city": payload.get("city", "")}
        if payload.get("error"):
            raise GeoUnavailable
        return {"country_code": payload.get("country_code"), "city": payload.get("city", "")}


def get_geo_enricher() -> GeoEnricher:
    return GeoEnricher(get_settings())
