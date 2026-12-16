# Shell temperatures in resistance coordinates

Date: 2026-12-16.

A positive conductivity table makes its temperature integral strictly
increasing. In a homogeneous source-free shell, steady Fourier conduction
makes this integral linear in the accumulated radial resistance. Inverting
that relation gives a unique monotone temperature between prescribed surfaces.

The cylinder uses a logarithmic radial coordinate; the sphere uses an
inverse-radius coordinate. Each boundary distance is evaluated independently.
This retains a small distance near a surface when subtracting a nearly-one
fraction from one would lose it. Cylinder logarithms use relative gaps.
Sphere fractions use ratios of radial differences, avoiding reciprocal
subtraction and intermediate products of radii.

The existing bracketed conductivity inversion operates on the resulting
dimensionless interval. It anchors its local integral at the nearer boundary
in resistance coordinates, which need not be the nearer boundary in metres.
This shares the tested iteration and range checks with the slab calculation.
A separate immutable result describes the radial temperature, signed integral
residual, numerical bracket and iteration count. Cylinder length cancels and
is therefore absent from the profile API.

Verification uses exact rational conductivity primitives and a 90-digit
quadratic inverse with independent logarithmic or reciprocal geometry.
Subdivision powers use independent integrals of the computed temperatures.
These checks address equation and implementation errors. They do not establish
material accuracy or validate the purely radial physical assumptions.

Boundary values and equal-temperature cases return exactly after validation.
Interior fractions or integral targets lost to zero are rejected. Numerical
brackets are not certified intervals; geometric and integral roundoff can
change residual signs. The conservative floating-point limits remain explicit.
