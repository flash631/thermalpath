# Radial power from conductivity integrals

Date: 2026-12-07.

Prescribed temperatures on a homogeneous shell allow radial Fourier conduction
to be integrated directly. The existing conductivity table already supplies
the signed temperature integral. Two separate functions expose the cylinder
and sphere geometries without changing the network or plate equations.

The result is total power, positive radially outward. Cylinder length is
explicit, which avoids confusing total watts with watts per unit length.
All geometry and temperature inputs are validated before an equal-temperature
return. Zero inner radius is excluded because the problem specifies two
distinct shell surfaces.

The cylindrical denominator uses `log1p` of the relative gap to retain precision
when radii are adjacent floating-point values. An overflowing relative gap
uses a difference of logarithms with a large separation. The spherical formula
uses the radius difference directly. Both calculations use mantissa/exponent
scaling for products and division, and reject nonfinite or lost nonzero power.

Verification uses exact rational conductivity antiderivatives and 90-digit
Decimal geometric resistances. A Machin arctangent identity supplies pi
independently of the production constant. Expected values never call the
production table integration or power functions. Analytical limits, sign and
scale laws, and subdivided shells provide additional checks.

This closed-form model has no mesh or iteration tolerance. Roundoff and input
precision remain relevant, especially near adjacent radii and at subnormal
power. The existing table's conservative numerical restrictions are retained.
No physical measurement or external solver comparison supports this delivery.
