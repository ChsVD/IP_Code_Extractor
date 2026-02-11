#include "logic.h"
#include "globals.h" // 包含 extern 声明
#include <string.h>

void update_status(const char* new_status) {
    // 这个函数使用了在 globals.c 中定义的变量
    g_c_defined_counter++;
    strcpy(g_c_defined_message_buffer, new_status);
}
