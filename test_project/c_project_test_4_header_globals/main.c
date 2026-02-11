#include "logic.h"
#include "header_vars.h" // 【关键】包含定义在头文件中的变量
#include <stdio.h>

// IP核入口函数
void process_inputs(int input_value) {
    // 1. 使用在 header_vars.h 中定义的全局变量
    if (g_header_defined_status == 1) {

        // 读取和写入
        if (input_value > g_header_defined_config_value) {
            // 调用一个依赖于 .c 中定义的全局变量的函数
            update_status("Input Exceeds Config");
            g_header_defined_status = 0; // 修改头文件中定义的变量
        } else {
            update_status("Input OK");
        }
    }

    printf("Processing complete. Counter: %d, Message: %s\n",
           g_c_defined_counter, // 读取 .c 中定义的变量
           g_c_defined_message_buffer);
}

// main 函数用于独立测试
int main() {
    process_inputs(50);  // Should be OK
    process_inputs(120); // Should exceed config
    return 0;
}
