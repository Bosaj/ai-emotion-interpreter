# Changelog

All notable changes to this project are documented here. Format: [Keep a Changelog](https://keepachangelog.com/), versioning: [SemVer](https://semver.org/).

## [Unreleased]
### Added
- Browser tab icon and logo: a face inside camera corners (`web/favicon.svg`, `favicon.ico`, `apple-touch-icon.png`, `icon-192/512.png`), a web app manifest, and the logo beside the page title. `tests/web_icons.test.mjs` checks the links and files.

## [0.7.0] - 2026-12-15
### Changed
- The page is camera-only: the personality questionnaire is gone.
- The cue rules moved into one model file, `src/emotion_ai/cue_model.json`, read by both `core.py` and the page, with the research behind each rule. `docs/MODEL.md` explains it and lists the sources.

### Added
- A "tired" estimate from PERCLOS (eyes at least 80% closed) over the last minute, and an eye-pattern panel (gaze down, blink rate, share of time with eyes nearly closed). Tiredness does not trigger the help note.

### Removed
- `IPIPBigFiveQuestionnaire`, its English, Arabic and French item banks, `web/ipip.js` and their tests.

## [0.6.0] - 2026-12-15
### Added
- The whole page in Arabic (right to left), French and English, with a language switcher; the choice is kept in the browser (`web/i18n.js`).
- Arabic IPIP-50 from Zeinoun et al. (2017) with its own keys, and an unofficial French translation of Goldberg's items. `IPIPBigFiveQuestionnaire.build_50_item_bank` and `score_responses` take a `language` (`en`, `ar`, `fr`).

## [0.5.0] - 2026-12-14
### Added
- Live page in `web/` (static, deployed on Vercel): opt-in camera cues that estimate whether a face looks in pain, sad or tense, with levels, capped confidence, a neutral-face baseline and a gentle help note on a lasting strong signal; plus the IPIP-50 self-check. Everything runs in the browser; nothing is uploaded or stored.
- `BlendshapeCueEstimator` in `core.py` and its JavaScript port `web/cues.js`, tested against Python fixtures (`scripts/make_fixtures.py`, `tests/web_engine.test.mjs`, `tests/test_cue_estimator.py`).
- `web/data.js` generated from `core.py` by `scripts/export_web_data.py`; `tests/test_web_data.py` fails when it or the fixtures are stale.
- Vendored Google MediaPipe Tasks Vision 1.4.0 runtime and the Face Landmarker model (Apache 2.0) so the page makes no third-party requests.
- CI job that runs the Node tests; flake8 now also checks `scripts/`.

### Fixed
- `IPIPBigFiveQuestionnaire` now uses Goldberg's real 50 IPIP items and official keys. The previous bank repeated 10 invented statements 5 times while calling itself validated. Factor codes are now E, A, C, S (Emotional Stability) and I (Intellect / Imagination).

## [0.1.0] - 2026-10-18
### Added
- Initial repository scaffold: README (with architecture, roadmap and an LLM-handoff section), LICENSE, .gitignore, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, issue/PR templates, and wiki pages.
