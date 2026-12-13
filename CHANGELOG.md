# Changelog

All notable changes to this project are documented in this file. The project follows
[Semantic Versioning](https://semver.org/). Versions `v0.1.0` through `v0.4.0` were committed
on May 13-14, 2026; later versions are dated on their release commits.

## [Unreleased]

No changes yet.

## [v1.3.0] - 2026-12-13

### Added

- Added a fixed 60/40 train/validation routing eval dataset (8 positive + 8 negative queries per
  skill) plus an offline dataset validator.
- Added the activation eval harness (`run_activation_evals`), metric summarizer, and Matplotlib
  chart renderer under `scripts/evals/`.
- Added a full-run routing evaluation section with charts and per-chart explanations to the README.
- Added `pyproject.toml` and `uv.lock`; CI installs Python dependencies through `uv`.

### Changed

- Scoped the three report skills to repo-local delivery and moved the LaTeX delivery steps into a
  single pointer instead of per-skill duplication.
- Hardened the Windows installer: TUNA mirror is per-invocation, MiKTeX auto-install and
  non-interactive mode are CI-only with an explicit `-AutoInstall` opt-in, and the package database
  is refreshed before install.
- Restructured SDL and CI cache prose into tables and trimmed redundant README sections.

### Removed

- Removed the PDF bot commit job, the `latex-devenv-pdf-bot` workflow, and `CODEOWNERS`.

## [v1.2.0] - 2026-12-13

### Changed

- Stopped tracking generated PDFs in Git; CI uploads them as artifacts only.
- Hardened the skill eval fixtures and wired skill-package validation into CI.
- Rewrote the Git history to drop personal scratch notes and historical PDFs; reset the tag and
  release set to a single clean `v1.2.0`.

## [v1.1.0] - 2026-11-06

### Added

- Added distinct report workflows (engineering capstone, engineering research, startup funding)
  with routing evals and SDL CLI coverage.
- Added the Skill Dependency Ledger (`scripts/ltx_deps.py`) for task-scoped LaTeX package audits.

### Fixed

- Recovered incomplete Windows MiKTeX caches and made empty dependency audits non-blocking.
- Kept template builds working when templates declare no direct packages.

## [v1.0.2] - 2026-08-18

### Changed

- Moved PDF updates to a dedicated GitHub App token and hardened the build script argument
  handling.
- Isolated template mounts and reduced the container build context.

## [v1.0.1] - 2026-08-17

### Added

- Documented dual-platform CI for the `v1.0.x` line.

## [v1.0.0] - 2026-08-17

### Added

- Validated every template on both Windows/MiKTeX and Podman/TeX Live.
- Added cached Podman apt builds, CJK font fallbacks, non-interactive safeguards, Chinese README,
  and PDF commit-back automation.

## [v0.4.0] - 2026-05-14

### Changed

- Standardized line endings and fixed PowerShell syntax errors.

### Fixed

- Fixed CI PATH and privilege handling.

## [v0.3.0] - 2026-05-13

### Added

- Standardized the cross-platform setup and CI/CD pipeline.

## [v0.2.1] - 2026-05-13

### Added

- Added professional CI/CD orchestration.

## [v0.2.0] - 2026-05-13

### Changed

- Made infrastructure setup idempotent and non-invasive to the host environment.

## [v0.1.0] - 2026-05-13

### Added

- Initial release of the ltx-engine automation suite.

[Unreleased]: https://github.com/autentisitet/latex-report-delivery/compare/v1.3.0...main
[v1.3.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v1.3.0
[v1.2.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v1.2.0
[v1.1.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v1.1.0
[v1.0.2]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v1.0.2
[v1.0.1]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v1.0.1
[v1.0.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v1.0.0
[v0.4.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v0.4.0
[v0.3.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v0.3.0
[v0.2.1]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v0.2.1
[v0.2.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v0.2.0
[v0.1.0]: https://github.com/autentisitet/latex-report-delivery/releases/tag/v0.1.0
