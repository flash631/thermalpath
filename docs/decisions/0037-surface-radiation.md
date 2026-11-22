# Bracketed equilibrium for a uniform radiating surface

The radiation API uses outward flux so that cooling terms add in the steady
balance. Prescribed input remains positive inward. Radiation surroundings
and convection air have separate temperatures. All fluxes share one stated
surface area, avoiding implicit two-face factors.

The fourth-power difference is factored to reduce cancellation near equal
temperatures. The Stefan-Boltzmann constant uses a documented rounded
decimal value. Inputs are constant and the surface is opaque and diffuse
gray, facing large black isothermal surroundings through a nonparticipating
medium of refractive index one. This permits a small standalone calculation without changing the
linear network or plate equations.

A positive emissivity or convection coefficient makes the balance strictly
increasing for positive temperature. An explicit bracket therefore supports
bisection with a unique root in exact arithmetic. Requiring the bracket
keeps the temperature domain visible to the caller and avoids automatic
searches into an invalid material range. Failed brackets, lost arithmetic
range, exhausted iterations and stagnation raise errors.

The result reports radiation, convection, balance residual and numerical
bracket separately. A computed zero residual can terminate early; neither
that residual nor the bracket is an interval-arithmetic certificate.
Independent direct-power Decimal calculations and a separately written
Decimal Newton iteration check the new law and root solving. Exact limiting
forms check radiation-only and convection-only behavior. These synthetic
references establish numerical agreement for their fixtures, without
establishing emissivity data, physical validation or general error bounds.
