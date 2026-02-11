#include "utils.h"
#include <stdio.h>

void helper_function(int *arr, int size) {
    char local_buffer[MAX_DATA_POINTS]; 
    printf("Helper function processing array... Buffer size is %d\n", MAX_DATA_POINTS);

    for (int i = 0; i < size; i++) {
        arr[i] = arr[i] * 2;
    }
    local_buffer[0] = 'a';
}

const char* get_state_string(enum SystemState state) {
    switch (state) {
        case STATE_IDLE: return "Idle";
        case STATE_RUNNING: return "Running";
        case STATE_ERROR: return "Error";
        default: return "Unknown";
    }
}
