"""
Core ethical multimodal interpretation engine for ai-emotion-interpreter:
- Strict EU AI Act Article 5(1)(f) compliance: explicitly blocks hiring, workplace
  monitoring, school grading, and law-enforcement surveillance.
- Consent-first gate (`ConsentGuardError`) requiring affirmative opt-in before capture.
- #1 / #8 (v0.1 vision): Facial action units, gaze dispersion & blink-rate computation
  for client-side 468-point MediaPipe Face Mesh streams.
- #2 / #9 (v0.2 audio): Real-time spectral FFT pitch variance & vocal energy distribution
  + multimodal timeline aggregation.
- #3 / #10 (v0.3 interpret): Probabilistic cue-to-hypothesis engine with calibrated confidence
  and AT LEAST TWO alternative non-emotional / situational explanations.
- #4 / #11 (v0.4 UI): Reflective prompt generator + validated 50-item IPIP Big Five inventory.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


# EU AI Act Article 5(1)(f) prohibited domains & non-consensual usage checks
PROHIBITED_USE_CASES = frozenset(
    {"hiring", "recruitment", "workplace_monitoring", "school_grading", "surveillance", "law_enforcement"}
)


class ConsentGuardError(PermissionError):
    """Raised whenever biometric/behavioral signals are processed without explicit consent."""


class PolicyViolationError(PermissionError):
    """Raised when attempting to run inside prohibited EU AI Act Art. 5 domains."""


@dataclass(frozen=True)
class ConsentContext:
    user_id: str
    consent_granted: bool
    purpose: str = "self_reflection"  # "self_reflection" | "communication_training" | "research"

    def assert_valid(self) -> None:
        if self.purpose.lower().strip() in PROHIBITED_USE_CASES:
            raise PolicyViolationError(
                f"Usage purpose '{self.purpose}' is prohibited under EU AI Act Art. 5(1)(f) & project ethics."
            )
        if not self.consent_granted:
            raise ConsentGuardError(
                "Explicit informed user consent is mandatory before reading facial or vocal cues."
            )


@dataclass(frozen=True)
class ObservableCueFrame:
    """Observable biometric cues paired with timestamp (no affective verdict stored)."""

    timestamp_sec: float
    blink_rate_bpm: float
    au12_smile_intensity: float  # 0.0 .. 1.0
    au4_brow_lower: float  # 0.0 .. 1.0
    gaze_aversion_ratio: float  # 0.0 .. 1.0
    head_pitch_deg: float
    pitch_hz: float
    pitch_variance_hz: float
    vocal_energy_db: float


class FacialMeshTracker:
    """
    #1 & #8: Evaluates blink frequency, vertical eye aperture, and head micro-motion
    from MediaPipe Face Mesh landmark coordinates on normalized canvas space.
    """

    @staticmethod
    def _dist(a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    @classmethod
    def compute_blink_metrics(
        cls,
        upper_lower_pairs_per_frame: Sequence[Tuple[float, float]],
        duration_sec: float,
        blink_threshold: float = 0.018,
    ) -> Dict[str, object]:
        if duration_sec <= 0:
            raise ValueError("duration_sec must be positive.")
        if not upper_lower_pairs_per_frame:
            return {"blinks_detected": 0, "blink_rate_bpm": 0.0, "micro_motion_jitter": 0.0}

        blinks = 0
        was_closed = False
        deltas: List[float] = []
        apertures = [abs(u - l) for u, l in upper_lower_pairs_per_frame]
        for idx, ap in enumerate(apertures):
            closed = ap < blink_threshold
            if closed and not was_closed:
                blinks += 1
            was_closed = closed
            if idx > 0:
                deltas.append(abs(ap - apertures[idx - 1]))

        bpm = round((blinks / duration_sec) * 60.0, 2)
        jitter = round(sum(deltas) / max(1, len(deltas)), 5)
        return {
            "blinks_detected": blinks,
            "blink_rate_bpm": bpm,
            "micro_motion_jitter": jitter,
        }


class AudioSpectralAnalyzer:
    """
    #9 (v0.2 audio): Computes DFT/FFT spectral energy distribution, fundamental
    pitch stability/variance, and RMS vocal energy in dBFS.
    """

    @staticmethod
    def _dft_magnitudes(samples: Sequence[float]) -> List[float]:
        n = len(samples)
        mags: List[float] = []
        for k in range(n // 2):
            acc = 0j
            for t, x in enumerate(samples):
                angle = -2.0 * math.pi * k * t / n
                acc += x * cmath.exp(1j * angle)
            mags.append(abs(acc) / max(1, n))
        return mags

    @classmethod
    def analyze_window(
        cls, samples: Sequence[float], sample_rate_hz: int = 8000
    ) -> Dict[str, float]:
        if sample_rate_hz <= 0 or len(samples) < 8:
            raise ValueError("Audio window requires >= 8 samples and positive sample_rate_hz.")
        rms = math.sqrt(sum(x * x for x in samples) / len(samples))
        energy_db = round(20.0 * math.log10(max(1e-6, rms)), 2)

        mags = cls._dft_magnitudes(samples)
        # Focus on human vocal fundamental range (75 Hz .. 400 Hz)
        bin_hz = sample_rate_hz / float(len(samples))
        vocal_bins = [
            (idx * bin_hz, mag)
            for idx, mag in enumerate(mags)
            if 75.0 <= idx * bin_hz <= 450.0
        ]
        if vocal_bins:
            peak_freq = max(vocal_bins, key=lambda item: item[1])[0]
            weighted_mean = sum(f * m for f, m in vocal_bins) / max(1e-9, sum(m for _, m in vocal_bins))
            variance = sum(m * ((f - weighted_mean) ** 2) for f, m in vocal_bins) / max(
                1e-9, sum(m for _, m in vocal_bins)
            )
            pitch_std = math.sqrt(max(0.0, variance))
        else:
            peak_freq, pitch_std = 0.0, 0.0

        return {
            "dominant_pitch_hz": round(peak_freq, 2),
            "pitch_std_hz": round(pitch_std, 2),
            "vocal_energy_db": energy_db,
        }


class MultimodalTimeline:
    """#2 (v0.2): Synchronized consent-gated stream of observable audio/visual frames."""

    def __init__(self, consent: ConsentContext) -> None:
        consent.assert_valid()
        self.consent = consent
        self.frames: List[ObservableCueFrame] = []

    def add_frame(self, frame: ObservableCueFrame) -> None:
        self.consent.assert_valid()
        self.frames.append(frame)

    def summarize_window(self) -> Dict[str, float]:
        if not self.frames:
            raise ValueError("Timeline has no captured frames.")
        n = len(self.frames)
        return {
            "mean_blink_rate_bpm": round(sum(f.blink_rate_bpm for f in self.frames) / n, 2),
            "mean_au12_smile": round(sum(f.au12_smile_intensity for f in self.frames) / n, 3),
            "mean_au4_brow": round(sum(f.au4_brow_lower for f in self.frames) / n, 3),
            "mean_gaze_aversion": round(sum(f.gaze_aversion_ratio for f in self.frames) / n, 3),
            "mean_pitch_variance_hz": round(sum(f.pitch_variance_hz for f in self.frames) / n, 2),
        }


