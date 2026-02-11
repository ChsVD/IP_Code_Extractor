#include "utils.h"
#include <stdio.h>

// 1. 使用 static 函数声明
static int private_multiplier(int val) {
    return val * 2;
}

void helper_function(int *arr, int size) {
    printf("Helper function processing array...\n");
    for (int i = 0; i < size; i++) {
        arr[i] = private_multiplier(arr[i]);
    }
}

// 新增：get_state_string 函数的实现
const char* get_state_string(enum SystemState state) {
    switch (state) {
        case STATE_IDLE:
            return "System is Idle";
        case STATE_RUNNING:
            return "System is Running";
        case STATE_ERROR:
            return "System is in Error State";
        default:
            return "Unknown State";
    }
}
