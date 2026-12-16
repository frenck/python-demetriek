"""Asynchronous Python client for LaMetric TIME devices."""

import json

import pytest
from aioresponses import aioresponses
from yarl import URL

from demetriek import (
    App,
    AppWidget,
    Chart,
    Goal,
    GoalData,
    LaMetricDevice,
    Simple,
    Widget,
    step_rotation,
    visible_widget,
    widgets_in_rotation_order,
    with_visible_widget,
)

from .conftest import DEVICE_URL, load_fixture, request_json


async def test_app_next(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test switching to the next app."""
    url = f"{DEVICE_URL}/api/v2/device/apps/next"
    responses.put(url, status=200, body=load_fixture("apps_next.json"))

    await device.app_next()

    assert ("PUT", URL(url)) in responses.requests


async def test_app_previous(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test switching to the previous app."""
    url = f"{DEVICE_URL}/api/v2/device/apps/prev"
    responses.put(url, status=200, body=load_fixture("apps_prev.json"))

    await device.app_previous()

    assert ("PUT", URL(url)) in responses.requests


async def test_apps(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test getting the installed apps."""
    responses.get(
        f"{DEVICE_URL}/api/v2/device/apps",
        status=200,
        body=load_fixture("apps.json"),
    )

    apps = await device.apps()

    assert len(apps) == 6
    clock = apps["com.lametric.clock"]
    assert clock.package == "com.lametric.clock"
    assert clock.title == "Clock"
    assert clock.vendor == "LaMetric"
    assert clock.version == "2.8.10"
    assert clock.version_code == "44"

    # An action parameter constrained by a regular expression.
    alarm_time = clock.actions["clock.alarm"]["time"]
    assert alarm_time.data_type == "string"
    assert alarm_time.name == "time"
    assert alarm_time.required is False
    assert alarm_time.format == "[0-9]{2}:[0-9]{2}(?::[0-9]{2})?"

    # An action that takes no parameters.
    assert clock.actions["settings.dateFormats"] == {}

    # Trigger parameters carry no required flag.
    assert clock.triggers["alarm"]["snooze"].required is None

    widget = clock.widgets["1_com.lametric.clock"]
    assert widget.index == 0
    assert widget.package == "com.lametric.clock"
    assert widget.visible is True
    assert widget.settings == {"_title": "Clock"}

    # Apps with no actions leave the key out entirely.
    assert apps["com.lametric.custommessage"].actions == {}


async def test_app(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test getting a single installed app."""
    responses.get(
        f"{DEVICE_URL}/api/v2/device/apps/com.lametric.clock",
        status=200,
        body=load_fixture("app.json"),
    )

    app = await device.app(package="com.lametric.clock")

    assert app.package == "com.lametric.clock"
    assert app.title == "Clock"
    # This endpoint omits the widget visibility.
    assert app.widgets["1_com.lametric.clock"].visible is None


async def test_activate_widget(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test showing a specific widget."""
    url = (
        f"{DEVICE_URL}/api/v2/device/apps/com.lametric.clock"
        "/widgets/1_com.lametric.clock/activate"
    )
    responses.put(url, status=200, body=load_fixture("app_action.json"))

    await device.activate_widget(
        package="com.lametric.clock",
        widget_id="1_com.lametric.clock",
    )

    assert ("PUT", URL(url)) in responses.requests


async def test_app_action(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test running an app action with parameters."""
    url = (
        f"{DEVICE_URL}/api/v2/device/apps/com.lametric.clock"
        "/widgets/1_com.lametric.clock/actions"
    )
    responses.post(url, status=201, body=load_fixture("app_action.json"))

    await device.app_action(
        package="com.lametric.clock",
        widget_id="1_com.lametric.clock",
        action="clock.alarm",
        params={"enabled": True, "time": "07:00:00"},
        activate=True,
    )

    assert request_json(responses, "POST", url) == {
        "id": "clock.alarm",
        "params": {"enabled": True, "time": "07:00:00"},
        "activate": True,
    }


async def test_app_action_without_params(
    responses: aioresponses, device: LaMetricDevice
) -> None:
    """Test running an app action that takes no parameters."""
    url = (
        f"{DEVICE_URL}/api/v2/device/apps/com.lametric.stopwatch"
        "/widgets/5_com.lametric.stopwatch/actions"
    )
    responses.post(url, status=201, body=load_fixture("app_action.json"))

    data = await device.app_action(
        package="com.lametric.stopwatch",
        widget_id="5_com.lametric.stopwatch",
        action="stopwatch.reset",
    )

    assert request_json(responses, "POST", url) == {"id": "stopwatch.reset"}
    assert data == {}


async def test_app_action_returns_data(
    responses: aioresponses, device: LaMetricDevice
) -> None:
    """Test the data an app returns for an action is passed on.

    The payload is made up: a real radio that is not playing answers
    `radio.state` with empty data, which would not show the data is passed on.
    """
    url = (
        f"{DEVICE_URL}/api/v2/device/apps/com.lametric.radio"
        "/widgets/3_com.lametric.radio/actions"
    )
    responses.post(url, status=201, body=load_fixture("app_action_data.json"))

    data = await device.app_action(
        package="com.lametric.radio",
        widget_id="3_com.lametric.radio",
        action="radio.state",
    )

    assert data == {"state": "playing"}


async def test_update_widget(responses: aioresponses, device: LaMetricDevice) -> None:
    """Test pushing frames to a widget, such as one of the My Data DIY app."""
    url = (
        f"{DEVICE_URL}/api/v2/widget/update/com.lametric.diy.devwidget"
        "/db406c69bd5c4fec9a476eccef9683d6"
    )
    # The device answers a successful update with an empty JSON response.
    responses.post(url, status=200, body="")

    await device.update_widget(
        package="com.lametric.diy.devwidget",
        widget_id="db406c69bd5c4fec9a476eccef9683d6",
        frames=[
            Simple(text="21.5°C", icon=3219),
            Goal(icon=7956, data=GoalData(start=0, current=42, end=100, unit="%")),
            Chart(data=[1, 3, 5, 7, 5, 3, 1]),
        ],
    )

    assert request_json(responses, "POST", url) == {
        "frames": [
            {"text": "21.5°C", "icon": 3219},
            {
                "goalData": {"start": 0, "current": 42, "end": 100, "unit": "%"},
                "icon": 7956,
            },
            {"chartData": [1, 3, 5, 7, 5, 3, 1]},
        ]
    }


def _apps() -> dict[str, App]:
    """Return the installed apps of the fixture, the clock on screen."""
    return {
        package: App.from_dict(app)
        for package, app in json.loads(load_fixture("apps.json")).items()
    }


CLOCK = AppWidget("com.lametric.clock", "1_com.lametric.clock")
WEATHER = AppWidget("com.lametric.weather", "2_com.lametric.weather")
TIMER = AppWidget("com.lametric.countdown", "6_com.lametric.countdown")


def test_widgets_in_rotation_order() -> None:
    """Test the widgets in rotation order, several of one app included."""
    apps = _apps()
    apps["com.lametric.clock"].widgets["7_com.lametric.clock"] = Widget(
        index=6, package="com.lametric.clock", visible=False
    )
    apps["com.lametric.weather"].widgets["2_com.lametric.weather"].index = 9

    assert widgets_in_rotation_order(apps) == [
        CLOCK,
        AppWidget("com.lametric.custommessage", "3_com.lametric.custommessage"),
        AppWidget("com.lametric.radio", "4_com.lametric.radio"),
        AppWidget("com.lametric.stopwatch", "5_com.lametric.stopwatch"),
        TIMER,
        AppWidget("com.lametric.clock", "7_com.lametric.clock"),
        WEATHER,
    ]


def test_visible_widget() -> None:
    """Test finding the widget on screen."""
    apps = _apps()
    assert visible_widget(apps) == CLOCK

    apps["com.lametric.clock"].widgets["1_com.lametric.clock"].visible = False
    assert visible_widget(apps) is None


@pytest.mark.parametrize(
    ("step", "expected"),
    [(1, WEATHER), (-1, TIMER), (6, CLOCK)],
    ids=["next", "previous_wraps", "full_round"],
)
def test_step_rotation(step: int, expected: AppWidget) -> None:
    """Test working out the widget the device switches to."""
    assert step_rotation(_apps(), step) == expected


def test_step_rotation_nothing_visible() -> None:
    """Test no step is known while no widget is on screen."""
    apps = _apps()
    apps["com.lametric.clock"].widgets["1_com.lametric.clock"].visible = False

    assert step_rotation(apps, 1) is None


def test_with_visible_widget() -> None:
    """Test a copy of the apps with another widget on screen."""
    apps = _apps()

    switched = with_visible_widget(apps, WEATHER)

    assert visible_widget(switched) == WEATHER
    assert switched["com.lametric.weather"].widgets["2_com.lametric.weather"].visible
    assert not switched["com.lametric.clock"].widgets["1_com.lametric.clock"].visible
    # The original is left as it was.
    assert visible_widget(apps) == CLOCK


def test_widget_title() -> None:
    """Test the name of a widget, and a widget without one."""
    widget = _apps()["com.lametric.clock"].widgets["1_com.lametric.clock"]
    assert widget.title == "Clock"

    widget.settings = {"_title": "An other Clock"}
    assert widget.title == "An other Clock"

    widget.settings = {}
    assert widget.title is None
