// ./test_project/sample.h

#define MAX_SIZE 1024
#define PI 3.1415926535
#define DEBUG_MODE

#define SQUARE(x) ((x) * (x))
#define MIN(a, b) ((a) < (b) ? (a) : (b))

// 嵌套宏（合法但复杂）
#define OUTER(val) INNER(val)
#define INNER(x) (x + 10)

// 注释和空行不影响
#define VERSION "v1.0"

/* 多行宏（虽然不常见，但 tree-sitter 能处理） */
#define MULTILINE \
    do { \
        printf("hello\n"); \
    } while(0)