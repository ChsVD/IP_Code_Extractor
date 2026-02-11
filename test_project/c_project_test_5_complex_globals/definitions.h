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

// 4. 使用 typedef 定义的 union (包含位域的复杂示例)
typedef union {
    uint32_t raw;
    struct {
        uint32_t data_field : 24;
        uint32_t packet_type : 4;
        uint32_t error_flag : 1;
        uint32_t : 3; // padding
    } bits;
} StatusPacket;

#endif // DEFINITIONS_H
