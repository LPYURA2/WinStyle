/* Linux host transport for the existing serialized, owned PE profiles.
 * No new system calls or execution permissions are introduced here.
 */
#ifndef WINSTYLE_NATIVE_TRANSPORT_H
#define WINSTYLE_NATIVE_TRANSPORT_H

#include <errno.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "wire.h"

struct WsNativeTransport {
    uint32_t sequence;
    uint32_t request_limit;
    int broken;
};

static inline int ws_transfer_packet(long operation, int descriptor,
                                     void *buffer, size_t remaining)
{
    unsigned char *cursor = buffer;
    while (remaining) {
        long count = syscall(operation, descriptor, cursor, remaining);
        if (count < 0 && errno == EINTR)
            continue;
        if (count <= 0 || (size_t)count > remaining)
            return -1;
        cursor += count;
        remaining -= (size_t)count;
    }
    return 0;
}

/* The broker owns the deadline. The caller must serialize this exchange.
 * A service error does not poison the transport; a framing or I/O error does.
 */
static inline uint32_t ws_exchange_packet(struct WsNativeTransport *state,
                                          struct packet *request,
                                          struct packet *response,
                                          uint32_t failure_status)
{
    if (state->broken || state->sequence >= state->request_limit)
        return failure_status;

    request->magic = MAGIC;
    request->version = VERSION;
    request->seq = ++state->sequence;
    memset(response, 0, sizeof *response);

    if (ws_transfer_packet(SYS_write, STDOUT_FILENO, request, sizeof *request) ||
        ws_transfer_packet(SYS_read, STDIN_FILENO, response, sizeof *response) ||
        response->magic != MAGIC ||
        response->version != VERSION ||
        response->op != request->op ||
        response->seq != state->sequence ||
        response->a > UINT16_MAX) {
        state->broken = 1;
        return failure_status;
    }
    return (uint32_t)response->a;
}

#endif
