"""Independent high-precision antiderivatives and resistance references."""

from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product

import pytest

from thermalpath import Convection, TabulatedConductivity, solve_slab_convection

KNOTS = (200.0, 300.0, 400.0, 600.0)
TABLES = ((2.0, 2.0, 2.0, 2.0), (1.0, 3.0, 2.0, 5.0), (5.0, 2.0, 4.0, 1.0))
PAIRS = ((250, 450), (450, 250), (300, 400), (400, 300), (225, 575), (575, 225))
CASES = list(product(TABLES, PAIRS, (0.01, 0.1, 1.0), ((5, 20), (100, 10), (40, 40))))


def reference(values, pair, length, films):
    """Use 80-digit primitives and signed flux, independent of production."""
    with localcontext() as context:
        context.prec = 80
        knots = [Decimal.from_float(x) for x in KNOTS]
        ks = [Decimal.from_float(x) for x in values]
        ta, tb = map(Decimal, pair)
        ha, hb = map(Decimal, films)
        length = Decimal.from_float(length)

        def primitive(t):
            total = Decimal(0)
            for index in range(3):
                a, b = knots[index : index + 2]
                if t <= a:
                    break
                end = min(t, b)
                slope = (ks[index + 1] - ks[index]) / (b - a)
                intercept = ks[index] - slope * a
                total += slope * (end**2 - a**2) / 2 + intercept * (end - a)
            return total

        bound = (ta - tb) / (1 / ha + 1 / hb)
        low, high = sorted((Decimal(0), bound))
        for _ in range(300):
            q = (low + high) / 2
            residual = primitive(ta - q / ha) - primitive(tb + q / hb) - q * length
            if residual > 0:
                low = q
            else:
                high = q
        q = (low + high) / 2
        return tuple(map(float, (ta - q / ha, tb + q / hb, q)))


@pytest.mark.parametrize("values,pair,length,films", CASES)
def test_decimal_family(values, pair, length, films):
    expected1, expected2, expected_q = reference(values, pair, length, films)
    result = solve_slab_convection(
        Convection(films[0], pair[0]),
        Convection(films[1], pair[1]),
        thickness_m=length,
        area_m2=0.3,
        conductivity=TabulatedConductivity(KNOTS, values),
    )
    assert abs(result.temperature1_k - expected1) <= 2e-9
    assert abs(result.temperature2_k - expected2) <= 2e-9
    assert abs(result.heat_flux_w_m2 - expected_q) <= 2e-7 + 2e-12 * abs(expected_q)
    assert abs(result.power_w - 0.3 * expected_q) <= 2e-7 + 2e-12 * abs(
        0.3 * expected_q
    )
    assert abs(result.conduction_residual_w_m2) <= 2e-7
    assert (
        abs(films[0] * (pair[0] - result.temperature1_k) - result.heat_flux_w_m2)
        <= 2e-7
    )
    assert (
        abs(films[1] * (result.temperature2_k - pair[1]) - result.heat_flux_w_m2)
        <= 2e-7
    )
    assert result.bracket_w_m2[0] <= result.heat_flux_w_m2 <= result.bracket_w_m2[1]
    assert result.bracket_w_m2[1] - result.bracket_w_m2[0] <= 1e-9


@pytest.mark.parametrize(
    "k,length,h1,h2", list(product((1, 4, 20), (1, 2), (2, 10), (5, 20)))
)
def test_constant_property_exact_resistances(k, length, h1, h2):
    q = Fraction(100) / (Fraction(1, h1) + Fraction(length, k) + Fraction(1, h2))
    result = solve_slab_convection(
        Convection(h1, 400),
        Convection(h2, 300),
        thickness_m=length,
        area_m2=2,
        conductivity=TabulatedConductivity((200, 600), (k, k)),
    )
    assert result.heat_flux_w_m2 == pytest.approx(float(q), rel=0, abs=1e-8)
    assert result.temperature1_k == pytest.approx(float(400 - q / h1), rel=0, abs=2e-9)
    assert result.temperature2_k == pytest.approx(float(300 + q / h2), rel=0, abs=2e-9)
