"""
easing.py — 이징(가속/감속) 함수 모음
t: 0.0 ~ 1.0 사이의 정규화된 시간 → 0.0 ~ 1.0 사이의 진행률 반환
"""
import math


def linear(t: float) -> float:
    return t


def in_quad(t: float) -> float:
    return t * t


def out_quad(t: float) -> float:
    return 1 - (1 - t) ** 2


def in_out_quad(t: float) -> float:
    if t < 0.5:
        return 2 * t * t
    return 1 - (-2 * t + 2) ** 2 / 2


def in_cubic(t: float) -> float:
    return t ** 3


def out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def in_out_cubic(t: float) -> float:
    if t < 0.5:
        return 4 * t ** 3
    return 1 - (-2 * t + 2) ** 3 / 2


def in_expo(t: float) -> float:
    if t == 0:
        return 0.0
    return 2 ** (10 * t - 10)


def out_expo(t: float) -> float:
    if t == 1:
        return 1.0
    return 1 - 2 ** (-10 * t)


def in_out_expo(t: float) -> float:
    if t == 0:
        return 0.0
    if t == 1:
        return 1.0
    if t < 0.5:
        return 2 ** (20 * t - 10) / 2
    return (2 - 2 ** (-20 * t + 10)) / 2


def in_elastic(t: float) -> float:
    c4 = (2 * math.pi) / 3
    if t == 0:
        return 0.0
    if t == 1:
        return 1.0
    return -(2 ** (10 * t - 10)) * math.sin((t * 10 - 10.75) * c4)


def out_elastic(t: float) -> float:
    c4 = (2 * math.pi) / 3
    if t == 0:
        return 0.0
    if t == 1:
        return 1.0
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * c4) + 1


def out_bounce(t: float) -> float:
    n1 = 7.5625
    d1 = 2.75
    if t < 1 / d1:
        return n1 * t * t
    elif t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    elif t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    else:
        t -= 2.625 / d1
        return n1 * t * t + 0.984375


def in_bounce(t: float) -> float:
    return 1 - out_bounce(1 - t)


# 이름 → 함수 매핑
EASING_FUNCTIONS: dict[str, callable] = {
    "linear":       linear,
    "in_quad":      in_quad,
    "out_quad":     out_quad,
    "in_out_quad":  in_out_quad,
    "in_cubic":     in_cubic,
    "out_cubic":    out_cubic,
    "in_out_cubic": in_out_cubic,
    "in_expo":      in_expo,
    "out_expo":     out_expo,
    "in_out_expo":  in_out_expo,
    "in_elastic":   in_elastic,
    "out_elastic":  out_elastic,
    "in_bounce":    in_bounce,
    "out_bounce":   out_bounce,
}


def get_easing(name: str) -> callable:
    fn = EASING_FUNCTIONS.get(name)
    if fn is None:
        raise ValueError(f"알 수 없는 이징: '{name}'. 사용 가능: {list(EASING_FUNCTIONS.keys())}")
    return fn