@dataclass(frozen=True)
class CueHypothesisReport:
    """Calibrated, non-deterministic cue interpretation honoring Barrett et al. (2019)."""

    observable_signals: Tuple[str, ...]
    primary_hypothesis: str
    calibrated_confidence: float  # Strictly capped <= 0.78 (no deterministic claims)
    alternative_explanations: Tuple[str, ...]
    disclaimer: str


class CueHypothesisEngine:
    """
    #3 & #10 (v0.3 interpret): Maps observable behavioral cues to tentative hypotheses
    with calibrated uncertainty AND >= 2 non-affective / contextual alternative explanations.
    """

    DISCLAIMER = (
        "Observable cues reflect facial/vocal movement only, not definitive inner emotions "
        "or personality (Barrett et al., 2019). Use strictly for self-reflection."
    )

    @classmethod
    def interpret(
        cls, frame: ObservableCueFrame, consent: ConsentContext
    ) -> CueHypothesisReport:
        consent.assert_valid()
        signals: List[str] = []

        if frame.au4_brow_lower >= 0.55 and frame.blink_rate_bpm >= 22.0:
            signals.append(f"AU4 brow lowering ({frame.au4_brow_lower:.2f})")
            signals.append(f"Elevated blink rate ({frame.blink_rate_bpm:.1f} bpm)")
            return CueHypothesisReport(
                observable_signals=tuple(signals),
                primary_hypothesis="Possible cognitive load, frustration, or sustained concentration.",
                calibrated_confidence=0.58,
                alternative_explanations=(
                    "Bright ambient screen glare or dry eyes prompting frequent squinting/blinking.",
                    "Deep analytical focus while reading complex text rather than negative affect.",
                    "Cultural or personal conversational emphasis style.",
                ),
                disclaimer=cls.DISCLAIMER,
            )

        if frame.au12_smile_intensity >= 0.60 and frame.pitch_variance_hz >= 18.0:
            signals.append(f"AU12 lip corner pull ({frame.au12_smile_intensity:.2f})")
            signals.append(f"Dynamic vocal pitch variance ({frame.pitch_variance_hz:.1f} Hz)")
            return CueHypothesisReport(
                observable_signals=tuple(signals),
                primary_hypothesis="Possible engagement, warmth, or positive conversational rapport.",
                calibrated_confidence=0.64,
                alternative_explanations=(
                    "Polite social masking or nervousness during unfamiliar conversation.",
                    "Natural vocal prosody while recounting an anecdote without excitement.",
                ),
                disclaimer=cls.DISCLAIMER,
            )

        if frame.gaze_aversion_ratio >= 0.55:
            signals.append(f"Higher off-camera gaze ratio ({frame.gaze_aversion_ratio:.2f})")
            return CueHypothesisReport(
                observable_signals=tuple(signals),
                primary_hypothesis="Possible memory retrieval pause or reflective thinking.",
                calibrated_confidence=0.52,
                alternative_explanations=(
                    "Dual-monitor note reading or visual fatigue from camera fixation.",
                    "Cultural norm favoring respectful indirect eye contact.",
                ),
                disclaimer=cls.DISCLAIMER,
            )

        signals.append("Baseline neutral facial muscle & vocal cadence")
        return CueHypothesisReport(
            observable_signals=tuple(signals),
            primary_hypothesis="Calm attentional baseline or relaxed resting posture.",
            calibrated_confidence=0.55,
            alternative_explanations=(
                "Quietly listening without externalizing facial cues.",
                "Intentional composure or low vocal activation.",
            ),
            disclaimer=cls.DISCLAIMER,
        )


