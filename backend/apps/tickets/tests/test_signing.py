import base64
import uuid

import pytest

from apps.tickets.signing import (
    InvalidTicketSignatureError,
    MalformedTicketPayloadError,
    build_qr_payload,
    decode_and_verify_qr_payload,
)


def test_build_and_verify_round_trip() -> None:
    ticket_id = uuid.uuid4()
    event_id = uuid.uuid4()

    payload = build_qr_payload(ticket_id=ticket_id, event_id=event_id, version=1)
    claims = decode_and_verify_qr_payload(payload)

    assert claims.ticket_id == ticket_id
    assert claims.event_id == event_id
    assert claims.version == 1


def test_tampered_payload_is_rejected() -> None:
    payload = build_qr_payload(ticket_id=uuid.uuid4(), event_id=uuid.uuid4(), version=1)
    padded = payload + "=" * (-len(payload) % 4)
    blob = bytearray(base64.urlsafe_b64decode(padded))
    blob[0] ^= 0xFF  # flip a bit in the ticket id, signature no longer matches
    tampered = base64.urlsafe_b64encode(bytes(blob)).decode().rstrip("=")

    with pytest.raises(InvalidTicketSignatureError):
        decode_and_verify_qr_payload(tampered)


def test_malformed_payload_is_rejected() -> None:
    with pytest.raises(MalformedTicketPayloadError):
        decode_and_verify_qr_payload("not-a-valid-payload")


def test_truncated_payload_is_rejected() -> None:
    payload = build_qr_payload(ticket_id=uuid.uuid4(), event_id=uuid.uuid4(), version=1)

    with pytest.raises(MalformedTicketPayloadError):
        decode_and_verify_qr_payload(payload[:-20])
