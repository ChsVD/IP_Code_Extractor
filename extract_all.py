import clang.cindex
from typing import Dict, Any
from pathlib import Path
import sys
import os
import re
from utils import create_tu, read_file_content, get_type_name, is_from_standard_library
from config import standard_library_headers
from utils import record_content_range, record_range_content, get_item_identifier, find_function_cursor
from main_class import MacroInfo,TypeInfo, CalleeInfo
from tree_sitter_app import macro_item_update, extract_macro_def_code

clang.cindex.Config.set_library_path('/usr/lib/llvm-18/lib')


def extract_global_type(node, tu_type_dict, tu_item_dict, file_cache):
    """(最终版) 结合子节点过滤和主动清理，精确处理 AST 结构，并提取 enum 类型。"""
    if is_from_standard_library(node):
        return

    # 步骤 1: 【过滤】 忽略任何作为 typedef 子节点的节点。
    if hasattr(node.semantic_parent, 'kind') and node.semantic_parent.kind == clang.cindex.CursorKind.TYPEDEF_DECL:
        return

    # --- NEW LOGIC: START ---
    # 步骤 2: 【新增过滤】 如果节点是 typedef，检查其底层类型。如果是 enum，则立即跳过。
    if node.kind == clang.cindex.CursorKind.TYPEDEF_DECL:
        # 获取 typedef 的底层类型，例如 `typedef enum MyEnum T;` 中的 `enum MyEnum`
        underlying_type = node.underlying_typedef_type
        # print(underlying_type.spelling)

        # 检查该类型的种类是否为 ENUM
        if 'enum' in underlying_type.spelling:
        # if underlying_type.kind == clang.cindex.TypeKind.ENUM:
            # 如果是，说明这是一个 typedef enum，我们不处理它，直接返回。
            return
            # --- NEW LOGIC: END ---

    # 检查当前节点是否是我们关心的类型 (struct, union, 或 enum)
    is_target_kind = node.kind in [
        clang.cindex.CursorKind.STRUCT_DECL,
        clang.cindex.CursorKind.UNION_DECL,
        # clang.cindex.CursorKind.ENUM_DECL,  # 新增：将 ENUM_DECL 添加到目标类型
        clang.cindex.CursorKind.TYPEDEF_DECL
    ]

    if not is_target_kind:
        return

    name = node.spelling
    if not name:
        return

    # ... (提取 def_code 的代码保持不变) ...
    file_path = node.location.file.name
    code = read_file_content(file_path, file_cache)
    if code is None: return
    def_code = record_range_content(code, record_content_range(node))

    if not def_code.strip().endswith(";"):
        def_code += ";"

    # 对 typedef 和 enum 定义，确保它们以分号结尾
    if node.kind == clang.cindex.CursorKind.TYPEDEF_DECL and not def_code.endswith(
            ";"):
        def_code += ";"
    elif node.kind in [clang.cindex.CursorKind.STRUCT_DECL,
                       clang.cindex.CursorKind.UNION_DECL] and not node.is_definition():
        # 如果只是一个前向声明 (如: struct MyStruct;)，我们通常不希望覆盖一个完整的定义
        if name in tu_type_dict and tu_type_dict[name].def_code.strip().endswith("}"):
            return
        if not def_code.endswith(";"):
            def_code += ";"

    # 步骤 2: 【清理】 如果当前是 typedef 节点，就主动删除其对应的、已记录的顶级 struct/union/enum。
    if node.kind == clang.cindex.CursorKind.TYPEDEF_DECL:
        underlying_type = node.underlying_typedef_type
        underlying_decl = underlying_type.get_declaration()

        # 检查底层类型是否是我们关心的 struct/union/enum
        if underlying_decl.kind in [clang.cindex.CursorKind.STRUCT_DECL, clang.cindex.CursorKind.UNION_DECL]:
            underlying_name = underlying_decl.spelling
            # print(f"找到了重定义的record类型,类型为{underlying_decl},名称是{underlying_name}")
            if underlying_name in tu_type_dict:
                del tu_type_dict[underlying_name]
                del tu_item_dict[underlying_name]
                # print(tu_type_dict)

    # ... (您原有的“更新/覆盖”策略和添加逻辑保持不变) ...
    if name in tu_type_dict:
        existing_def_code = tu_type_dict[name].def_code
        if len(def_code) <= len(existing_def_code):
            return

    # ... (计算 type_set 和 underlying_type_str 的逻辑) ...
    type_set = set()
    underlying_type_str = None
    if node.kind == clang.cindex.CursorKind.TYPEDEF_DECL:
        underlying_type = node.underlying_typedef_type
        underlying_type_str = get_type_name(underlying_type.spelling)
        underlying_decl = underlying_type.get_declaration()
        # 遍历底层类型的字段
        for child in underlying_decl.walk_preorder():
            if child.kind == clang.cindex.CursorKind.FIELD_DECL:
                type_set.add(get_type_name(child.type.spelling))
    elif node.kind in [clang.cindex.CursorKind.STRUCT_DECL, clang.cindex.CursorKind.UNION_DECL]:
        for child in node.get_children():
            if child.kind == clang.cindex.CursorKind.FIELD_DECL:
                type_set.add(get_type_name(child.type.spelling))
    elif node.kind == clang.cindex.CursorKind.ENUM_DECL:
        # 对于 enum，其 underlying_type 是整数类型 (如 int, unsigned int)
        underlying_type_str = node.enum_type.spelling
        # Enum 本身不包含其他复杂类型，所以 type_set 通常为空
        pass

    # ... (创建和存储 TypeInfo 对象的逻辑) ...
    type_info = TypeInfo(
        name=name,
        def_code=def_code,
        underlying_type=underlying_type_str,
        type_set=type_set
    )
    tu_type_dict[name] = type_info
    tu_item_dict[name] = {'kind': 'type', 'flag': False}