@dataclass(frozen=True)
class IPIPItem:
    item_id: int
    factor: str  # "E" | "A" | "C" | "S" | "I"
    reverse_scored: bool
    prompt: str


# Goldberg's 50-item IPIP Big-Five Factor Markers, verbatim, with the official
# scoring key (https://ipip.ori.org/New_IPIP-50-item-scale.htm). The IPIP is in
# the public domain. Factor 4 is keyed as Emotional Stability (high = calmer).
IPIP_50_ITEMS: Tuple[Tuple[str, str, bool], ...] = (
    ("Am the life of the party.", "E", False),
    ("Feel little concern for others.", "A", True),
    ("Am always prepared.", "C", False),
    ("Get stressed out easily.", "S", True),
    ("Have a rich vocabulary.", "I", False),
    ("Don't talk a lot.", "E", True),
    ("Am interested in people.", "A", False),
    ("Leave my belongings around.", "C", True),
    ("Am relaxed most of the time.", "S", False),
    ("Have difficulty understanding abstract ideas.", "I", True),
    ("Feel comfortable around people.", "E", False),
    ("Insult people.", "A", True),
    ("Pay attention to details.", "C", False),
    ("Worry about things.", "S", True),
    ("Have a vivid imagination.", "I", False),
    ("Keep in the background.", "E", True),
    ("Sympathize with others' feelings.", "A", False),
    ("Make a mess of things.", "C", True),
    ("Seldom feel blue.", "S", False),
    ("Am not interested in abstract ideas.", "I", True),
    ("Start conversations.", "E", False),
    ("Am not interested in other people's problems.", "A", True),
    ("Get chores done right away.", "C", False),
    ("Am easily disturbed.", "S", True),
    ("Have excellent ideas.", "I", False),
    ("Have little to say.", "E", True),
    ("Have a soft heart.", "A", False),
    ("Often forget to put things back in their proper place.", "C", True),
    ("Get upset easily.", "S", True),
    ("Do not have a good imagination.", "I", True),
    ("Talk to a lot of different people at parties.", "E", False),
    ("Am not really interested in others.", "A", True),
    ("Like order.", "C", False),
    ("Change my mood a lot.", "S", True),
    ("Am quick to understand things.", "I", False),
    ("Don't like to draw attention to myself.", "E", True),
    ("Take time out for others.", "A", False),
    ("Shirk my duties.", "C", True),
    ("Have frequent mood swings.", "S", True),
    ("Use difficult words.", "I", False),
    ("Don't mind being the center of attention.", "E", False),
    ("Feel others' emotions.", "A", False),
    ("Follow a schedule.", "C", False),
    ("Get irritated easily.", "S", True),
    ("Spend time reflecting on things.", "I", False),
    ("Am quiet around strangers.", "E", True),
    ("Make people feel at ease.", "A", False),
    ("Am exacting in my work.", "C", False),
    ("Often feel blue.", "S", True),
    ("Am full of ideas.", "I", False),
)


