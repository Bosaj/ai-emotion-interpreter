# The face and eye cue model

The camera page uses a small rule-based model. Its rules live in one file,
[`src/emotion_ai/cue_model.json`](../src/emotion_ai/cue_model.json), which the Python
engine (`BlendshapeCueEstimator`) and the page (`web/cues.js`, through the generated
`web/data.js`) both read. Change the rules there, then run
`PYTHONPATH=src python scripts/export_web_data.py` and `scripts/make_fixtures.py`.

## Inputs

Google MediaPipe Face Landmarker runs in the browser and gives 52 blendshape scores
(0 to 1) per video frame. The model averages the left and right scores into cues that
stand in for Facial Action Coding System (FACS) action units, for example
`browDownLeft/Right` → AU4 (brow lowerer) and `eyeBlinkLeft/Right` → AU43 (eyes closed).

## Estimates

Each estimate is the average of its terms; a term is the largest of the cues it lists.

| Estimate | Rule | Research |
| --- | --- | --- |
| Pain | AU4 + max(AU6, AU7) + max(AU9, AU10) + AU43, over 3 seconds | Prkachin & Solomon (2008): these four movements form one pain expression in patients with shoulder pain, and the index built from them tracked self-reported pain. |
| Sad | AU1 + AU4 + AU15, over 3 seconds | Ekman, Friesen & Hager (2002), EMFACS sadness prototype. |
| Tense | AU4 + AU7 + AU24, over 3 seconds | EMFACS anger prototype (AU4 + 5 + 7 + 23/24) without the upper-lid raise. |
| Tired | PERCLOS: share of frames with the eyes at least 80% closed, over the last minute | FHWA (1998): PERCLOS, the proportion of time the eyes are at least 80% closed, was a valid measure of lowered alertness. |

A smile (AU12) lowers pain, sadness and tension by up to 60%, because smiling also
raises the cheeks and narrows the eyes. Levels: "slight" from 0.15, "clear" from 0.35.
Confidence grows with the score and with how often a face is found, and is capped at
0.78. The thresholds are the project's own; they are not calibrated on any dataset.

The page also shows two eye patterns without scoring them: how often the eyes look down,
and the blink rate. Blink rate changes a lot between people and between resting, talking
and reading (Bentivoglio et al., 1997), so it is shown, not scored.

## What it is not

Facial movement is an unreliable sign of what someone feels (Barrett et al., 2019). The
estimates describe how a face looks, not what a person feels, and are not a diagnosis.
The EU AI Act bans emotion recognition at work and in schools; the page is for a person's
own reflection, with their consent.

## Why no trained model

The video datasets that would let us train or calibrate a pain or expression model, such
as the UNBC-McMaster Shoulder Pain Expression Archive, DISFA and CK+, are shared only to
researchers who sign a licence agreement, so none are used or stored here. A trained model
could be added later by someone who holds such an agreement; it would need its own
evaluation before replacing these rules.

## Sources

- Prkachin, K. M., & Solomon, P. E. (2008). The structure, reliability and validity of pain expression: Evidence from patients with shoulder pain. *Pain*, 139(2), 267–274.
- Ekman, P., Friesen, W. V., & Hager, J. C. (2002). *Facial Action Coding System: The Manual and Investigator's Guide*. Research Nexus.
- Federal Highway Administration (1998). *PERCLOS: A valid psychophysiological measure of alertness as assessed by psychomotor vigilance*. Tech Brief FHWA-MCRT-98-006.
- Bentivoglio, A. R., et al. (1997). Analysis of blink rate patterns in normal subjects. *Movement Disorders*, 12(6), 1028–1034.
- Barrett, L. F., Adolphs, R., Marsella, S., Martinez, A. M., & Pollak, S. D. (2019). Emotional expressions reconsidered. *Psychological Science in the Public Interest*, 20(1), 1–68.
- Google MediaPipe Face Landmarker (Apache 2.0).
