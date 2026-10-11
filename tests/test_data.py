import numpy as np
import pandas as pd
import pytest
from affine import Affine

from panel import _rating, _status
from zonal import R_EARTH, ne_code, row_area_km2


def test_row_areas_cover_the_sphere():
    t = Affine(0.5, 0, -180, 0, -0.5, 90)
    total = row_area_km2(t, 0, 360).sum() * 720
    assert total == pytest.approx(4 * np.pi * R_EARTH ** 2, rel=1e-9)


def test_ne_codes():
    Row = pd.Series
    assert ne_code(Row(dict(ADM0_A3="FRA", ISO_A3="-99", ISO_A3_EH="FRA"))) == "FRA"
    assert ne_code(Row(dict(ADM0_A3="KOS", ISO_A3="-99", ISO_A3_EH="-99"))) == "XKX"
    assert ne_code(Row(dict(ADM0_A3="SOL", ISO_A3="-99", ISO_A3_EH="-99"))) == "SOM"
    assert ne_code(Row(dict(ADM0_A3="CYN", ISO_A3="-99", ISO_A3_EH="-99"))) is None
    assert ne_code(Row(dict(ADM0_A3="CHN", ISO_A3="CHN", ISO_A3_EH="CHN"))) == "CHN"


def test_fh_cell_parsing():
    assert _rating(5) == 5 and _rating("2(5)") == 2 and np.isnan(_rating("-"))
    assert _status("F (NF)") == "F" and _status("NF") == "NF" and _status("-") is None
