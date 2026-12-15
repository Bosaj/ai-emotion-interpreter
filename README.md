# AI Human Behavior & Emotion Interpreter

> A research-oriented tool that reads facial movements, gaze, posture and voice, and explains possible emotional cues with confidence levels — never verdicts.

**Status:** active implementation (`v0.1`–`v0.4` core engine in `src/emotion_ai` & `web/index.html`). **Feasibility rating:** 8/10 (owner's rating) — strong interest; scientific and legal limits must shape the design.
**Idea:** #19 in the owner's ideas backlog. **Author:** Oussama Elhadji (`@Bosaj`) <oussousselhadji@gmail.com>.

---

## Problem

Body language and facial expressions carry emotional cues. A tool that makes those cues visible could support self-reflection, communication training and psychology research.

## Why build it (gap analysis)

Research (Barrett et al., 2019, "Emotional Expressions Reconsidered") shows that facial movements do not map reliably to inner emotions across people and cultures, and personality cannot be read from a face. The EU AI Act (Article 5(1)(f)) bans emotion recognition in workplaces and schools. So the honest design reports observable cues (action units, gaze, voice pitch), gives confidence and alternative explanations, uses validated questionnaires for personality, and runs only with the person's consent.

## Prior art & open bases to fork

- [google-ai-edge/mediapipe](https://github.com/google-ai-edge/mediapipe) — Face and pose landmarks in real time.
- [cosanlab/py-feat](https://github.com/cosanlab/py-feat) — Facial expression and action-unit analysis toolkit.
- [TadasBaltrusaitis/OpenFace](https://github.com/TadasBaltrusaitis/OpenFace) — Action units, gaze and head pose.
- [serengil/deepface](https://github.com/serengil/deepface) — Face analysis framework.

## Proposed architecture

1. Capture: webcam + microphone in the browser, processed locally; nothing is uploaded by default.
2. Signals: facial action units, gaze, blink rate, head pose, posture, voice pitch and energy.
3. Interpretation: cue to possible-emotion mapping with confidence and at least two alternative explanations.
4. Reflection: guided conversation and optional questionnaires (e.g. the public-domain IPIP Big Five markers) for personality.

## Tech stack (proposed)

- Browser app (MediaPipe Tasks JS)
- Python research notebook (py-feat, OpenFace)
- LLM for the reflective conversation

## Roadmap

- v0.1 — Local face/gaze signal dashboard with consent screen.
- v0.2 — Voice features + multimodal timeline.
- v0.3 — Cue interpretation with confidence and alternatives.
- v0.4 — Reflection chat + validated personality questionnaire.

---

## For LLM agents & contributors continuing this project

This repo is a **scaffold**: README + standard files, no implementation yet. If you are an AI agent asked to "continue developing", read this section first.

- Never output a definitive emotion, personality or "life experience" judgment from appearance alone.
- Consent screen first; no use for hiring, school or surveillance (EU AI Act Art. 5).

**Ground rules:** keep this README in sync with reality as you build; prefer forking/reusing the bases above over greenfield code; write tests for anything correctness-critical; never commit secrets (see `.gitignore`); follow Conventional Commits (see `CONTRIBUTING.md`).

## Live page

**https://ai-emotion-interpreter.vercel.app** — runs entirely in the browser, in Arabic (right to left), French and English; the choice is remembered in the browser. Camera frames are analysed in the tab and dropped; nothing is recorded, stored or uploaded, and the page's Content-Security-Policy only allows requests to its own site.

- **Camera cues:** after an explicit opt-in, Google's open MediaPipe Face Landmarker (Apache 2.0, served from this site) reads face movements, and `web/cues.js` turns the last 3 seconds into rough estimates of whether the face looks in pain, sad or tense, each with a level and a capped confidence. "Set my neutral face" subtracts your resting face. If a clear signal lasts, the page shows a gentle note pointing to someone you trust, your local emergency number and [findahelpline.com](https://findahelpline.com/countries/ma).
- **IPIP-50 self-check:** the 50 public-domain statements with raw averages per factor. English uses Goldberg's items. Arabic uses the published version from Zeinoun, Daouk-Öyry, Choueiri & van de Vijver (2017, *Journal of Personality and Social Psychology* 113(3), 453–465), as posted on [ipip.ori.org](https://ipip.ori.org/ArabicBigFiveFactorMarkers2.htm); its items 3, 26 and 45 are substitutes, and items 3 and 45 are reverse-keyed. No French version of these 50 items is published, so French uses the project's own unofficial, unvalidated translation, and the page says so.
- **Not included:** voice and body posture. This is not a diagnosis or a medical tool, facial expression is an unreliable signal of feelings, and it must not be used on people at work, at school or for surveillance.

`web/cues.js` and `web/ipip.js` port the Python engine and are tested against it:

```bash
PYTHONPATH=src python scripts/export_web_data.py   # regenerate web/data.js after editing core.py
PYTHONPATH=src python scripts/make_fixtures.py     # regenerate tests/fixtures/web_cases.json
npm test                                           # JS must match the Python fixtures
```

## Getting started

```bash
PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v
```

### Implemented Modules (`src/emotion_ai/core.py` & `web/index.html`)
- `ConsentContext` & `MultimodalTimeline` — Explicit informed consent gate and EU AI Act Art. 5(1)(f) guardrail blocking hiring/workplace/school/surveillance uses.
- `FacialMeshTracker` & `AudioSpectralAnalyzer` — Blink frequency / micro-motion detector + DFT spectral pitch variance and RMS vocal energy analyzer.
- `CueHypothesisEngine` — Observable cue hypothesis generator returning calibrated confidence and >= 2 non-emotional alternative explanations (`Barrett et al., 2019`).
- `IPIPBigFiveQuestionnaire` — Goldberg's public-domain 50-item IPIP Big-Five Factor Markers, verbatim from [ipip.ori.org](https://ipip.ori.org/New_IPIP-50-item-scale.htm), with the official reverse keys and a reflective prompt. Scores are raw 1–5 averages with no norms.
- `BlendshapeCueEstimator` — Rough, uncalibrated estimates of whether a face *looks* pained (Prkachin–Solomon action units), sad (EMFACS 1+4+15) or tense (4+7+24) from MediaPipe blendshapes, damped by smiling, with confidence capped at 0.78 and an optional neutral-face baseline.

## 📄 License
**Proprietary & Commercial Software License** — All Rights Reserved © 2026 Oussama Elhadji (`@Bosaj`) <[oussousselhadji@gmail.com](mailto:oussousselhadji@gmail.com)>.

Unauthorized copying, distribution, resale, or reverse engineering is strictly prohibited. See [LICENSE](LICENSE) for full legal terms.
