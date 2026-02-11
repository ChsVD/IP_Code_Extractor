#include "utils.h"
#include "globals.h"
#include <stdio.h> // for puts

// IP核入口函数
void process_data(MyData* data_struct) {
    int local_array[5] = {10, 20, 30, 40, 50};
    const char* state_message;

    // 使用 typedef enum 类型的局部变量
    LogLevel current_log_level = LOG_INFO;

    // 使用全局指针变量
    g_data_ptr = local_array;

    // 调用依赖的函数 (旧)
    helper_function(g_data_ptr, 5);

    // 使用全局 enum 变量
    g_current_state = STATE_RUNNING;

    // 调用依赖 enum 的新函数
    state_message = get_state_string(g_current_state);

    // 假装使用一下这个 message 和 log level
    if (current_log_level <= LOG_INFO) {
        puts(state_message);
    }
}

// main 函数用于独立测试，它不应该被打包进 IP 核
int main() {
    MyData data = {1, 99.9};
    process_data(&data);
    return 0;
}
