# Temperature-dependent slab conduction

`TabulatedConductivity` describes a positive conductivity using a table of
temperature and conductivity pairs. `slab_conduction_power` uses that table
to calculate steady heat flow between prescribed end temperatures.
`solve_slab_temperature` calculates the temperature at a chosen position
under the same slab assumptions.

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
prescribed ends. `slab_conduction_power` returns the heat flow;
`solve_slab_temperature` evaluates the temperature at one position.
Constant conductivity reduces to `Q = k*A*(T1-T2)/L`.

The integration splits at every table knot between the requested bounds.
For each clipped linear segment, its endpoint average times its temperature
width is the exact integral in real arithmetic. Local integration avoids
subtracting large primitive values for close temperatures. Positive segment
contributions are summed with `math.fsum`; geometry scaling uses binary
mantissas and exponents to avoid avoidable intermediate overflow.

## Temperature inside the slab

```python
from thermalpath import TabulatedConductivity, solve_slab_temperature

material = TabulatedConductivity((200, 400, 800), (3, 5, 9))
result = solve_slab_temperature(
    600, 300, position_m=0.005, thickness_m=0.01, conductivity=material
)
print(f"Midpoint temperature: {result.temperature_k:.6f} K")
print(f"Integral residual: {result.integral_residual_w_m:.3e} W/m")
```

This synthetic example gives 470.087713 K at the midpoint. A linear
interpolation of the end temperatures would give 450 K, which does not solve
this variable-conductivity problem. The independent analytical expression is
`T(x) = sqrt((1-x/L)*(T1+100)**2 + (x/L)*(T2+100)**2) - 100` for this table.
The runnable [slab example](../examples/slab_temperature.py) evaluates five
positions and prints the signed total heat flow separately.

Position is measured in metres from side 1 and must lie within `[0,L]`.
Cross-sectional area is absent because it cancels from the temperature profile
when both end temperatures are prescribed. The result is immutable and includes
`temperature_k`, `integral_residual_w_m`, `bracket_k` and `iterations`.
Endpoints and equal-temperature cases return exactly with zero iterations,
after validation of every input.

With `U'(T)=k(T)`, the transformed equation is

```text
U(T(x)) = (1-x/L) U(T1) + (x/L) U(T2)
```

The calculation bisects the temperature interval between the two ends.
It evaluates a local conductivity integral from the spatially nearer end,
which avoids subtracting almost equal full-domain primitive values. If that
end is colder, the residual is `integral(Tlow,T)-target`; if hotter, it is
`target-integral(T,Thigh)`. Here `target` is the positive full end-to-end
integral multiplied by the distance fraction to the chosen end. The residual
increases with temperature and has units W/m. It is an integral-equation
diagnostic, not a heat-balance residual in watts.

The default stopping width is `temperature_tolerance_k=1e-10` K, with at most
`max_iterations=200` updates. A computed zero residual also stops the iteration.
The solver raises `ValueError` for invalid inputs, unsupported arithmetic,
iteration exhaustion or stagnation above the requested tolerance. The reported
bracket is numerical: floating-point integral errors can affect residual signs.
In particular, small conductivity increases the temperature sensitivity to an
integral error, since `dT/dU=1/k`. Neither a narrow bracket nor a small residual
certifies material accuracy or a universal temperature-error bound.

## Evidence and limits

Independent exact rational line equations and antiderivatives check increasing,
decreasing, constant and nonmonotone tables. The references do not call the
production interpolation or integration methods to obtain expected values.
The [verification record](devlog/day40.md) gives the cases, tolerances and results.
The [temperature-inversion record](devlog/day41.md) compares bisection with
independent rational primitives and high-precision quadratic inversion. It
also checks constant power between calculated interior temperatures.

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
- J. C. Freeman, [NASA/TM-2004-212900](https://ntrs.nasa.gov/citations/20040082339),
  section II.A, equations (1)-(3), page 3 (2004): conductivity integration
  transforms the steady heat equation. The homogeneous slab formula above is
  derived from that governing equation with zero internal heating and prescribed
  end temperatures. The report's semiconductor calculations are not reproduced
  or used as validation of this API.
