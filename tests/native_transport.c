/* Host-only transport test. No PE code is mapped or executed. */
#define _GNU_SOURCE
#include <string.h>
#include "../runtime/native_transport.h"

enum { TRANSPORT_FAILURE = 31 };

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    int invalid = !strcmp(argv[1], "invalid");
    int budget = !strcmp(argv[1], "budget");
    int service_error = !strcmp(argv[1], "service-error");
    if (!invalid && !budget && !service_error && strcmp(argv[1], "normal"))
        return 64;

    struct WsNativeTransport state = {.request_limit = budget ? 1u : 2u};
    struct packet request = {.op = WS_OP_GET_PID}, response;
    uint32_t status = ws_exchange_packet(&state, &request, &response, TRANSPORT_FAILURE);
    if (state.sequence != 1)
        return 1;
    if (invalid) {
        if (status != TRANSPORT_FAILURE || !state.broken)
            return 2;
    } else if (status != (service_error ? 5u : 0u) || state.broken ||
               response.b != 1234) {
        return 3;
    }

    request = (struct packet){.op = WS_OP_EVENT_WAIT, .a = 9};
    status = ws_exchange_packet(&state, &request, &response, TRANSPORT_FAILURE);
    if (invalid || budget) {
        if (status != TRANSPORT_FAILURE || state.sequence != 1 ||
            !!state.broken != invalid)
            return 4;
    } else if (status || state.sequence != 2 || state.broken || response.b != 258) {
        return 5;
    }
    return 0;
}
