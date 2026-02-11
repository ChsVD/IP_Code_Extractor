#ifndef GLOBALS_H
#define GLOBALS_H

#define MAX_DATA_POINTS 256

typedef struct {
    int id;
    double value;
} MyData;

enum SystemState {
    STATE_IDLE,
    STATE_RUNNING,
    STATE_ERROR
};

typedef enum {
    LOG_DEBUG,
    LOG_INFO,
    LOG_WARNING,
    LOG_CRITICAL
} LogLevel;

extern int *g_data_ptr;
extern enum SystemState g_current_state;
extern int g_error_code;

#endif // GLOBALS_H
