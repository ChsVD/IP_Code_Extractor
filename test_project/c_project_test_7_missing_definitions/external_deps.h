#ifndef EXTERNAL_DEPS_H
#define EXTERNAL_DEPS_H
#include "globals.h" // 依赖上面定义的类型

/**
 * @file external_deps.h
 * @brief 这些变量在此被声明，但故意在项目中不提供它们的定义。
 * 这是为了测试工具如何处理对外部模块的、无法被满足的依赖。
 */

// 1. 结构体指针 (类型: SystemEvent*)
 SystemEvent* g_ptr_to_current_event;

// 2. 结构体数组 (类型: SystemEvent[])
 SystemEvent g_event_queue[10];

// 3. Union 数组 (类型: InputPacket[])
 InputPacket g_packet_buffer[5];

// 4. 多维数组 (类型: float[][])
 float g_calibration_matrix[4][4];

#endif // EXTERNAL_DEPS_H
