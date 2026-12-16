# Changelog

## [2.0.0] - 2026-12-16

### Changed

- Bump to 2.0.0 for Cleep ≥ 0.2.1 delivery
- Add declarative `scripts/postinst.json` (InstallManifest v1)
- Add black/isort pre-commit hooks, `.codacy.yml`, `pyproject.toml`, richer `.gitignore`
- Drop unused `MODULE_LABEL`; flesh out `MODULE_LONGDESCRIPTION`
- `set_mode` raises `CommandError` when GPIOs cannot be driven (instead of returning `false`)

### Added

- `_on_start` re-applies stored modes on GPIOs after boot
- `add_area` validates gpio1/gpio2 (non-empty, distinct)

### Fixed

- gpio2 apply error log labeled as gpio1
- Config list `cl-empty` attribute quoting
- Frontend RPC handlers skip success toasts when `response.error`
- README gpio pin example matched to J1 #1 = gpio1 / J1 #3 = gpio2

## [1.0.0] - 2024-01-11

### Added

- First release
