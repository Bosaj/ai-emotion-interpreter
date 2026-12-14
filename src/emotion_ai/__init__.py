"""
ai-emotion-interpreter: Consent-gated, EU AI Act compliant multimodal cue
analyzer presenting observable facial/gaze/voice signals with calibrated confidence
and alternative explanations (never definitive emotion verdicts) plus Goldberg's
public-domain 50-item IPIP Big-Five Factor Markers.
"""

from .core import (
    PROHIBITED_USE_CASES,
    AudioSpectralAnalyzer,
    BlendshapeCueEstimator,
    ConsentGuardError,
    CueHypothesisEngine,
    FacialMeshTracker,
    IPIPBigFiveQuestionnaire,
    MultimodalTimeline,
    ObservableCueFrame,
    PolicyViolationError,
)

__all__ = [
    "PROHIBITED_USE_CASES",
    "ConsentGuardError",
    "PolicyViolationError",
    "ObservableCueFrame",
    "FacialMeshTracker",
    "AudioSpectralAnalyzer",
    "MultimodalTimeline",
    "CueHypothesisEngine",
    "IPIPBigFiveQuestionnaire",
    "BlendshapeCueEstimator",
]

__version__ = "0.5.0"
