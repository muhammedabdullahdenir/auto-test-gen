#  This file was automatically generated using Pynguin.

import pytest
import sys
import validation

validation_ = sys.modules["validation"]


def test_0():
    var_0 = validation_.is_adult(age=False)
    assert var_0 is False
    var_1 = 146
    var_2 = validation_.is_adult(age=var_1)
    assert var_2 is True
    validation_.is_adult(age=var_0)
    var_4 = validation_.is_adult(age=var_2)
    assert var_4 is False


def test_1():
    var_0 = -571
    with pytest.raises(ValueError):
        validation_.is_adult(age=var_0)
