#include "utils.h"
#include "globals.h"
#include <stdio.h>

void process_data(MyData* data_struct) {
    int local_array[5] = {10, 20, 30, 40, 50};
    LogLevel current_log_level = LOG_INFO;

    g_data_ptr = local_array;
    helper_function(g_data_ptr, 5);

    if (g_current_state == STATE_IDLE) {
        g_current_state = STATE_RUNNING;
    }

    if (data_struct->value < 0) {
        g_error_code = -1; 
        g_current_state = STATE_ERROR;
    }

    const char* msg = get_state_string(g_current_state);
    if (current_log_level <= LOG_INFO) {
        puts(msg);
    }
}

int main() {
    MyData data = {1, 99.9};
    process_data(&data);
    return 0;
}
