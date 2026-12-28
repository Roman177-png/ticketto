import base64
import struct
import uuid
from dataclasses import dataclass
from functools import lru_cache

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from django.conf import settings

from apps.common.exceptions import ValidationError

# ticket_id (16 bytes) + event_id (16 bytes) + version (4 bytes, big-endian) = 36 bytes,
# followed by a 64-byte Ed25519 signature over those 36 bytes. Fixed-width and
# binary-packed rather than JSON so the QR code stays small and scans reliably.
_MESSAGE_FORMAT = ">16s16sI"
_MESSAGE_SIZE = struct.calcsize(_MESSAGE_FORMAT)


class InvalidTicketSignatureError(ValidationError):
    title = "Invalid ticket signature"
    code = "invalid_ticket_signature"


class MalformedTicketPayloadError(ValidationError):
    title = "Malformed ticket payload"
    code = "malformed_ticket_payload"


@dataclass(frozen=True, slots=True)
class TicketClaims:
    ticket_id: uuid.UUID
    event_id: uuid.UUID
    version: int


@lru_cache(maxsize=1)
def _private_key() -> Ed25519PrivateKey:
    seed = base64.b64decode(settings.TICKET_SIGNING_PRIVATE_KEY)
    return Ed25519PrivateKey.from_private_bytes(seed)


@lru_cache(maxsize=1)
def _public_key() -> Ed25519PublicKey:
    return _private_key().public_key()


def _pack_message(*, ticket_id: uuid.UUID, event_id: uuid.UUID, version: int) -> bytes:
    return struct.pack(_MESSAGE_FORMAT, ticket_id.bytes, event_id.bytes, version)


def public_key_base64() -> str:
    """The raw 32-byte Ed25519 public key, base64-encoded, for offline verification
    (a scanner caches it alongside a ticket manifest and checks signatures itself)."""
    raw = _public_key().public_bytes(encoding=Encoding.Raw, format=PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def build_qr_payload(*, ticket_id: uuid.UUID, event_id: uuid.UUID, version: int) -> str:
    message = _pack_message(ticket_id=ticket_id, event_id=event_id, version=version)
    signature = _private_key().sign(message)
    return base64.urlsafe_b64encode(message + signature).decode().rstrip("=")


def decode_and_verify_qr_payload(payload: str) -> TicketClaims:
    """Checks only the cryptographic signature and shape — a ticket whose DB row no
    longer matches this `version` (reissued, transferred) is a separate, model-level
    check the caller makes after looking the ticket up."""
    padded = payload + "=" * (-len(payload) % 4)
    try:
        blob = base64.urlsafe_b64decode(padded)
    except (ValueError, UnicodeDecodeError) as exc:
        raise MalformedTicketPayloadError("Ticket payload is not valid base64url.") from exc

    if len(blob) != _MESSAGE_SIZE + 64:
        raise MalformedTicketPayloadError("Ticket payload has the wrong length.")

    message, signature = blob[:_MESSAGE_SIZE], blob[_MESSAGE_SIZE:]
    try:
        _public_key().verify(signature, message)
    except InvalidSignature as exc:
        raise InvalidTicketSignatureError("Ticket signature does not match.") from exc

    ticket_id_bytes, event_id_bytes, version = struct.unpack(_MESSAGE_FORMAT, message)
    return TicketClaims(
        ticket_id=uuid.UUID(bytes=ticket_id_bytes),
        event_id=uuid.UUID(bytes=event_id_bytes),
        version=version,
    )
