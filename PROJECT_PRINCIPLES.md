# Project identity and preservation principles

Confirmed by the user, 2026-11-08.

The OpenCV rendering engine and the project's own algorithms and solutions are
its central identity and highest-priority assets. This future Python package is
our own implementation. R ComplexHeatmap provides an appearance and capability
reference; parity work must extend the existing engine and retain its independent
architecture, performance-oriented choices and every existing custom capability.

- Keep OpenCV/NumPy and the native SVG/PDF sinks as the production drawing path.
- Do not replace the core with R, Matplotlib/pyplot or another Python plotter.
- Preserve original numerical/data defaults and existing public functionality.
- Add R-like styling/features as compatible extensions. Any unavoidable conflict
  must be documented and resolved in favor of preserving the project's own
  capabilities unless the user explicitly authorizes a change.
- Test existing identity-bound data/order, custom callbacks and fast/bounded
  rendering paths during each package. Do not claim large sparse guarantees
  without the planned P08 evidence.
