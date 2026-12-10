# GitHub publication checklist

This package is a publication-preparation derivative of v1.0.0 RC1, not a new scientific release. The scientific source files, examples and tests are unchanged. The original ZIP is preserved separately.

## Completed in this package

- Bilingual README introduction, architecture diagram and reproducible numerical demo.
- GitHub Actions regression workflow (not run on GitHub yet).
- Expanded ignore rules for local workspaces, secrets and downloaded data.
- Historical execution evidence excluded, except two hydrogel reference files needed by `rd_agent.acceptance` for comparison. New local test and optical results included. Historical docs may refer to original evidence not distributed here.
- No raw hydrogel CSVs, PDFs or original Copilot archive included.
- Release manifest regenerated for the contents of this package.

## Before public visibility

- Confirm that the author owns or has authorization to publish the code; choose a license deliberately. No license is granted by this checklist.
- Review all remaining source text, fixtures, example inputs and documentation for employer IP or confidential material, including material names, derived results and historical notes. Automated keyword checks cannot replace this step.
- Confirm permission to redistribute the two derived hydrogel reference JSON files and cite the upstream source; original data are not redistributed. Review `HYDROGEL.md` and `OPTICS.md` for third-party source attribution.
- Upload first to a private repository, verify hosted CI, then capture actual local UI screenshots with only non-sensitive data. Screenshots are not included because browser rendering has not been verified in this run.
- Retain RC1 status until open acceptance gates are resolved. Do not describe this as production-ready or experimentally validated.

## Local upload instructions

Create an empty private repository named `materials-rd-agent` on GitHub (no pre-created README). From the extracted folder:

```bash
git init -b main
git add .
git status
git commit -m "Prepare Materials R&D Agent RC1 for review"
git remote add origin https://github.com/suqingqi/materials-rd-agent.git
git push -u origin main
```

Review `git status` and the staged files before committing. Authenticate via GitHub's normal mechanism; never paste a token into the repository. If the repository already exists, check its contents and history instead of overwriting it.
