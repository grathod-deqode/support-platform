import re


def mask_personal_data(text: str) -> str:
    # Mask email addresses
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL]",
        text,
    )

    # Mask card numbers (13 to 19 digits)
    text = re.sub(
        r"\b(?:\d[ -]?){13,19}\b",
        "[CARD]",
        text,
    )

    # Mask Indian phone numbers
    text = re.sub(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
        "[PHONE]",
        text,
    )

    # Mask simple Indian street addresses
    text = re.sub(
        r"\b\d{1,5}\s+[A-Za-z0-9\s]+(?:Road|Street|Nagar|Colony|Lane)\b(?:,\s*[A-Za-z\s]+)?",
        "[ADDRESS]",
        text,
        flags=re.IGNORECASE,
    )

    return text
