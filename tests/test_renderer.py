import pytest

from countmov.renderer import _hex_to_rgba, _shake_offset, _text_anchor


def test_text_anchor_mapping():
    assert _text_anchor("left") == "lm"
    assert _text_anchor("center") == "mm"
    assert _text_anchor("right") == "rm"
    assert _text_anchor("unknown") == "mm"


def test_shake_offset_zero_amount():
    assert _shake_offset(t=1.23, amount=0, freq=10) == (0, 0)


def test_shake_offset_changes_at_freq_boundary():
    first = _shake_offset(t=0.0, amount=5.0, freq=10)
    same_slot = _shake_offset(t=0.099, amount=5.0, freq=10)
    next_slot = _shake_offset(t=0.1, amount=5.0, freq=10)

    assert first == same_slot
    assert first != next_slot


def test_shake_offset_bounded():
    amount = 5.0
    x, y = _shake_offset(t=0.25, amount=amount, freq=10)

    assert -amount <= x <= amount
    assert -amount <= y <= amount


def test_hex_to_rgba_parses_rgb_and_rgba():
    assert _hex_to_rgba("#FFFFFF") == (255, 255, 255, 255)
    assert _hex_to_rgba("#FF000080") == (255, 0, 0, 128)

    with pytest.raises(ValueError):
        _hex_to_rgba("invalid")
