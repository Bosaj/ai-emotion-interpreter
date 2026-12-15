"""
ai-emotion-interpreter: Consent-gated, EU AI Act compliant multimodal cue
analyzer presenting observable facial/gaze/voice signals with calibrated confidence
and alternative explanations (never definitive emotion verdicts).
"""

from .core import (
    PROHIBITED_USE_CASES,
    AudioSpectralAnalyzer,
    BlendshapeCueEstimator,
    ConsentGuardError,
    CueHypothesisEngine,
    FacialMeshTracker,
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
    "BlendshapeCueEstimator",
]

__version__ = "0.7.0"
