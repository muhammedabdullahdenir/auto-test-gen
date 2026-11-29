#  This file was automatically generated using Pynguin.

import pytest
import sys
import math_utils

math_utils_ = sys.modules["math_utils"]


def test_0():
    var_35 = math_utils_.percent_change(old=-2075.33, new=2305.35)
    assert var_35 == pytest.approx(190.0223393410979, abs=0.01, rel=0.01)
    var_36 = 344.69
    math_utils_.percent_change(old=var_35, new=var_36)
    with pytest.raises(ValueError):
        math_utils_.percent_change(old=0, new=var_35)


def test_1():
    var_8 = 0.0
    var_9 = 932.65
    var_10 = math_utils_.safe_divide(a=var_8, b=var_9)
    assert var_10 == pytest.approx(0.0, abs=0.01, rel=0.01)
    var_13 = -1590.92
    var_14 = 2086.54
    var_15 = math_utils_.percent_change(old=var_13, new=var_14)
    assert var_15 == pytest.approx(176.24680092401778, abs=0.01, rel=0.01)


def test_2():
    var_10 = math_utils_.clamp(value=-2538, low=1, high=100)
    assert var_10 == 1
    var_11 = math_utils_.percent_change(old=3356.22, new=871.17)
    assert var_11 == pytest.approx(-285.2543131650539, abs=0.01, rel=0.01)
    var_12 = -1434.62
    var_13 = 0.0
    var_14 = math_utils_.safe_divide(a=var_12, b=var_13)
    assert var_14 == pytest.approx(0.0, abs=0.01, rel=0.01)
    var_15 = math_utils_.percent_change(old=complex(-2940.77332, -4446.22), new=-872.87)
    assert var_15 == (-236.90851100392956 - 509.37940357670675j)
    var_16 = 5313.31
    math_utils_.percent_change(old=var_16, new=var_12)
    with pytest.raises(ValueError):
        math_utils_.percent_change(
            old=0, new=b"\xe8\xb3M\xa6h\x1d#\x0b\xf2\tM\xfe~\x1d\x18"
        )


def test_3():
    var_34 = -639.81
    var_35 = 100
    with pytest.raises(ValueError):
        math_utils_.clamp(value=var_35, low=var_35, high=var_34)
