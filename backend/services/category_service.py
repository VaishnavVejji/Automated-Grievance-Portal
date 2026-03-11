from services.gemini_service import _keyword_fallback

def predict_category(text: str) -> str:
    """Keyword-based fallback — used when Gemini is unavailable."""
    return _keyword_fallback(text)