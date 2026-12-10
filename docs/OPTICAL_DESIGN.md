# v0.4.0 bounded optical inverse design
Purpose: given a known planar material stack and allowed thickness range, search one existing layer's thickness, predict spectral performance, reject violating candidates, and return a reproducible experiment shortlist. Not a general optical optimizer or a powder-filled EVA simulator.

## Contract
`optical_inverse_design` (registered read-only tool) accepts exactly:
- `structure`: same input as `optical_spectrum` (incident, layers, exit, wavelengths_nm). Initial thickness is valid and serves as comparison; other layers stay fixed.
- `layer_index`: zero-based index of the layer to vary.
- `grid_nm`: integer `min`, `max`, `step`, inclusive, max must lie on grid. 0–1,000,000 nm, max 2001 candidates and 250,000 layer-wavelength evaluations.
- `objective`: `min_mean_R` or `max_mean_T`.
- `constraints`: optional limits within the object: `max_mean_R`, `max_R`, `min_mean_T`, `min_T`; all fractions 0–1, not percentages. `max_R` and `min_T` apply to every sampled wavelength; means are unweighted sample averages, not photopic, solar-weighted, or continuous-band integrals.
- `top_k`: integer 1–20.

The program exhaustively enumerates the finite grid, calculates each spectrum, rejects constraints, sorts feasible candidates by objective and then smaller thickness for exact ties, and independently re-invokes the full forward tool on recommended structures. Tests also compare the recommended spectra to the separate characteristic-matrix reference in `tests/test_optics.py`. No claim of continuous/global material optimum. Output contains scan, ranked recommendations with spectra, source links, original input, initial metrics, units, origin, outcome, candidate counts and warnings. `status: OK` means computation completed; check `outcome` and `feasible_count`, not status alone. `no_feasible_design_on_grid` has empty recommendations. CLI exit 3 means no feasible candidate; 0 feasible, 1 execution error, 2 invalid input/CLI error. Output file is never overwritten.

## Reproducible public-data example
`examples/mgf2_inverse.json`: air / MgF2 (Dodge ordinary index, scalar bulk approximation) / semi-infinite N-BK7 (SCHOTT); normal incidence, k=0 approximation, 400–700 nm every 5 nm. Vary thickness from 50 to 150 nm at 1 nm. Objective min mean R; constraints max R ≤ 0.025, mean R ≤ 0.018. These illustrative targets are developer-selected, not a product specification. Actual run: 101 candidates, 32 feasible (72–103 nm inclusive), best 94 nm (mean R=0.014455644535584644, max R=0.019141826576481967). Next 95 and 93 nm. Uncoated comparison mean R=0.04253401687642188. A separate target max R≤0.005 on same grid returned 0 feasible, no recommendations (CLI exit 3). See JSON outputs under release_evidence/v0_4_0/.

## Boundaries and gate
No manufacturing tolerance evaluation, oblique incidence, haze, scattering, incoherent thick substrates, rear surface, anisotropy, whole-glass optical metrics or measured validation. External tmm installation retried in current environment and failed (no matching distribution available from configured index); tmm test remains skipped. Internal analytical and independent matrix checks passed. This is a partial S2 gate, not a waiver of external validation. Keep optical scope fixed; move on to independent hydrogel metadata/license and modeling work with open gates recorded. No requirement to extend optical software before v1.0.