# Arabic IPIP-50 used by Zeinoun, Daouk-Öyry, Choueiri & van de Vijver (2017),
# Journal of Personality and Social Psychology 113(3), 453-465, as published at
# https://ipip.ori.org/ArabicBigFiveFactorMarkers2.htm. Items 3, 26 and 45 replace
# Goldberg's originals with other IPIP items, so their keys differ from English.
IPIP_50_ARABIC: Tuple[Tuple[str, str, bool], ...] = (
    ('أنا ممتع في الحفلات و المناسبات', "E", False),
    ('أشعر بالقليل من الإهتمام تجاه الآخرين', "A", True),
    ('أؤجل القرارات', "C", True),
    ('أشعر بالضغط النفسي بسهولة', "S", True),
    ('لدي الكثير من الكلمات و المفردات', "I", False),
    ('لا أتكلم كثيرا', "E", True),
    ('أنا مهتم بالناس', "A", False),
    ('أضع ممتلكاتي/ أشيائي بدون نظام', "C", True),
    ('أشعر بالراحة النفسية معظم الوقت', "S", False),
    ('أجد صعوبة في فهم الأفكار العميقة/المجردة', "I", True),
    ('أشعر بالارتياح مع الآخرين', "E", False),
    ('أنا أهين الآخرين', "A", True),
    ('أهتم بالتفاصيل', "C", False),
    ('أقلق تجاه بعض الأمور', "S", True),
    ('عندي خيال واسع', "I", False),
    ('لا أحب أن أكون موضع الإنتباه', "E", True),
    ('أتعاطف مع مشاعر الآخرين', "A", False),
    ('أسبب الفوضى من حولي', "C", True),
    ('نادرا ما أشعر بالحزن', "S", False),
    ('ليس لدي اهتمام بالأفكار العميقة/ المجردة', "I", True),
    ('أبادر/أبدأ الحديث مع الآخرين', "E", False),
    ('ليس لدي اهتمام بمشاكل الآخرين', "A", True),
    ('أنجز الأشغال فورا', "C", False),
    ('أنزعج بسهولة', "S", True),
    ('عندي أفكار ممتازة', "I", False),
    ('أكبت مشاعري', "E", True),
    ('أنا طيب القلب', "A", False),
    ('غالبا ما أنسى أن أرجع الأشياء إلى مكانها الصحيح', "C", True),
    ('أشعر بالانزعاج بسرعة', "S", True),
    ('ليس لدي خيال واسع', "I", True),
    ('أتحدث مع الكثير من الناس في الحفلات و المناسبات', "E", False),
    ('ليس لدي اهتمام حقيقي بالآخرين', "A", True),
    ('أحب النظام', "C", False),
    ('كثيرا ما أغير مزاجي', "S", True),
    ('أفهم الأشياء بسرعة', "I", False),
    ('لا أحب لفت الأنظار إلى نفسي', "E", True),
    ('أخصص/ أفرّغ بعضا من وقتي لأكون مع الآخرين', "A", False),
    ('أتفادى واجباتي', "C", True),
    ('كثيرا ما يتغير مزاجي بسرعة', "S", True),
    ('أستخدم كلمات (مفردات) صعبة', "I", False),
    ('لا أمانع أن أكون مركز الاهتمام', "E", False),
    ('أشعر بأحاسيس الآخرين', "A", False),
    ('ألتزم بجدول أعمال', "C", False),
    ('أشعر بالغضب بسهولة', "S", True),
    ('أتجنب المناقشات الفلسفية', "I", True),
    ('أكون صامتا حول الغرباء', "E", True),
    ('أُشعر الآخرين من حولي بالراحة', "A", False),
    ('أنا دقيق و صارم في عملي', "C", False),
    ('كثيرا ما أشعر بالحزن', "S", True),
    ('أنا مفعم بالأفكار', "I", False),
)

