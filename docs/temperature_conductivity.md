# Temperature-dependent slab conduction

`TabulatedConductivity` describes a positive conductivity using a table of
temperature and conductivity pairs. `slab_conduction_power` uses that table
to calculate steady heat flow between prescribed end temperatures.

```python
from thermalpath import TabulatedConductivity, slab_conduction_power

# Synthetic values: k(T) = 1 + T/100 W/(m K).
material = TabulatedConductivity((200, 400, 800), (3, 5, 9))
print(material.at_temperature(300))  # 4.0 W/(m K)
print(material.integral(300, 600))  # 1650.0 W/m
print(
    slab_conduction_power(
        600, 300, thickness_m=0.01, area_m2=0.02, conductivity=material
    )
)  # 3300.0 W, from side 1 to side 2
```

These values are a mathematical example, not measurements of a material.
The runnable version is [examples/temperature_conductivity.py](../examples/temperature_conductivity.py).

## Inputs and signs

The table accepts tuples or lists with 2 through 1024 paired values. Temperatures
must be positive kelvin values in strictly increasing order. Conductivities
must be positive in W/(m K). Both sequences are copied to immutable tuples.
Repeated or unordered temperatures, mismatched lengths, nonfinite values,
booleans and nonnumeric entries raise `ValueError`.

`at_temperature(T)` returns linear interpolation inside the closed interval
from the first to the last knot. At a knot it returns the stored value exactly.
There is no extrapolation or silent sorting. Positive endpoint values keep
every linear segment positive, including nonmonotone tables.

`integral(T_from, T_to)` returns the signed integral of conductivity with
respect to temperature, in W/m. It is positive for increasing bounds,
negative for decreasing bounds and zero for equal valid bounds.

`slab_conduction_power(T1, T2, ...)` returns watts, positive from side 1 to side 2.
Thickness is the positive distance between those ends, in metres; area is the
positive, uniform cross-sectional area, in square metres. Both end temperatures
must lie within the table. All inputs are validated even when the end
temperatures are equal.

## Governing model

For steady one-dimensional conduction without heat generation or lateral loss,
the heat flux q is constant. Fourier's law is

```text
q = -k(T) dT/dx
Q = A q = (A/L) integral from T2 to T1 of k(T) dT
```

The integral has units W/m and A/L has units m, giving Q in watts.
The slab contains one homogeneous isotropic material whose conductivity depends
only on temperature. There is no contact resistance, phase change, internal
source, radiation, convection or energy storage in this calculation.

Because k is positive, its integral is strictly increasing with temperature.
The transformed temperature therefore varies linearly with position, and its
inverse gives a unique monotone physical temperature profile between the
prescribed ends. The API returns the heat flow, not that profile.
Constant conductivity reduces to `Q = k*A*(T1-T2)/L`.

The integration splits at every table knot between the requested bounds.
For each clipped linear segment, its endpoint average times its temperature
width is the exact integral in real arithmetic. Local integration avoids
subtracting large primitive values for close temperatures. Positive segment
contributions are summed with `math.fsum`; geometry scaling uses binary
mantissas and exponents to avoid avoidable intermediate overflow.

## Evidence and limits

Independent exact rational line equations and antiderivatives check increasing,
decreasing, constant and nonmonotone tables. The references do not call the
production interpolation or integration methods to obtain expected values.
The [verification record](devlog/day40.md) gives the cases, tolerances and results.

Arithmetic outside the supported floating-point range raises `ValueError`.
Checks reject nonfinite values and required positive intermediates lost to zero.
These conservative checks may reject a calculation whose exact final result
would be finite. Subnormal values have no uniform relative-accuracy guarantee.
Integrating the supplied piecewise-linear function accurately does not establish
that it represents a real material accurately. Callers must assess the source,
temperature range and uncertainty of their own material data.

This standalone API does not add temperature-dependent properties to the network
or plate solvers. Physical validation and matched external-tool comparison have
not been performed.

## References

- NASA, [Passive Thermal Control Engineering Guidebook, revision 4](https://ntrs.nasa.gov/api/citations/20230013900/downloads/NASA%20Thermal%20Control%20Engineering%20Guidebook%20v4.pdf),
  section 4.2.1, page 42 (2023): Fourier conduction and the role of
  temperature-dependent conductivity. The integral formula above follows by
  integrating Fourier's law under the stated slab assumptions.
- COMSOL 6.4, [Interpolation](https://doc.comsol.com/6.4/doc/com.comsol.help.comsol/comsol_ref_definitions.21.067.html):
  temperature/conductivity tables, linear interpolation and extrapolation choices.
  This documentation is contextual support; no COMSOL benchmark was run.
