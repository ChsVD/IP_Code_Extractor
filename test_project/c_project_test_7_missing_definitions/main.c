#include <stdio.h>
#include "globals.h"        // 包含已定义的全局变量
#include "helpers.h"
#include "external_deps.h"  // 【关键】包含只有 extern 声明的变量

/**
 * @brief IP 核入口函数。
 * 它同时依赖于项目内部定义的全局变量和外部的、只有声明的全局变量。
 */
void run_simulation_step(int input_value) {
    // --- 1. 使用项目内部可找到定义的全局变量 ---
    if (g_control_params.is_enabled) {
        validate_buffer(); // 间接使用 g_data_buffer
        g_data_buffer[input_value % 256] = input_value;
    }

    // --- 2. 【关键】使用项目中【只有声明】的全局变量 ---
    // 工具必须能够识别出函数对下面这些变量的依赖

    // 使用结构体指针
    if (g_ptr_to_current_event != NULL) {
        g_ptr_to_current_event->timestamp = 12345L;
    }

    // 使用结构体数组
    g_event_queue[0].id = input_value;

    // 使用 Union 数组
    g_packet_buffer[0].type = 1;

    // 使用多维数组
    float calibration_factor = g_calibration_matrix[2][2];

    printf("Step complete. Calibration factor: %f\n", calibration_factor);
}

// main 函数用于独立测试 (在实际项目中，外部依赖会被链接器满足)
int main() {
    // 为了能编译通过，我们在这里提供一个假的定义
    SystemEvent dummy_event;
    SystemEvent* g_ptr_to_current_event = &dummy_event;
    SystemEvent g_event_queue[10];
    InputPacket g_packet_buffer[5];
    float g_calibration_matrix[4][4] = {{1.0f}};

    run_simulation_step(50);
    return 0;
}
