#ifndef GLOBALS_H
#define GLOBALS_H

// --- 类型定义 ---
// 基础类型
typedef struct Params{
    int is_enabled;
    float gain;
} ControlParams;

// 为 extern 变量准备的复杂类型
typedef struct System{
    int id;
    long timestamp;
    char event_data[32];
} SystemEvent;

typedef union Packet{
    char raw_bytes[4];
    int type;
    float value;
} InputPacket;

// --- 在头文件中定义的全局变量 (将被工具找到) ---
ControlParams g_control_params = { .is_enabled = 1, .gain = 2.5f };
int g_data_buffer[256] = {0};

#endif // GLOBALS_H
