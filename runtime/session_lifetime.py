"""Ownership of host-side resources acquired for one runtime session.

Acquisition and teardown are serialized by the caller. A failed acquisition
unwinds earlier resources; teardown attempts every registered release in
reverse order, even if a release raises. No guest handle is stored here.
"""
from contextlib import ExitStack


class SessionLifetime:
    def __init__(self):
        self._releases = ExitStack()
        self._names = set()
        self._closed = False

    @property
    def closed(self):
        return self._closed

    def acquire(self, name, create, release):
        """Acquire a resource and register its corresponding release operation."""
        if self._closed:
            raise RuntimeError('runtime session already closed')
        if not isinstance(name, str) or not name or name in self._names:
            raise ValueError('invalid or duplicate session resource name')
        try:
            resource = create()
        except BaseException:
            self.close()
            raise
        self._releases.callback(release, resource)
        self._names.add(name)
        return resource

    def close(self):
        """Attempt all releases once. Propagate a release error to the caller."""
        if self._closed:
            return
        self._closed = True
        try:
            self._releases.close()
        finally:
            self._names.clear()