def extract_all_global_var_definitions(
        root_dir: str,
        tu_dict: Dict[str, Any],
        file_cache: Dict[str, str]
) -> Dict[str, str]:
    """
    【最终版，遵循用户新策略】扫描项目，提取所有全局变量的“定义”和“暂定定义”。

    此版本遵循以下规则：
    1. 遍历所有 .c 文件的 AST。
    2. 提取所有全局作用域的 VAR_DECL 节点。
    3. 明确【忽略】所有显式使用 `extern` 关键字的纯声明。
    4. 收集所有其他的声明和定义（包括暂定定义）。
    5. 如果同一个变量被收集多次，则保留代码更长的那一份（通常是带初始化的定义）。
    """
    print("\n--- 开始在整个项目中扫描全局变量声明和定义 ---")

    global_var_dict: Dict[str, str] = {}
    root_path = Path(root_dir)
    c_files = list(root_path.rglob("*.c"))

    if not c_files:
        print(f"警告: 在目录 '{root_dir}' 中未找到任何 .c 文件进行扫描。")
        return {}

    print(f"发现 {len(c_files)} 个 C 文件，开始逐个分析其 AST...")

    for c_file_path in c_files:
        c_file_str = str(c_file_path)
        tu = create_tu(c_file_str, tu_dict)
        if not tu:
            continue

        for node in tu.cursor.walk_preorder():
            if node.kind != clang.cindex.CursorKind.VAR_DECL:
                continue
            # print(node.spelling)
            # 检查是否在全局作用域
            is_global_scope = node.semantic_parent.kind == clang.cindex.CursorKind.TRANSLATION_UNIT
            if not is_global_scope:
                continue

            # --- 核心逻辑修改：忽略显式的 extern 声明 ---
            # StorageClass.EXTERN 表示代码中明确写了 'extern' 关键字
            if node.storage_class == clang.cindex.StorageClass.EXTERN:
                continue

            # 排除来自系统标准库的变量
            if is_from_standard_library(node):
                continue

            # 经过以上过滤，剩下的都是我们想要的：
            # - 带初始化的定义 (e.g., int x = 1;) -> is_definition() is True
            # - 暂定定义 (e.g., int x;) -> is_definition() is True
            # - 在头文件中不带 extern 的声明/定义

            var_name = node.spelling
            if not node.location.file:
                continue

            definition_file_path = node.location.file.name
            source_code = read_file_content(definition_file_path, file_cache)
            if not source_code:
                continue

            code_range = record_content_range(node)
            def_code = record_range_content(source_code, code_range).strip()

            if def_code and not def_code.endswith(';'):
                def_code += ';'

            # --- 核心逻辑修改：通过比较长度来保留最完整的定义 ---
            if var_name in global_var_dict:
                # 如果新发现的代码更长，就用它覆盖旧的
                if len(def_code) > len(global_var_dict[var_name]):
                    # print(f"    更新 '{var_name}' 的定义 (来自 {os.path.basename(definition_file_path)})") # 调试信息
                    global_var_dict[var_name] = def_code
            else:
                print(f"    发现全局变量声明/定义: {var_name} (在 {os.path.basename(definition_file_path)} 中)")
                global_var_dict[var_name] = def_code

    print(f"--- 全局变量扫描完成。共找到 {len(global_var_dict)} 个唯一的全局变量声明/定义。 ---\n")
    return global_var_dict


