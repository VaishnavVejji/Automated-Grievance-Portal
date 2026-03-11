from services.gemini_service import _priority_for_category, _keyword_fallback

def predict_priority(text: str) -> str:
    """Rule-based priority fallback — used when Gemini is unavailable."""
    category = _keyword_fallback(text)
    return _priority_for_category(category)