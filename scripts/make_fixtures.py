"""Write tests/fixtures/web_cases.json from the Python engine.

web/cues.js and web/ipip.js are tested against it, so the page gives the same
estimates and scores as core.py. Run: PYTHONPATH=src python scripts/make_fixtures.py
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from emotion_ai import BlendshapeCueEstimator, IPIPBigFiveQuestionnaire  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "web_cases.json")

FACES = {
    "neutral": {},
    "pain": {"browDownLeft": 0.7, "browDownRight": 0.66, "eyeSquintLeft": 0.8, "eyeSquintRight": 0.74,
             "noseSneerLeft": 0.6, "noseSneerRight": 0.52, "eyeBlinkLeft": 0.3, "eyeBlinkRight": 0.28},
    "sad": {"browInnerUp": 0.8, "browDownLeft": 0.3, "browDownRight": 0.25, "mouthFrownLeft": 0.6,
            "mouthFrownRight": 0.55, "eyeLookDownLeft": 0.4, "eyeLookDownRight": 0.42},
    "tense": {"browDownLeft": 0.45, "browDownRight": 0.4, "eyeSquintLeft": 0.35, "eyeSquintRight": 0.3,
              "mouthPressLeft": 0.5, "mouthPressRight": 0.48},
    "smiling": {"mouthSmileLeft": 0.9, "mouthSmileRight": 0.85, "cheekSquintLeft": 0.6, "cheekSquintRight": 0.58,
                "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3},
    "slight": {"browDownLeft": 0.2, "browDownRight": 0.2, "eyeSquintLeft": 0.25, "eyeSquintRight": 0.2,
               "mouthPressLeft": 0.15, "mouthPressRight": 0.1},
}


def build() -> dict:
    E = BlendshapeCueEstimator
    baseline = E.cue_frame({"browDownLeft": 0.2, "browDownRight": 0.18, "mouthPressLeft": 0.1})
    cases = []
    for name, shapes in FACES.items():
        frame = E.cue_frame(shapes)
        framed = E.cue_frame(shapes, baseline)
        shut = E.cue_frame({**shapes, "eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9})
        sequence = [frame, frame, None, frame, shut, shut, frame, frame, frame, None, frame, shut]
        cases.append({
            "name": name,
            "blendshapes": shapes,
            "frame": frame,
            "frame_with_baseline": framed,
            "summary_full": E.summarize([frame] * 30, 3.0),
            "estimate_full": E.estimate(E.summarize([frame] * 30, 3.0)),
            "summary_mixed": E.summarize(sequence, 2.0),
            "estimate_mixed": E.estimate(E.summarize(sequence, 2.0)),
        })
    empty = E.summarize([None, None], 1.0)

    Q = IPIPBigFiveQuestionnaire
    answer_sets = {
        "all_fives": {i: 5 for i in range(1, 51)},
        "all_threes": {i: 3 for i in range(1, 51)},
        "pattern": {i: (i * 7) % 5 + 1 for i in range(1, 51)},
    }
    ipip = {f"{name}_{lang}": {"language": lang, "answers": {str(k): v for k, v in ans.items()},
                               "result": Q.score_responses(ans, lang)}
            for name, ans in answer_sets.items() for lang in ("en", "ar", "fr")}
    return {"baseline": baseline, "cues": cases, "empty": {"summary": empty, "estimate": E.estimate(empty)},
            "ipip": ipip}


def render() -> str:
    return json.dumps(build(), ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    with open(FIXTURE, "w", encoding="utf-8") as fh:
        fh.write(render())
    print(f"wrote {FIXTURE}")


if __name__ == "__main__":
    main()
