"""Named entity extraction tests."""

from app.ai.ner import get_entity_extractor


def entity_values_by_type(text: str) -> dict[str, set[str]]:
    values: dict[str, set[str]] = {}
    for entity in get_entity_extractor().extract(text):
        values.setdefault(entity.type, set()).add(entity.value)
    return values


def test_rule_based_ner_extracts_required_cyber_entities() -> None:
    text = (
        "I received a message from fakebank@example.com and transferred ₹25,000 to 9876543210. "
        "UPI ID demo@upi was used. Transaction ID TXN123456789 happened on 22 August 2026. "
        "The handle @fake_support claimed to be from Acme Bank. Called John Doe."
    )

    values = entity_values_by_type(text)

    assert "fakebank@example.com" in values["EMAIL"]
    assert "₹25,000" in values["MONEY_AMOUNT"]
    assert "9876543210" in values["PHONE_NUMBER"]
    assert "demo@upi" in values["UPI_ID"]
    assert "TXN123456789" in values["TRANSACTION_ID"]
    assert "22 August 2026" in values["DATE"]
    assert "@fake_support" in values["USERNAME"]
    assert "Acme Bank" in values["ORGANIZATION"]
    assert "John Doe" in values["PERSON"]


def test_ner_does_not_confuse_email_as_upi() -> None:
    text = "Contact came from fakebank@example.com and asked to pay demo@upi."
    entities = get_entity_extractor().extract(text)

    emails = {entity.value for entity in entities if entity.type == "EMAIL"}
    upi_ids = {entity.value for entity in entities if entity.type == "UPI_ID"}

    assert "fakebank@example.com" in emails
    assert "fakebank@example.com" not in upi_ids
    assert "demo@upi" in upi_ids