def extract_global_variable(node, tu_var_dict, tu_item_dict, file_cache):
    """
    提取全局变量并将其源代码存储到 tu_var_dict 中。

    :param node: 当前遍历到的 AST 节点 (Cursor)
    :param tu_var_dict: 用于存储 {变量名: 源代码} 的字典
    :param tu_item_dict: 用于跟踪所有顶层项的字典
    :param file_cache: 用于缓存文件内容的字典，避免重复读取
    """
    # 如果节点来自标准库，则跳过
    if is_from_standard_library(node):
        return

    # 确保处理的是全局变量 (其语义父节点是 TranslationUnit)
    if node.semantic_parent.kind != clang.cindex.CursorKind.TRANSLATION_UNIT:
        return

    identifier = node.spelling
    # 如果变量已经处理过，则跳过
    if identifier in tu_var_dict:
        return

    # 获取节点所在的文件路径
    file_path = node.location.file.name if node.location.file else None
    if not file_path:
        print(f"Warning: Could not determine file path for variable '{identifier}'. Skipping.")
        return

    # 从缓存或文件中读取源代码
    source_code = read_file_content(file_path, file_cache)
    if not source_code:
        print(f"Warning: Could not read source code from '{file_path}' for variable '{identifier}'. Skipping.")
        return

    # 记录变量声明在源代码中的范围 (行号、列号)
    content_range = record_content_range(node)

    # 根据范围提取变量声明的源代码
    variable_code = record_range_content(source_code, content_range)

    if not variable_code.endswith(";"):
        variable_code = variable_code + ";"

    variable_code = variable_code.replace("extern", "").strip()

    # 将提取到的变量声明源代码存入字典
    tu_var_dict[identifier] = variable_code

    # 标记该顶层项为变量
    tu_item_dict[identifier] = {'kind': 'variable', 'flag': False}


def extract_global_function(node, tu_func_dict, tu_item_dict, file_cache):
    """
    提取全局函数并将其源代码存储到 tu_func_dict 中。

    :param node: 当前遍历到的 AST 节点 (Cursor)
    :param tu_func_dict: 用于存储 {函数名: 源代码} 的字典
    :param tu_item_dict: 用于跟踪所有顶层项的字典
    :param file_cache: 用于缓存文件内容的字典，避免重复读取
    """
    # 如果节点不是定义或来自标准库，则跳过
    if not node.is_definition() or is_from_standard_library(node):
        return

    identifier = node.spelling
    # 如果函数已经处理过，则跳过
    if identifier in tu_func_dict:
        return


    # 获取节点所在的文件路径
    file_path = node.location.file.name if node.location.file else None
    if not file_path:
        print(f"Warning: Could not determine file path for function '{identifier}'. Skipping.")
        return

    # 从缓存或文件中读取源代码
    source_code = read_file_content(file_path, file_cache)
    if not source_code:
        print(f"Warning: Could not read source code from '{file_path}' for function '{identifier}'. Skipping.")
        return

    # 记录函数在源代码中的范围 (行号、列号)
    content_range = record_content_range(node)

    # 根据范围提取函数的源代码
    function_code = record_range_content(source_code, content_range)

    # 将提取到的函数源代码存入字典
    tu_func_dict[identifier] = function_code

    # 标记该顶层项为函数
    tu_item_dict[identifier] = {'kind': 'function', 'flag': False}


# --- 主解析函数 ---

