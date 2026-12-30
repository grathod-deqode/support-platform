from core.privacy import mask_personal_data


def test_mask_email():
    text = "Contact me at rahul@example.com"
    result = mask_personal_data(text)

    assert "rahul@example.com" not in result
    assert "[EMAIL]" in result


def test_mask_phone():
    text = "My phone number is +91 9876543210"
    result = mask_personal_data(text)

    assert "9876543210" not in result
    assert "[PHONE]" in result


def test_mask_card_number():
    text = "My card number is 4111111111111111"
    result = mask_personal_data(text)

    assert "4111111111111111" not in result
    assert "[CARD]" in result


def test_mask_address():
    text = "My address is 12 MG Road, Indore"
    result = mask_personal_data(text)

    assert "12 MG Road, Indore" not in result
    assert "[ADDRESS]" in result


def test_order_number_should_not_be_masked():
    text = "My order number is 4512"
    result = mask_personal_data(text)

    assert "4512" in result
