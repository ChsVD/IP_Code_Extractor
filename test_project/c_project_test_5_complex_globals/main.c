#include <stdio.h>
#include "c_globals.h"      // 包含在 .c 中定义的变量
#include "header_globals.h" // 包含在 .h 中定义的变量

// IP核入口函数
void process_complex_data(int input_val) {
    printf("--- Processing complex data ---\n");

    // 1. 使用在 .h 中定义的 [typedef struct] 变量 (g_header_config)
    if (input_val > g_header_config.threshold) {
        g_header_config.mode = -1; // 写入
    }

    // 2. 使用在 .c 中定义的 [struct] 变量 (g_c_vector)
    g_c_vector.x += (float)input_val; // 读取和写入

    // 3. 使用在 .h 中定义的 [union] 变量 (g_header_raw_value)
    printf("Raw data as integer: %d\n", g_header_raw_value.i_val); // 读取

    // 4. 使用在 .c 中定义的 [typedef union] 变量 (g_c_status_packet)
    if (g_c_status_packet.bits.error_flag == 1) {
        g_c_status_packet.bits.packet_type = 0xF; // 写入
    }
}

// main 函数用于独立测试
int main() {
    process_complex_data(200);
    return 0;
}
