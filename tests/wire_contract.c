/* Host-only interoperability probe: emit operation values and one v3 packet. */
#include <stdio.h>
#include "../runtime/wire.h"

int main(void)
{
    const uint32_t operations[] = {
        WS_OP_FILE_OPEN,
        WS_OP_FILE_READ,
        WS_OP_FILE_WRITE,
        WS_OP_FILE_CLOSE,
        WS_OP_FILE_SYNC,
        WS_OP_FILE_SEEK,
        WS_OP_COMPLETE,
        WS_OP_FILE_OPEN_W,
        WS_OP_REG_CREATE,
        WS_OP_REG_OPEN,
        WS_OP_REG_SET,
        WS_OP_REG_QUERY,
        WS_OP_REG_DELETE,
        WS_OP_REG_CLOSE,
        WS_OP_REG_COMPLETE,
        WS_OP_GUI_CREATE,
        WS_OP_GUI_SHOW,
        WS_OP_GUI_GETDC,
        WS_OP_GUI_RELEASEDC,
        WS_OP_GUI_PIXEL,
        WS_OP_GUI_PEEK,
        WS_OP_GUI_DESTROY,
        WS_OP_GUI_COMPLETE,
        WS_OP_GUI_BLIT,
        WS_OP_GUI_FRAME_BEGIN,
        WS_OP_GUI_FRAME_CHUNK,
        WS_OP_GUI_FRAME_COMMIT,
        WS_OP_GUI_SHARED_PRESENT,
        WS_OP_GUI_SET_TIMER,
        WS_OP_GUI_KILL_TIMER,
        WS_OP_AUDIO_OPEN,
        WS_OP_AUDIO_WRITE,
        WS_OP_AUDIO_RESET,
        WS_OP_AUDIO_CLOSE,
        WS_OP_AUDIO_COMPLETE,
        WS_OP_GET_PID,
        WS_OP_EVENT_CREATE,
        WS_OP_EVENT_SET,
        WS_OP_EVENT_RESET,
        WS_OP_EVENT_WAIT,
        WS_OP_EVENT_CLOSE,
    };
    const struct packet sample = {
        .magic = MAGIC, .version = VERSION, .op = WS_OP_FILE_WRITE,
        .seq = 17, .a = UINT64_C(0x1122334455667788),
        .b = UINT64_C(0x8877665544332211), .data = {0, 1, 2, 255}
    };
    if (fwrite(operations, sizeof operations, 1, stdout) != 1)
        return 1;
    return fwrite(&sample, sizeof sample, 1, stdout) == 1 ? 0 : 1;
}
