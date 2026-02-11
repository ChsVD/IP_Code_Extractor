#ifndef HEADER_GLOBALS_H
#define HEADER_GLOBALS_H
#include "definitions.h" // 依赖类型定义

// 直接在头文件中定义全局变量 (坏实践，但很好的测试用例)
// 变量类型: typedef 定义的 struct
SystemConfig g_header_config = {
    .mode = 2, 
    .threshold = 150.75f
};

// 变量类型: 直接定义的 union
union RawData g_header_raw_value = {.f_val = 3.14f};

#endif // HEADER_GLOBALS_H
