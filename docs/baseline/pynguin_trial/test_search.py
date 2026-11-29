#  This file was automatically generated using Pynguin.

import pytest
import sys
import search

search_ = sys.modules["search"]


def test_0():
    var_0 = []
    var_1 = 3746
    var_2 = search_.binary_search(items=var_0, target=var_1)
    assert var_2 == -1


@pytest.mark.xfail(strict=True)
def test_1():
    var_0 = 37
    var_1 = [var_0, var_0]
    var_2 = search_.binary_search(items=var_1, target=False)
    assert var_2 == -1
    search_.binary_search(items=var_0, target=var_1)


@pytest.mark.xfail(strict=True)
def test_2():
    var_0 = 3
    var_1 = 0
    var_2 = [var_0, var_1, var_1]
    var_3 = search_.binary_search(items=var_2, target=var_1)
    assert var_3 == 1
    var_4 = abs
    var_5 = search_.binary_search(items=(), target=var_4)
    assert var_5 == -1
    search_.binary_search(items=var_2, target=var_1)
    search_.binary_search(items=var_5, target=var_1)


@pytest.mark.xfail(strict=True)
def test_3():
    var_0 = -349
    var_1 = 1186
    var_2 = 770
    var_3 = [var_0, var_1, var_0, var_1, var_2]
    var_4 = search_.binary_search(items=var_3, target=var_2)
    assert var_4 == -1
    var_5 = 3168
    var_6 = search_.binary_search(items=var_3, target=var_5)
    assert var_6 == -1
    var_7 = bool
    search_.binary_search(items=var_1, target=var_7)
