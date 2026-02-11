#include "helpers.h"
#include "globals.h"
void validate_buffer(void) {
    g_data_buffer[0]++; // 修改已定义的全局变量
}
