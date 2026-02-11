#include <stdio.h>
#include "c_globals.h"
#include "header_globals.h"

void process_complex_data(int input_val) {
    printf("--- Processing complex data ---\n");
    if (input_val > g_header_config.threshold) {
        g_header_config.mode = -1;
    }
    g_c_vector.x += (float)input_val;
    printf("Raw data as integer: %d\n", g_header_raw_value.i_val);
    if (g_c_status_packet.bits.error_flag == 1) {
        g_c_status_packet.bits.packet_type = 0xF;
    }
}

int main() {
    process_complex_data(200);
    return 0;
}
