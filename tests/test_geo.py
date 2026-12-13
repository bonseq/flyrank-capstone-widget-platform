import httpx2 as httpx
import pytest

from app.core.config import get_settings
from app.services.geo import GeoEnricher


def test_real_providers_are_parsed_and_fallback_uses_fixed_urls(monkeypatch):
    calls = []
    original_client = httpx.Client

    def handler(request):
        calls.append(request.url.host)
        if request.url.host == "ip-api.com":
            return httpx.Response(503)
        return httpx.Response(200, json={"country_code": "AR", "city": "Córdoba"})

    monkeypatch.setattr(
        "app.services.geo.httpx.Client",
        lambda **kw: original_client(transport=httpx.MockTransport(handler), **kw),
    )
    settings = get_settings().model_copy(update={"geo_mode": "real"})
    result = GeoEnricher(settings).lookup("8.8.8.8")
    assert result == {"country_code": "AR", "city": "Córdoba", "provider": "b", "simulated": False}
    assert calls == ["ip-api.com", "ipapi.co"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"status": "fail"},
        {"status": "success", "countryCode": "<script>", "city": "X"},
        {"status": "success", "countryCode": "AR", "city": "x" * 101},
        ["invalid"],
    ],
)
def test_invalid_geo_responses_degrade_to_none(monkeypatch, payload):
    original_client = httpx.Client
    monkeypatch.setattr(
        "app.services.geo.httpx.Client",
        lambda **kw: original_client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload)), **kw
        ),
    )
    settings = get_settings().model_copy(update={"geo_mode": "real"})
    assert GeoEnricher(settings).lookup("8.8.8.8") is None


def test_timeouts_degrade_to_none(monkeypatch):
    original_client = httpx.Client

    def timeout(request):
        raise httpx.ReadTimeout("provider timeout", request=request)

    monkeypatch.setattr(
        "app.services.geo.httpx.Client",
        lambda **kw: original_client(transport=httpx.MockTransport(timeout), **kw),
    )
    assert (
        GeoEnricher(get_settings().model_copy(update={"geo_mode": "real"})).lookup("8.8.8.8")
        is None
    )


@pytest.mark.parametrize("ip", ["127.0.0.1", "192.168.1.1", "not-an-ip", "::1"])
def test_real_geo_never_sends_private_or_invalid_addresses(monkeypatch, ip):
    enricher = GeoEnricher(get_settings().model_copy(update={"geo_mode": "real"}))

    def unexpected(*_):
        pytest.fail("A private address must not trigger a provider request")

    monkeypatch.setattr(enricher, "provider", unexpected)
    assert enricher.lookup(ip) is None
