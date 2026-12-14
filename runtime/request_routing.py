"""Common request envelope for the historical unified runtime profiles.

Backend argument validation remains the responsibility of each service.
The caller serializes dispatch and owns the sequence counter.
"""
from dataclasses import dataclass

from ws06b import broker as wire
from wsbroker import ProtocolError
from runtime.session_handles import HandleKind


@dataclass(frozen=True)
class Request:
    operation: int
    sequence: int
    first: int
    second: int
    payload: bytes


def decode_request(raw, *, closed, done, sequence, request_limit):
    if closed or done or sequence >= request_limit:
        raise ProtocolError('state')
    if type(raw) is not bytes or len(raw) != wire.PACKET.size:
        raise ProtocolError('size')
    magic, version, operation, next_sequence, first, second, payload = wire.PACKET.unpack(raw)
    if (magic, version, next_sequence) != (wire.MAGIC, wire.VERSION, sequence + 1):
        raise ProtocolError('header')
    return Request(operation, next_sequence, first, second, payload)


@dataclass(frozen=True)
class ServiceRoute:
    backend: str
    tag: HandleKind
    opens_handle: bool = False
    closes_handle: bool = False
