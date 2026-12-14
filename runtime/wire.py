"""Version 3 wire format and Linux host pipe transport.

No fixture imports. The matching C declaration is runtime/wire.h.
Operation-specific argument validation remains with the owning service.
"""
import os
import selectors
import struct
import time
from enum import IntEnum

from runtime.protocol_error import ProtocolError

MAGIC = 0x33505357
VERSION = 3
CAP = 256
PACKET = struct.Struct('<IIIIQQ256s')

# Historical fixture defaults, not a limit on the general Windows API.
MAX_REQUESTS = 64
TIMEOUT = 4.0


class Operation(IntEnum):
    FILE_OPEN = 1
    FILE_READ = 2
    FILE_WRITE = 3
    FILE_CLOSE = 4
    FILE_SYNC = 5
    FILE_SEEK = 6
    COMPLETE = 7
    FILE_OPEN_W = 8
    REG_CREATE = 20
    REG_OPEN = 21
    REG_SET = 22
    REG_QUERY = 23
    REG_DELETE = 24
    REG_CLOSE = 25
    REG_COMPLETE = 26
    GUI_CREATE = 40
    GUI_SHOW = 41
    GUI_GETDC = 42
    GUI_RELEASEDC = 43
    GUI_PIXEL = 44
    GUI_PEEK = 45
    GUI_DESTROY = 46
    GUI_COMPLETE = 47
    GUI_BLIT = 48
    GUI_FRAME_BEGIN = 49
    GUI_FRAME_CHUNK = 50
    GUI_FRAME_COMMIT = 51
    GUI_SHARED_PRESENT = 52
    GUI_SET_TIMER = 53
    GUI_KILL_TIMER = 54
    AUDIO_OPEN = 60
    AUDIO_WRITE = 61
    AUDIO_RESET = 62
    AUDIO_CLOSE = 63
    AUDIO_COMPLETE = 64
    GET_PID = 70
    EVENT_CREATE = 71
    EVENT_SET = 72
    EVENT_RESET = 73
    EVENT_WAIT = 74
    EVENT_CLOSE = 75

# File IPC compatibility aliases for existing combined profiles.
OPEN = Operation.FILE_OPEN.value
READ_FILE = Operation.FILE_READ.value
WRITE_FILE = Operation.FILE_WRITE.value
CLOSE_FILE = Operation.FILE_CLOSE.value
SYNC_FILE = Operation.FILE_SYNC.value
SEEK_FILE = Operation.FILE_SEEK.value
DONE = Operation.COMPLETE.value
OPEN_W = Operation.FILE_OPEN_W.value


def packet(op, seq, a=0, b=0, data=b''):
    if type(data) is not bytes or len(data) > CAP:
        raise ProtocolError('payload')
    return PACKET.pack(MAGIC, VERSION, op, seq, a, b, data)


def io_ready(fd, event, deadline):
    with selectors.DefaultSelector() as selector:
        selector.register(fd, event)
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not selector.select(remaining):
            raise ProtocolError('deadline')


def read_packet(fd, deadline):
    raw = bytearray()
    while len(raw) < PACKET.size:
        io_ready(fd, selectors.EVENT_READ, deadline)
        try:
            block = os.read(fd, PACKET.size - len(raw))
        except BlockingIOError:
            continue
        if not block:
            raise ProtocolError('truncated packet')
        raw.extend(block)
    return bytes(raw)


def write_packet(fd, data, deadline):
    while data:
        io_ready(fd, selectors.EVENT_WRITE, deadline)
        try:
            written = os.write(fd, data)
        except BlockingIOError:
            continue
        except BrokenPipeError as error:
            raise ProtocolError('broken pipe') from error
        if written <= 0:
            raise ProtocolError('response write')
        data = data[written:]
