#ifndef HEADER_GLOBALS_H
#define HEADER_GLOBALS_H
#include "definitions.h"

// --- 【关键修改】 ---
// g_header_config 的【完整定义】在这里。
// 您的工具必须能够识别出这个定义比 definitions.h 中的声明更“好”，并保留它。
SystemConfig g_header_config = {
    .mode = 2, 
    .threshold = 150.75f
};

// 另一个在头文件中定义的变量
union RawData g_header_raw_value = {.f_val = 3.14f};

#endif // HEADER_GLOBALS_H
