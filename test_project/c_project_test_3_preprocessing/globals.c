#include "globals.h"
#include <stddef.h>

int *g_data_ptr = NULL;
enum SystemState g_current_state = STATE_IDLE;
int g_error_code = 0;