# French: no published French version of the 50 markers exists on the IPIP site,
# so this is the project's own unofficial translation of Goldberg's English items
# (same order and keys). It has not been validated.
IPIP_50_FRENCH: Tuple[Tuple[str, str, bool], ...] = tuple(
    (text, factor, rev) for text, (_, factor, rev) in zip((
        "Je suis l'âme de la fête.",
        'Je me soucie peu des autres.',
        'Je suis toujours prêt(e).',
        'Je suis facilement stressé(e).',
        "J'ai un vocabulaire riche.",
        'Je ne parle pas beaucoup.',
        "Je m'intéresse aux gens.",
        'Je laisse traîner mes affaires.',
        'Je suis détendu(e) la plupart du temps.',
        "J'ai du mal à comprendre les idées abstraites.",
        "Je me sens à l'aise avec les gens.",
        "J'insulte les gens.",
        'Je fais attention aux détails.',
        'Je me fais du souci.',
        "J'ai une imagination débordante.",
        'Je reste en retrait.',
        'Je compatis aux sentiments des autres.',
        'Je mets le désordre dans les choses.',
        "J'ai rarement le cafard.",
        "Les idées abstraites ne m'intéressent pas.",
        "J'engage la conversation.",
        "Les problèmes des autres ne m'intéressent pas.",
        'Je fais les corvées tout de suite.',
        'Je suis facilement perturbé(e).',
        "J'ai d'excellentes idées.",
        "J'ai peu de choses à dire.",
        "J'ai le cœur tendre.",
        "J'oublie souvent de remettre les choses à leur place.",
        'Je suis facilement contrarié(e).',
        "Je n'ai pas beaucoup d'imagination.",
        'Je parle à beaucoup de personnes différentes dans les soirées.',
        "Les autres ne m'intéressent pas vraiment.",
        "J'aime l'ordre.",
        "Je change souvent d'humeur.",
        'Je comprends vite.',
        "Je n'aime pas attirer l'attention sur moi.",
        'Je prends du temps pour les autres.',
        'Je me dérobe à mes obligations.',
        "J'ai de fréquentes sautes d'humeur.",
        "J'utilise des mots difficiles.",
        "Cela ne me dérange pas d'être le centre de l'attention.",
        'Je ressens les émotions des autres.',
        'Je suis un emploi du temps.',
        "Je m'irrite facilement.",
        'Je passe du temps à réfléchir sur les choses.',
        'Je suis silencieux(se) avec les inconnus.',
        "Je mets les gens à l'aise.",
        'Je suis exigeant(e) dans mon travail.',
        "J'ai souvent le cafard.",
        "Je déborde d'idées.",
    ), IPIP_50_ITEMS)
)

