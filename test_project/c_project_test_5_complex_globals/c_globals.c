#include "c_globals.h"

// 在 .c 文件中进行定义和初始化
struct Vector3D g_c_vector = {1.0f, 2.0f, 3.0f};
StatusPacket g_c_status_packet = {.raw = 0x1A000001}; // type=A, error=1
StatusPacket g_c_status_packetois;
