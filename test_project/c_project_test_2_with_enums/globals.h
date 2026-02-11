#ifndef GLOBALS_H
#define GLOBALS_H

/* --- 类型定义 --- */
typedef struct {
    int id;
    double value;
} MyData;

// 新增：一个标准的 enum 定义
enum SystemState {
    STATE_IDLE,
    STATE_RUNNING,
    STATE_ERROR
};

// 新增：一个使用 typedef 定义的 enum
typedef enum {
    LOG_DEBUG,
    LOG_INFO,
    LOG_WARNING,
    LOG_CRITICAL
} LogLevel;


/* --- 全局变量声明 --- */
// 3. 全局指针类型变量
extern int *g_data_ptr;

// 3. 全局数组类型变量
extern char g_message_buffer[100];

// 新增：一个 enum 类型的全局变量
extern enum SystemState g_current_state;


#endif // GLOBALS_H
