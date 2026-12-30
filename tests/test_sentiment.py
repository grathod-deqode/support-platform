from core.sentiment import detect_sentiment


def test_positive_sentiment():
    result = detect_sentiment("I am very happy with your service")

    assert result["mood"] == "positive"


def test_negative_sentiment():
    result = detect_sentiment("I am very angry and frustrated")

    assert result["mood"] == "negative"


def test_neutral_sentiment():
    result = detect_sentiment("My order number is 4512")

    assert result["mood"] == "neutral"


def test_case_insensitive_sentiment():
    result = detect_sentiment("This service is GREAT")

    assert result["mood"] == "positive"


def test_empty_message():
    result = detect_sentiment("")

    assert result["mood"] == "neutral"


def test_sentiment_reason_is_returned():
    result = detect_sentiment("I am disappointed")

    assert result["reason"] != ""


def test_mixed_sentiment():
    result = detect_sentiment("I am happy but disappointed")

    assert result["mood"] == "neutral"


def test_repeated_positive_word():
    result = detect_sentiment("good good good")

    assert result["mood"] == "positive"


def test_repeated_negative_word():
    result = detect_sentiment("bad bad bad")

    assert result["mood"] == "negative"


def test_punctuation_in_message():
    result = detect_sentiment("I am happy!!!")

    assert result["mood"] == "positive"
