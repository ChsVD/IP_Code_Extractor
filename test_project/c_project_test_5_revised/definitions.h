#ifndef DEFINITIONS_H
#define DEFINITIONS_H
#include <stdint.h>

// 1. 直接定义的 struct
struct Vector3D {
    float x;
    float y;
    float z;
};

// 2. 使用 typedef 定义的 struct
typedef struct {
    int mode;
    float threshold;
} SystemConfig;

// 3. 直接定义的 union
union RawData {
    int i_val;
    float f_val;
    char c_val[4];
};

// 4. 使用 typedef 定义的 union
typedef union {
    uint32_t raw;
    struct {
        uint32_t data_field : 24;
        uint32_t packet_type : 4;
        uint32_t error_flag : 1;
        uint32_t : 3; // padding
    } bits;
} StatusPacket;

// --- 【关键修改】 ---
// 新增: 一个不带 extern 的全局变量声明 (暂定定义)。
// 这将测试工具是否能正确处理同一个变量的多个声明/定义。
SystemConfig g_header_config;

#endif // DEFINITIONS_H
