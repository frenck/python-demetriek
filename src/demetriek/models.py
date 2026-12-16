"""Models for LaMetric."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, time
from ipaddress import IPv4Address
from typing import Any, NamedTuple

from awesomeversion import AwesomeVersion
from mashumaro import field_options
from mashumaro.config import BaseConfig
from mashumaro.mixins.orjson import DataClassORJSONMixin

from .const import (
    DEVICE_MODELS,
    AlarmSound,
    BrightnessMode,
    DeviceMode,
    DeviceState,
    DisplayType,
    NotificationIconType,
    NotificationPriority,
    NotificationSound,
    NotificationSoundCategory,
    NotificationType,
    StreamFillType,
    StreamRenderMode,
    StreamStatus,
    WifiMode,
)


@dataclass(kw_only=True)
class Range(DataClassORJSONMixin):
    """Object holding an integer range."""

    range_max: int = field(metadata=field_options(alias="max"))
    range_min: int = field(metadata=field_options(alias="min"))

    class Config(BaseConfig):
        """Range model configuration."""

        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class Audio(DataClassORJSONMixin):
    """Object holding the audio state of an LaMetric device."""

    available: bool = True
    volume: int | None = None
    volume_limit: Range | None = None
    volume_range: Range | None = None


@dataclass(kw_only=True)
class API(DataClassORJSONMixin):
    """Object holding the API version and endpoints of an LaMetric device."""

    api_version: AwesomeVersion
    endpoints: dict[str, str] = field(default_factory=dict)


@dataclass(kw_only=True)
class BluetoothLowEnergy(DataClassORJSONMixin):
    """Object holding the Bluetooth Low Energy state of an LaMetric device."""

    active: bool | None = None
    advertising: bool | None = None
    connectable: bool | None = None


@dataclass(kw_only=True)
class AuthChallenge(DataClassORJSONMixin):
    """Object holding a challenge to get the API key of an LaMetric device."""

    challenge_id: str = field(metadata=field_options(alias="uuid"))
    duration: int

    # Seen so far: "in-progress", "resolved", and "expired" once the time
    # runs out. Kept as text, so a state not seen yet does not break parsing.
    state: str

    @property
    def resolved(self) -> bool:
        """Return whether the button on the device has been pressed."""
        return self.state == "resolved"

    class Config(BaseConfig):
        """AuthChallenge model configuration."""

        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class Bluetooth(DataClassORJSONMixin):
    """Object holding the Bluetooth state of an LaMetric device."""

    active: bool | None = None
    address: str | None = None
    available: bool
    discoverable: bool | None = None
    low_energy: BluetoothLowEnergy | None = None
    name: str | None = None
    pairable: bool | None = None


@dataclass(kw_only=True)
class DisplayScreensaverTimeBased(DataClassORJSONMixin):
    """Object holding the time based screensaver mode of an LaMetric device."""

    enabled: bool
    end_time: time | None = None
    start_time: time | None = None

    # Derived by the device from start_time/end_time, which are in GMT.
    local_end_time: time | None = None
    local_start_time: time | None = None


@dataclass(kw_only=True)
class DisplayScreensaverWhenDark(DataClassORJSONMixin):
    """Object holding the when dark screensaver mode of an LaMetric device."""

    enabled: bool


@dataclass(kw_only=True)
class DisplayScreensaverScreenOff(DataClassORJSONMixin):
    """Object holding the screen off screensaver mode of an LaMetric device."""

    enabled: bool


@dataclass(kw_only=True)
class DisplayScreensaverModes(DataClassORJSONMixin):
    """Object holding the screensaver modes of an LaMetric device."""

    time_based: DisplayScreensaverTimeBased
    when_dark: DisplayScreensaverWhenDark | None = None
    screen_off: DisplayScreensaverScreenOff | None = None


@dataclass(kw_only=True)
class DisplayScreensaver(DataClassORJSONMixin):
    """Object holding the screensaver data of an LaMetric device."""

    enabled: bool
    modes: DisplayScreensaverModes | None = None
    widget: str | None = None


@dataclass(kw_only=True)
class Display(DataClassORJSONMixin):
    """Object holding the display state of an LaMetric device."""

    brightness: int
    brightness_mode: BrightnessMode
    brightness_range: Range | None = None
    brightness_limit: Range | None = None
    display_type: DisplayType | None = field(
        default=None, metadata=field_options(alias="type")
    )
    height: int
    on: bool | None = None
    screensaver: DisplayScreensaver | None = None
    width: int

    class Config(BaseConfig):
        """Display model configuration."""

        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class Wifi(DataClassORJSONMixin):
    """Object holding the Wi-Fi state of an LaMetric device."""

    available: bool
    encryption: str | None = None
    mode: WifiMode
    rssi: int | None = None

    # A device that is (re)connecting to its Wi-Fi network leaves these out,
    # or reports them as null. Seen on a real TIME, home-assistant/core#97575.
    active: bool | None = None
    ip: IPv4Address | None = None
    mac: str | None = None
    netmask: str | None = None
    ssid: str | None = None


@dataclass(kw_only=True)
class Device(DataClassORJSONMixin):
    """Object holding the state of an LaMetric device."""

    audio: Audio | None = None
    bluetooth: Bluetooth | None = None
    device_id: str = field(metadata=field_options(alias="id"))
    display: Display
    mode: DeviceMode
    model: str
    name: str
    os_version: AwesomeVersion
    serial_number: str
    update: Update | None = field(
        metadata=field_options(alias="update_available"), default=None
    )
    wifi: Wifi

    @property
    def model_name(self) -> str | None:
        """Return the product name for the reported model.

        None if the reported model is not a known one.
        """
        return DEVICE_MODELS.get(self.model)

    class Config(BaseConfig):
        """Device model configuration."""

        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class Update(DataClassORJSONMixin):
    """Object holding the update state of an LaMetric device."""

    version: AwesomeVersion


@dataclass(kw_only=True)
class AppParameter(DataClassORJSONMixin):
    """Object holding a parameter of an app action or trigger."""

    data_type: str
    name: str

    # A regular expression the value has to match, when the device
    # constrains it.
    format: str | None = None

    # Absent on trigger parameters.
    required: bool | None = None


@dataclass(kw_only=True)
class Widget(DataClassORJSONMixin):
    """Object holding a widget of an app on an LaMetric device."""

    index: int
    package: str

    # Free form, and specific to the app it belongs to.
    settings: dict[str, Any] = field(default_factory=dict)

    # Only reported when listing all apps.
    visible: bool | None = None

    @property
    def title(self) -> str | None:
        """Return the name of the widget, as given in the LaMetric app.

        None when the device does not report one.
        """
        return self.settings.get("_title")


@dataclass(kw_only=True)
class App(DataClassORJSONMixin):
    """Object holding an app installed on an LaMetric device."""

    package: str
    title: str
    vendor: str
    version: AwesomeVersion
    version_code: str

    # Keyed by action or trigger name, holding their parameters by name.
    # Apps without any actions leave the key out entirely.
    actions: dict[str, dict[str, AppParameter]] = field(default_factory=dict)
    triggers: dict[str, dict[str, AppParameter]] = field(default_factory=dict)

    # Keyed by widget ID.
    widgets: dict[str, Widget] = field(default_factory=dict)


class AppWidget(NamedTuple):
    """Reference to a widget of an app on an LaMetric device."""

    package: str
    widget_id: str


def widgets_in_rotation_order(apps: Mapping[str, App]) -> list[AppWidget]:
    """Return the widgets of the apps, in the order the device rotates them.

    Args:
    ----
        apps: The installed apps, as reported by `LaMetricDevice.apps()`.

    Returns:
    -------
        The widgets, in rotation order.

    """
    return [
        widget
        for _, widget in sorted(
            (widget.index, AppWidget(package, widget_id))
            for package, app in apps.items()
            for widget_id, widget in app.widgets.items()
        )
    ]


def visible_widget(apps: Mapping[str, App]) -> AppWidget | None:
    """Return the widget on screen.

    Args:
    ----
        apps: The installed apps, as reported by `LaMetricDevice.apps()`.

    Returns:
    -------
        The widget on screen, None when no widget is.

    """
    for package, app in apps.items():
        for widget_id, widget in app.widgets.items():
            if widget.visible:
                return AppWidget(package, widget_id)
    return None


def step_rotation(apps: Mapping[str, App], step: int) -> AppWidget | None:
    """Return the widget the device moves to when switching to another one.

    The device does not say which widget it switched to; it follows the
    rotation. Use 1 for `LaMetricDevice.app_next()` and -1 for
    `LaMetricDevice.app_previous()`.

    Args:
    ----
        apps: The installed apps, as reported by `LaMetricDevice.apps()`.
        step: The number of places to move through the rotation.

    Returns:
    -------
        The widget moved to, or None when no widget is on screen.

    """
    if (visible := visible_widget(apps)) is None:
        return None
    rotation = widgets_in_rotation_order(apps)
    return rotation[(rotation.index(visible) + step) % len(rotation)]


def with_visible_widget(apps: Mapping[str, App], widget: AppWidget) -> dict[str, App]:
    """Return a copy of the apps, with the given widget on screen.

    For example to show a switch right away, without fetching the apps
    from the device again.

    Args:
    ----
        apps: The installed apps, as reported by `LaMetricDevice.apps()`.
        widget: The widget on screen.

    Returns:
    -------
        The apps, with only the given widget visible.

    """
    return {
        app_package: replace(
            app,
            widgets={
                app_widget_id: replace(
                    app_widget,
                    visible=AppWidget(app_package, app_widget_id) == widget,
                )
                for app_widget_id, app_widget in app.widgets.items()
            },
        )
        for app_package, app in apps.items()
    }


@dataclass(kw_only=True)
class Chart(DataClassORJSONMixin):
    """Object holding the chart frame of an LaMetric notification."""

    data: list[int] = field(metadata=field_options(alias="chartData"))
    # How long the frame stays on screen, in milliseconds.
    duration: int | None = None

    class Config(BaseConfig):
        """Chart model configuration."""

        omit_none = True
        serialize_by_alias = True
        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class Simple(DataClassORJSONMixin):
    """Object holding the simple frame of an LaMetric notification."""

    icon: int | str | None = None
    text: str
    # How long the frame stays on screen, in milliseconds.
    duration: int | None = None

    class Config(BaseConfig):
        """Simple model configuration."""

        omit_none = True


@dataclass(kw_only=True)
class GoalData(DataClassORJSONMixin):
    """Object holding the goal data of an LaMetric notification."""

    current: int
    end: int
    start: int
    unit: str | None = None

    class Config(BaseConfig):
        """Goal data model configuration."""

        omit_none = True


@dataclass(kw_only=True)
class Goal(DataClassORJSONMixin):
    """Object holding the goal frame of an LaMetric notification."""

    data: GoalData = field(metadata=field_options(alias="goalData"))
    icon: int | str | None = None
    # How long the frame stays on screen, in milliseconds.
    duration: int | None = None

    class Config(BaseConfig):
        """Goal model configuration."""

        omit_none = True
        serialize_by_alias = True
        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class Sound(DataClassORJSONMixin):
    """Object holding the notification sound state of an LaMetric device."""

    category: NotificationSoundCategory | None = None
    repeat: int = 1
    sound: AlarmSound | NotificationSound = field(metadata=field_options(alias="id"))

    def __post_init__(self) -> None:
        """Infer the category of the sound."""
        if self.category is not None:
            return

        if self.sound in AlarmSound:
            self.category = NotificationSoundCategory.ALARMS

        if self.sound in NotificationSound:
            self.category = NotificationSoundCategory.NOTIFICATIONS

    class Config(BaseConfig):
        """Sound model configuration."""

        serialize_by_alias = True
        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class SoundURL(DataClassORJSONMixin):
    """Sound URL model configuration."""

    url: str
    type: str = "mp3"
    fallback: Sound | None = None

    class Config(BaseConfig):
        """Sound URL model configuration."""

        omit_none = True


@dataclass(kw_only=True)
class Model(DataClassORJSONMixin):
    """Object holding the notification model of an LaMetric device."""

    cycles: int = 1
    frames: list[Chart | Goal | Simple]
    sound: SoundURL | Sound | None = None

    class Config(BaseConfig):
        """Model configuration."""

        omit_none = True


@dataclass(kw_only=True)
class Notification(DataClassORJSONMixin):
    """Object holding a LaMetric notification."""

    created: datetime | None = None
    expiration_date: datetime | None = None
    icon_type: NotificationIconType | None = None
    # The device only accepts "lifetime", not the "lifeTime" its docs show.
    life_time: int | None = field(
        default=None,
        metadata=field_options(alias="lifetime"),
    )
    model: Model
    notification_id: int | None = field(
        default=None,
        metadata=field_options(alias="id"),
    )
    notification_type: NotificationType | None = field(
        default=None,
        metadata=field_options(alias="type"),
    )
    priority: NotificationPriority | None = None
    updated: datetime | None = None

    class Config(BaseConfig):
        """Notification model configuration."""

        serialize_by_alias = True
        omit_none = True


@dataclass(kw_only=True)
class StreamCanvasSize(DataClassORJSONMixin):
    """Object holding the size of a stream canvas."""

    height: int
    width: int


@dataclass(kw_only=True)
class StreamCanvas(DataClassORJSONMixin):
    """Object holding a stream canvas of an LaMetric device."""

    size: StreamCanvasSize


@dataclass(kw_only=True)
class StreamCanvases(DataClassORJSONMixin):
    """Object holding the stream canvases of an LaMetric device."""

    pixel: StreamCanvas | None = None

    # Only the SKY has triangular pixels.
    triangle: StreamCanvas | None = None


@dataclass(kw_only=True)
class Stream(DataClassORJSONMixin):
    """Object holding the stream state of an LaMetric device."""

    canvas: StreamCanvases
    features: list[str] = field(default_factory=list)
    port: int
    protocol: str
    status: StreamStatus
    version: str


@dataclass(kw_only=True)
class StreamFadingPixels(DataClassORJSONMixin):
    """Object holding the settings of the fading pixels stream effect."""

    fade_speed: float = 0.005
    pixel_base: float = 0.05
    pixel_fill: float = 1
    smooth: bool = True


@dataclass(kw_only=True)
class StreamSession(DataClassORJSONMixin):
    """Object holding a started stream on an LaMetric device."""

    fill_type: StreamFillType
    port: int
    render_mode: StreamRenderMode
    session_id: str
    status: StreamStatus


@dataclass(kw_only=True)
class User(DataClassORJSONMixin):
    """Object holding LaMetric User information."""

    apps_count: int
    email: str
    name: str
    private_apps_count: int
    private_device_count: int
    user_id: int = field(metadata=field_options(alias="id"))

    class Config(BaseConfig):
        """User model configuration."""

        allow_deserialization_not_by_alias = True


@dataclass(kw_only=True)
class CloudDevice(DataClassORJSONMixin):
    """Object holding the state of an LaMetric device from the Cloud."""

    api_key: str = field(repr=False)
    created_at: datetime
    device_id: int = field(metadata=field_options(alias="id"))
    ip: IPv4Address = field(metadata=field_options(alias="ipv4_internal"))
    mac: str
    name: str
    # Only the device list reports the product code and state, a single
    # device fetched by its ID comes without them.
    product_code: str | None = None
    serial_number: str
    ssid: str = field(metadata=field_options(alias="wifi_ssid"))
    state: DeviceState | None = None
    updated_at: datetime

    class Config(BaseConfig):
        """CloudDevice model configuration."""

        allow_deserialization_not_by_alias = True