IPIP_50_BANKS: Dict[str, Tuple[Tuple[str, str, bool], ...]] = {
    "en": IPIP_50_ITEMS,
    "ar": IPIP_50_ARABIC,
    "fr": IPIP_50_FRENCH,
}


class IPIPBigFiveQuestionnaire:
    """
    #4 & #11 (v0.4 UI): Goldberg's public-domain 50-item IPIP Big-Five Factor Markers
    (10 items per factor) with the official keying, paired with a reflective prompt.
    Averages are raw 1..5 scores; no population norms are applied.
    """

    FACTORS = ("E", "A", "C", "S", "I")
    FACTOR_NAMES = {
        "E": "Extraversion",
        "A": "Agreeableness",
        "C": "Conscientiousness",
        "S": "Emotional Stability",
        "I": "Intellect / Imagination",
    }
    SOURCE_URL = "https://ipip.ori.org/New_IPIP-50-item-scale.htm"

    @classmethod
    def build_50_item_bank(cls, language: str = "en") -> List[IPIPItem]:
        """Returns the 50 items for "en", "ar" or "fr" in order with factor and reverse key."""
        if language not in IPIP_50_BANKS:
            raise ValueError(f"language must be one of {tuple(IPIP_50_BANKS)}.")
        return [
            IPIPItem(item_id=idx, factor=factor, reverse_scored=rev, prompt=text)
            for idx, (text, factor, rev) in enumerate(IPIP_50_BANKS[language], start=1)
        ]

    @classmethod
    def score_responses(cls, responses: Dict[int, int], language: str = "en") -> Dict[str, object]:
        """Scores 1..5 Likert answers across all 50 IPIP items with reverse-key inversion.
        The Arabic bank keys items 3 and 45 differently, so pass the language answered in."""
        bank = cls.build_50_item_bank(language)
        if len(responses) != 50:
            raise ValueError(f"Expected 50 Likert responses (1..5), received {len(responses)}.")

        totals: Dict[str, List[int]] = {f: [] for f in cls.FACTORS}
        for item in bank:
            val = responses.get(item.item_id)
            if val not in (1, 2, 3, 4, 5):
                raise ValueError(f"Item {item.item_id} score must be 1..5, got {val}.")
            scored = (6 - val) if item.reverse_scored else val
            totals[item.factor].append(scored)

        averages = {f: round(sum(scores) / len(scores), 2) for f, scores in totals.items()}
        top_factor = max(averages.items(), key=lambda kv: kv[1])[0]
        return {
            "factor_averages_1_to_5": averages,
            "reflection_prompt": (
                f"Your self-reported {cls.FACTOR_NAMES[top_factor]} averaged {averages[top_factor]}/5.0. "
                "How did that trait shape how you experienced today's communication moments?"
            ),
        }


# Facial cue estimator for the camera page (web/cues.js is a line-by-line port).
# Inputs are MediaPipe Face Landmarker blendshape scores (0..1). Each cue mirrors a
# FACS action unit; the estimates are rough heuristics, not validated detectors.
CUE_SOURCES: Dict[str, Tuple[str, ...]] = {
    "au1_inner_brow_raise": ("browInnerUp",),
    "au4_brow_lower": ("browDownLeft", "browDownRight"),
    "au6_cheek_raise": ("cheekSquintLeft", "cheekSquintRight"),
    "au7_lid_tighten": ("eyeSquintLeft", "eyeSquintRight"),
    "au9_nose_wrinkle": ("noseSneerLeft", "noseSneerRight"),
    "au10_upper_lip_raise": ("mouthUpperUpLeft", "mouthUpperUpRight"),
    "au12_smile": ("mouthSmileLeft", "mouthSmileRight"),
    "au15_lip_corner_down": ("mouthFrownLeft", "mouthFrownRight"),
    "au24_lip_press": ("mouthPressLeft", "mouthPressRight"),
    "au43_eyes_closed": ("eyeBlinkLeft", "eyeBlinkRight"),
    "gaze_down": ("eyeLookDownLeft", "eyeLookDownRight"),
    "eyes_wide": ("eyeWideLeft", "eyeWideRight"),
}
CUE_LEVELS = (("not seen", 0.0), ("slight", 0.15), ("clear", 0.35))
CUE_CONFIDENCE_CAP = 0.78
BLINK_CLOSED = 0.5


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


