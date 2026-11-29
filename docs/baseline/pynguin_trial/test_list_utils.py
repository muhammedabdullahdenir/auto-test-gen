#  This file was automatically generated using Pynguin.

import pytest
import sys
import list_utils

list_utils_ = sys.modules["list_utils"]


def test_0():
    var_0 = 2
    var_1 = [var_0, var_0, var_0, var_0, var_0]
    list_utils_.chunk_list(items=var_1, size=var_0)


def test_1():
    with pytest.raises(ValueError):
        list_utils_.chunk_list(items={}, size=False)


@pytest.mark.xfail(strict=True)
def test_2():
    list_utils_.chunk_list(
        items=complex(1974.0, -943.3047), size=complex(-783.5618611, 555.8)
    )
