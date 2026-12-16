"""Asynchronous Python client for LaMetric TIME devices."""

from typing import Any

import pytest
from aioresponses import aioresponses
from yarl import URL

from demetriek import LaMetricDevice, RadioStation

from .conftest import DEVICE_URL, load_fixture, request_json

APP_URL = f"{DEVICE_URL}/api/v2/device/apps/com.lametric.radio"

ACTIONS_URL = (
    f"{DEVICE_URL}/api/v2/device/apps/com.lametric.radio"
    "/widgets/4_com.lametric.radio/actions"
)


@pytest.mark.parametrize(
    ("method", "kwargs", "body"),
    [
        ("radio_play", {}, {"id": "radio.play"}),
        (
            "radio_play",
            {"station": 0},
            {"id": "radio.play.at", "params": {"idx": 0}},
        ),
        ("radio_stop", {}, {"id": "radio.stop"}),
        ("radio_next", {}, {"id": "radio.next"}),
        ("radio_previous", {}, {"id": "radio.prev"}),
    ],
    ids=["play", "play_station", "stop", "next", "previous"],
)
async def test_radio(
    responses: aioresponses,
    device: LaMetricDevice,
    method: str,
    kwargs: dict[str, Any],
    body: dict[str, Any],
) -> None:
    """Test controlling the radio runs the action on the radio widget."""
    responses.get(APP_URL, status=200, body=load_fixture("app_radio.json"))
    responses.post(ACTIONS_URL, status=201, body=load_fixture("app_action.json"))

    await getattr(device, method)(**kwargs)

    assert request_json(responses, "POST", ACTIONS_URL) == body


async def test_radio_stations(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test getting the stations, from the web interface of the device."""
    url = (
        "https://127.0.0.2/api/v1/apps/com.lametric.radio/4_com.lametric.radio/settings"
    )
    responses.get(APP_URL, status=200, body=load_fixture("app_radio.json"))
    # The web interface does not mark its JSON as such.
    responses.get(
        url,
        status=200,
        body=load_fixture("radio_settings.json"),
        content_type="text/plain",
    )

    stations = await device.radio_stations()

    assert [station.name for station in stations] == [
        "Music Assistant",
        "NPO Radio 1",
        "NPO Radio 2",
        "NPO 3FM",
    ]
    assert stations[1] == RadioStation(
        name="NPO Radio 1",
        streams=["http://icecast.omroep.nl/radio1-bb-mp3"],
        station_id="4ab949e3-67f4-4039-82f1-312d01b45ff4",
        logo="https://www.nporadio1.nl/svg/npo_radio1_logo.svg",
        tags="news",
    )
    # A station added by its stream has no more than its name and streams.
    assert stations[0] == RadioStation(
        name="Music Assistant", streams=["http://192.168.1.2:8000/mpd.mp3"]
    )

    # The web interface takes the API key from a cookie, not from basic auth.
    request = responses.requests[("GET", URL(url))][0]
    assert request.kwargs["auth"] is None
    assert request.kwargs["headers"]["Cookie"] == (
        "no-auth-challenge=1; authorization=abc:"
    )
