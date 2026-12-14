/* WinStyle IPC v3: shared native contract. See runtime/wire.py. */
#ifndef WINSTYLE_WIRE_H
#define WINSTYLE_WIRE_H

#include <stddef.h>
#include <stdint.h>

#define MAGIC UINT32_C(0x33505357)
#define VERSION UINT32_C(3)
#define CAP 256u

enum WinStyleOperation {
    WS_OP_FILE_OPEN = 1,
    WS_OP_FILE_READ = 2,
    WS_OP_FILE_WRITE = 3,
    WS_OP_FILE_CLOSE = 4,
    WS_OP_FILE_SYNC = 5,
    WS_OP_FILE_SEEK = 6,
    WS_OP_COMPLETE = 7,
    WS_OP_FILE_OPEN_W = 8,
    WS_OP_REG_CREATE = 20,
    WS_OP_REG_OPEN = 21,
    WS_OP_REG_SET = 22,
    WS_OP_REG_QUERY = 23,
    WS_OP_REG_DELETE = 24,
    WS_OP_REG_CLOSE = 25,
    WS_OP_REG_COMPLETE = 26,
    WS_OP_GUI_CREATE = 40,
    WS_OP_GUI_SHOW = 41,
    WS_OP_GUI_GETDC = 42,
    WS_OP_GUI_RELEASEDC = 43,
    WS_OP_GUI_PIXEL = 44,
    WS_OP_GUI_PEEK = 45,
    WS_OP_GUI_DESTROY = 46,
    WS_OP_GUI_COMPLETE = 47,
    WS_OP_GUI_BLIT = 48,
    WS_OP_GUI_FRAME_BEGIN = 49,
    WS_OP_GUI_FRAME_CHUNK = 50,
    WS_OP_GUI_FRAME_COMMIT = 51,
    WS_OP_GUI_SHARED_PRESENT = 52,
    WS_OP_GUI_SET_TIMER = 53,
    WS_OP_GUI_KILL_TIMER = 54,
    WS_OP_AUDIO_OPEN = 60,
    WS_OP_AUDIO_WRITE = 61,
    WS_OP_AUDIO_RESET = 62,
    WS_OP_AUDIO_CLOSE = 63,
    WS_OP_AUDIO_COMPLETE = 64,
    WS_OP_GET_PID = 70,
    WS_OP_EVENT_CREATE = 71,
    WS_OP_EVENT_SET = 72,
    WS_OP_EVENT_RESET = 73,
    WS_OP_EVENT_WAIT = 74,
    WS_OP_EVENT_CLOSE = 75,
};

struct packet {
    uint32_t magic;
    uint32_t version;
    uint32_t op;
    uint32_t seq;
    uint64_t a;
    uint64_t b;
    unsigned char data[CAP];
};

_Static_assert(sizeof(struct packet) == 288, "wire size");
_Static_assert(offsetof(struct packet, magic) == 0, "wire magic offset");
_Static_assert(offsetof(struct packet, version) == 4, "wire version offset");
_Static_assert(offsetof(struct packet, op) == 8, "wire operation offset");
_Static_assert(offsetof(struct packet, seq) == 12, "wire sequence offset");
_Static_assert(offsetof(struct packet, a) == 16, "wire first argument offset");
_Static_assert(offsetof(struct packet, b) == 24, "wire second argument offset");
_Static_assert(offsetof(struct packet, data) == 32, "wire payload offset");

#endif
