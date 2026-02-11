#ifndef C_GLOBALS_H
#define C_GLOBALS_H
#include "definitions.h" // 依赖类型定义

// 'extern' 声明 (良好实践)
// 变量类型: 直接定义的 struct
extern struct Vector3D g_c_vector;

// 变量类型: typedef 定义的 union
extern StatusPacket g_c_status_packet;

#endif // C_GLOBALS_H