class BlendshapeCueEstimator:
    """
    Turns per-frame face blendshapes into rough, uncalibrated estimates of how much a
    face *looks* pained, sad or tense. Pain follows the Prkachin-Solomon PSPI action
    units (4, 6/7, 9/10, 43); sadness follows the EMFACS 1+4+15 pattern; tension uses
    4+7+24. A smile (AU12) damps all three, because a smile also raises AU6/AU7.
    Facial movement is not a reliable signal of inner feeling (Barrett et al., 2019).
    """

    @staticmethod
    def cue_frame(blendshapes: Dict[str, float], baseline: Optional[Dict[str, float]] = None) -> Dict[str, float]:
        frame: Dict[str, float] = {}
        for cue, names in CUE_SOURCES.items():
            val = sum(float(blendshapes.get(n, 0.0)) for n in names) / len(names)
            if baseline is not None:
                val = max(0.0, val - baseline.get(cue, 0.0))
            frame[cue] = round(val, 4)
        return frame

    @staticmethod
    def summarize(frames: Sequence[Optional[Dict[str, float]]], window_sec: float) -> Dict[str, float]:
        """frames: one entry per processed video frame, None when no face was found."""
        if window_sec <= 0:
            raise ValueError("window_sec must be positive.")
        seen = [f for f in frames if f is not None]
        summary: Dict[str, float] = {"frames": float(len(frames)), "coverage": 0.0, "blinks_per_min": 0.0}
        for cue in CUE_SOURCES:
            summary[cue] = 0.0
        if not seen:
            return summary
        summary["coverage"] = round(len(seen) / len(frames), 4)
        for cue in CUE_SOURCES:
            summary[cue] = round(sum(f[cue] for f in seen) / len(seen), 4)
        blinks, closed = 0, False
        for f in seen:
            now_closed = f["au43_eyes_closed"] >= BLINK_CLOSED
            if now_closed and not closed:
                blinks += 1
            closed = now_closed
        summary["blinks_per_min"] = round(blinks * 60.0 / window_sec, 2)
        return summary

    @staticmethod
    def _level(score: float) -> str:
        label = CUE_LEVELS[0][0]
        for name, floor in CUE_LEVELS:
            if score >= floor:
                label = name
        return label

    @classmethod
    def estimate(cls, summary: Dict[str, float]) -> Dict[str, object]:
        s = summary
        damp = 1.0 - 0.6 * _clamp01(s["au12_smile"])
        raw = {
            "pain": (s["au4_brow_lower"] + max(s["au6_cheek_raise"], s["au7_lid_tighten"])
                     + max(s["au9_nose_wrinkle"], s["au10_upper_lip_raise"]) + s["au43_eyes_closed"]) / 4.0,
            "sad": (s["au1_inner_brow_raise"] + s["au4_brow_lower"] + s["au15_lip_corner_down"]) / 3.0,
            "tense": (s["au4_brow_lower"] + s["au7_lid_tighten"] + s["au24_lip_press"]) / 3.0,
        }
        coverage = _clamp01(s["coverage"])
        estimates = []
        for key, val in raw.items():
            score = round(_clamp01(val * damp), 3)
            level = cls._level(score)
            strength = _clamp01((score - CUE_LEVELS[1][1]) / (CUE_LEVELS[2][1] - CUE_LEVELS[1][1]))
            confidence = 0.0 if level == "not seen" else round(
                min(CUE_CONFIDENCE_CAP, (0.3 + 0.5 * strength) * coverage), 2)
            estimates.append({"key": key, "score": score, "level": level, "confidence": confidence})
        smile = round(_clamp01(s["au12_smile"]), 3)
        strong = coverage >= 0.6 and any(e["level"] == "clear" for e in estimates)
        return {"estimates": estimates, "smile": smile, "coverage": round(coverage, 2), "strong_signal": strong}
