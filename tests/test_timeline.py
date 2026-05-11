import pytest

from countmov.timeline import Timeline
from countmov.config import ValueConfig, Keyframe, JitterConfig, ValueFormat


def make_timeline(keyframes, **kwargs):
    return Timeline(ValueConfig(keyframes=keyframes, **kwargs), total_duration=10.0)


def test_simple_two_keyframes_linear():
    timeline = make_timeline([
        Keyframe(t=0, v=0, ease="linear"),
        Keyframe(t=2, v=100),
    ])

    assert timeline.value_at(0) == pytest.approx(0)
    assert timeline.value_at(1) == pytest.approx(50)
    assert timeline.value_at(2) == pytest.approx(100)


def test_pause_holds_correct_value():
    timeline = make_timeline([
        Keyframe(t=0, v=0, ease="linear"),
        Keyframe(t=1, v=50, ease="linear", pause=0.5),
        Keyframe(t=2, v=100),
    ])

    assert timeline.value_at(0.5) == pytest.approx(25)
    assert timeline.value_at(1.0) == pytest.approx(50)
    assert timeline.value_at(1.25) == pytest.approx(50)
    assert timeline.value_at(1.5) == pytest.approx(50)

    after_reach = timeline.value_at(1.0 + 1e-6)
    assert after_reach == 50
    assert after_reach != pytest.approx(0)

    assert timeline.value_at(1.5 + 1e-6) == pytest.approx(50.00005)
    assert timeline.value_at(1.75) == pytest.approx(62.5)


def test_keyframes_auto_sort():
    config = ValueConfig(keyframes=[
        Keyframe(t=2, v=100),
        Keyframe(t=0, v=0, ease="linear"),
        Keyframe(t=1, v=50, ease="linear"),
    ])
    timeline = Timeline(config, total_duration=10.0)

    assert [kf.t for kf in config.keyframes] == [0, 1, 2]
    assert timeline.value_at(1.5) == pytest.approx(75)


def test_format_value_thousands_and_decimals():
    timeline = make_timeline(
        [
            Keyframe(t=0, v=0),
            Keyframe(t=1, v=1),
        ],
        format=ValueFormat(
            thousands=",",
            decimals=2,
            prefix="$",
            suffix=" USD",
        ),
    )

    assert timeline.format_value(12345.678) == "$12,345.68 USD"


def test_jitter_zero_amount():
    timeline = make_timeline(
        [
            Keyframe(t=0, v=0, ease="linear"),
            Keyframe(t=1, v=10),
        ],
        jitter=JitterConfig(amount=0, freq=30),
    )

    first = timeline.value_at(0.5)
    second = timeline.value_at(0.5)
    assert first == pytest.approx(5)
    assert second == pytest.approx(5)


def test_easing_unknown_raises():
    timeline = make_timeline([
        Keyframe(t=0, v=0, ease="unknown_easing"),
        Keyframe(t=1, v=10),
    ])

    with pytest.raises(ValueError):
        timeline.value_at(0.5)
