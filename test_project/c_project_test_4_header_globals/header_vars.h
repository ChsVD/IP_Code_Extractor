#ifndef HEADER_VARS_H
#define HEADER_VARS_H

/**
 * @file header_vars.h
 * @brief IMPORTANT: This file intentionally defines global variables directly
 * in the header, which is generally bad practice but serves as a crucial
 * test case for the analysis tool.
 */

// 直接在头文件中定义并初始化全局变量
int g_header_defined_status = 1; // 1 = OK, 0 = Error
double g_header_defined_config_value = 99.5;

#endif // HEADER_VARS_H
