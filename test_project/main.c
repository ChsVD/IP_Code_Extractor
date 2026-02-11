
#include <stdio.h>

int g_total_count = 0;
const char* g_app_name = "SIP_502_v0.1";

// 基础类型定义
typedef struct {
    int id;
    char name[50];
} User;

// 复合类型定义，其成员包含其他自定义类型
typedef struct AppSetting{
    int settings_id;
    User owner; // 依赖 User 类型
} AppSettings;

// 独立的 struct 定义（没有通过 typedef 起别名）
struct RawData {
    int length;
    char* buffer;
};

void print_user(User user);

int process_data(int* data, int size) {
    if (size > 100) { return -1; }
    for (int i = 0; i < size; i++) {
        data[i] = data[i] * 2;
        g_total_count++;
    }
    return g_total_count;
}

void print_user(User user) {
    printf("User ID: %d, Name: %s\n", user.id, user.name);
}

int main() {
    struct RawData raw = {0, NULL}; // 使用独立的 struct
    AppSettings settings = {1, {101, "Admin"}};
    print_user(settings.owner);
    return 0;
}