def parse_file(tu, file_cache):
    tu_type_dict = {}
    tu_var_dict = {}
    tu_func_dict = {}
    tu_item_dict = {}

    stack = [tu.cursor]  # 从 TranslationUnit 的直接子节点开始

    while stack:
        node = stack.pop()
        if not is_from_standard_library(node):
            if node.kind in [clang.cindex.CursorKind.TYPEDEF_DECL,
                             clang.cindex.CursorKind.STRUCT_DECL,
                             clang.cindex.CursorKind.UNION_DECL,
                             clang.cindex.CursorKind.ENUM_DECL]:
                extract_global_type(node, tu_type_dict, tu_item_dict, file_cache)
                # print(f"找到了type节点{node.spelling}")
                # print(tu_type_dict)
                continue

            elif node.kind == clang.cindex.CursorKind.VAR_DECL:
                extract_global_variable(node, tu_var_dict, tu_item_dict,file_cache)

            elif node.kind == clang.cindex.CursorKind.FUNCTION_DECL:
                extract_global_function(node, tu_func_dict, tu_item_dict,file_cache)

        children = list(node.get_children())
        if children:
            # 为了保持与原递归相同的遍历顺序（从左到右），我们逆序压入
            stack.extend(reversed(children))
    return tu_type_dict, tu_var_dict, tu_func_dict, tu_item_dict


import sys
import clang.cindex

# --- 配置 (如果需要) ---
# 如果您的 libclang.so/.dll/.dylib 不在标准路径下，请取消下面这行的注释并设置正确的路径
# 例如: clang.cindex.Config.set_library_file('/usr/lib/llvm-14/lib/libclang.so.1')

# 我们要分析的 C 代码
C_CODE = """
typedef struct AppSetting {
    int settings_id;
} AppSettings;
"""



# --- 主执行函数 ---

def main():
    root_dir = "test_project"
    if not os.path.exists(root_dir):
        os.makedirs(root_dir)

    main_c_path = os.path.join(root_dir, "main.c")
    c_code_content = """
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
    printf("User ID: %d, Name: %s\\n", user.id, user.name);
}

int main() {
    struct RawData raw = {0, NULL}; // 使用独立的 struct
    AppSettings settings = {1, {101, "Admin"}};
    print_user(settings.owner);
    return 0;
}
"""
    with open(main_c_path, "w", encoding="utf-8") as f:
        f.write(c_code_content)

    print(f"虚拟 C 工程已创建: {main_c_path}\n")

    target_c_file = main_c_path

    tu_dict = {}
    file_cache = {}

    print("--- 步骤 2: 创建解析树(Translation Unit) ---")
    tu = create_tu(target_c_file, tu_dict)
    if not tu:
        print("创建 TU 失败。")
        return
    print(f"文件 '{target_c_file}' 解析成功。\n")

    print("--- 步骤 3, 4, 5: 开始提取声明... ---")
    tu_types, tu_vars, tu_funcs, tu_items = parse_file(tu, file_cache)
    print("提取完成。\n")

    print("=" * 20 + " 提取结果 " + "=" * 20)

    print("\n[+] 找到的类型声明:")
    if not tu_types:
        print("  无")
    else:
        for identifier, type_info in tu_types.items():
            print(f"  - 名称 (key): '{identifier}'")
            print(f"    底层类型: {type_info.underlying_type}")
            # 将 set 转换为 sorted list 以保证输出顺序稳定
            print(f"    包含类型: {sorted(list(type_info.type_set)) if type_info.type_set else '无'}")
            print(f"    定义代码: {type_info.def_code.strip()}")

    print("\n[+] 找到的全局变量声明:")
    if not tu_vars:
        print("  无")
    else:
        for identifier, var_code in tu_vars.items():
            # var_code 是源码字符串，不是字典
            print(f"  - 名称: '{identifier}'")
            print(f"    代码: {var_code.strip()[:50]}...")  # 只打印前50个字符预览

    print("\n[+] 找到的函数声明:")
    if not tu_funcs:
        print("  无")
    else:
        for identifier, func_code in tu_funcs.items():
            # func_code 是源码字符串，不是字典
            print(f"  - 名称: '{identifier}'")
            print(f"    代码片段: {func_code.strip()[:50]}...")

    print("\n" + "=" * 52)

if __name__ == '__main__':
    main()