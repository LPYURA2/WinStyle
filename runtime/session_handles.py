"""Session-local translation of public handles to typed backend identifiers.

The existing wire encodings are preserved. Backend services still own the
resources themselves; removing a translation is not a backend close.
Dispatch and teardown must be serialized by the session owner.
"""
from dataclasses import dataclass
from enum import IntEnum

from wsbroker import ProtocolError

EVENT_TAG = 1 << 63
MAX_BACKEND_ID = 1 << 61


class HandleKind(IntEnum):
    FILE = 0
    REGISTRY = 1
    AUDIO = 2
    GUI = 3
    EVENT = 4


@dataclass(frozen=True)
class HandleEntry:
    kind: HandleKind
    backend_id: int


class SessionHandles:
    def __init__(self):
        self._entries = {}
        self._reverse = {}
        self._next_gui = 1

    def publish(self, kind, backend_id):
        if not isinstance(kind, HandleKind) or type(backend_id) is not int or backend_id <= 0:
            raise ProtocolError('invalid backend handle')
        entry = HandleEntry(kind, backend_id)
        if entry in self._reverse:
            raise ProtocolError('duplicate backend handle')

        if kind == HandleKind.GUI:
            if self._next_gui >= MAX_BACKEND_ID:
                raise ProtocolError('GUI handle range')
            public = self._next_gui * 4 + int(kind)
        elif kind == HandleKind.EVENT:
            if backend_id >= EVENT_TAG - 1:
                raise ProtocolError('event handle range')
            public = EVENT_TAG | backend_id
        else:
            if backend_id >= MAX_BACKEND_ID:
                raise ProtocolError('backend handle range')
            public = backend_id * 4 + int(kind)

        if public in self._entries:
            raise ProtocolError('duplicate public handle')
        self._entries[public] = entry
        self._reverse[entry] = public
        if kind == HandleKind.GUI:
            self._next_gui += 1
        return public

    def resolve(self, public, kind):
        """Return the backend identifier, or the invalid identifier zero."""
        entry = self._entries.get(public)
        return entry.backend_id if entry is not None and entry.kind == kind else 0

    def public_for(self, kind, backend_id):
        return self._reverse.get(HandleEntry(kind, backend_id), 0)

    def remove(self, public, kind):
        entry = self._entries.get(public)
        if entry is None or entry.kind != kind:
            raise ProtocolError('invalid handle removal')
        del self._entries[public]
        del self._reverse[entry]

    def remove_backend(self, kind, backend_id):
        public = self.public_for(kind, backend_id)
        self.remove(public, kind)

    def count(self, kind):
        return sum(entry.kind == kind for entry in self._entries.values())

    def clear(self):
        self._entries.clear()
        self._reverse.clear()
