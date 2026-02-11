#include "globals.h"
#include <stddef.h> // for NULL

// 全局变量的定义和初始化
int *g_data_ptr = NULL;
char g_message_buffer[100] = "Initial Message";

// 新增：enum 全局变量的定义
enum SystemState g_current_state = STATE_IDLE;
