# Third-party notices / 第三方材料声明

Review date: 2026-12-10. The root MIT license applies only to project-owned software and documentation that the maintainer has authority to license. It does not relicense third-party datasets, articles, external services, or dependencies.

## Optical constants
- RefractiveIndex.INFO database, M. N. Polyanskiy, DOI: https://doi.org/10.1038/s41597-023-02898-2.
- Database dedication: CC0 1.0, https://refractiveindex.info/about and https://creativecommons.org/publicdomain/zero/1.0/.
- MgF2 ordinary index: Dodge (1984), https://refractiveindex.info/?book=MgF2&page=Dodge-o&shelf=main. N-BK7: SCHOTT Sellmeier coefficients, https://refractiveindex.info/?book=BK7&page=SCHOTT&shelf=popular_glass.
- Only the referenced optical coefficients and locally calculated results are used; no experimental verification is claimed.

## Hydrogel research
- H. Liao et al., *Data-driven de novo design of super-adhesive hydrogels*, Nature (2025), https://doi.org/10.1038/s41586-025-09269-4.
- Upstream repository: https://github.com/sheng-hu/hydrogels; pinned data revision `999f3b2b8445243c81d21d6c822ff7d547303360`. The repository advertises MIT; the scope of that license for experimental CSVs has not been independently confirmed. The paper is offered under CC BY-NC-ND 4.0, https://creativecommons.org/licenses/by-nc-nd/4.0/; this is not a blanket data license or patent grant.
- Do not redistribute the source CSVs or detailed replay reference JSON while data permissions remain unresolved. Obtain the data from the original repository directly under its applicable terms. The download helper checks pinned file hashes. Retain only locally calculated aggregate benchmark metrics and aggregate replay summaries in the public snapshot; these are retrospective computations, not new experimental measurements. Detailed replay reference can remain local/private for comparison. See docs/HYDROGEL.md and docs/HYDROGEL_REPLAY.md.
- Historical documentation may reference the private detailed replay file; it is intentionally absent from a clean public snapshot. Full detailed reference comparison is then unavailable unless a permitted local reference is supplied.

## EVA literature
The evidence tools require separately supplied Copilot exports. Published papers, source datasets and full-text figures are not bundled in the reviewed release. Preserve provenance and verify each source's reuse terms before importing or distributing additional data. Citation does not itself grant redistribution permission.

## External software and services
- NumPy (optional hydrogel workflows): BSD-3-Clause, https://numpy.org/doc/stable/license.html.
- tmm (optional optical cross-check): MIT, https://github.com/sbyrnes321/tmm. Dependencies are installed separately, not vendored in this project.
- DeepSeek and OpenAI APIs: external services subject to provider terms. API keys must not be committed; only authorized, nonconfidential request text may be sent.

## Publication boundary
Keep original development history private until all historic contents are cleared; deleting a file from the current commit does not remove it from earlier commits. Prefer a separately reviewed clean public snapshot with no old Git history. Maintainer must confirm rights to license project code, including any employment-related rights. This notice records a conservative publication policy, not legal clearance.
