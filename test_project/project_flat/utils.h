#ifndef UTILS_H
#define UTILS_H

#include "globals.h" // 依赖全局类型

// 2. 使用指针类型形参的函数声明
void helper_function(int *arr, int size);

// 新增：一个使用 enum 类型作为参数的函数
const char* get_state_string(enum SystemState state);

#endif // UTILS_H
