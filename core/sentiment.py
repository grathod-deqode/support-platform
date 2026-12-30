import re

POSITIVE_WORDS = {
    "happy",
    "good",
    "great",
    "excellent",
    "thanks",
    "thank",
    "satisfied",
    "awesome",
    "love",
    "appreciate",
}

NEGATIVE_WORDS = {
    "angry",
    "bad",
    "worst",
    "terrible",
    "frustrated",
    "frustrating",
    "disappointed",
    "upset",
    "annoyed",
    "hate",
    "poor",
}


def detect_sentiment(message: str) -> dict:
    words = set(re.findall(r"\b[a-z]+\b", message.lower()))

    positive_count = len(words & POSITIVE_WORDS)
    negative_count = len(words & NEGATIVE_WORDS)

    if positive_count > negative_count:
        mood = "positive"
        reason = "Positive words detected in customer message"

    elif negative_count > positive_count:
        mood = "negative"
        reason = "Negative words detected in customer message"

    else:
        mood = "neutral"
        reason = "No clear positive or negative mood detected"

    return {
        "mood": mood,
        "reason": reason,
    }
