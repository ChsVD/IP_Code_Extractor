import os
import clang.cindex
from extract_all import parse_file
from parse_callee import callees_info_init
from utils import create_tu, get_type_name, find_function_cursor, record_content_range, is_from_standard_library, get_item_identifier, read_file_content, record_range_content
import re
from tree_sitter_app import  extract_function_macros
from tools_ts import extract_all_identifiers_ts


def mark_type_and_dependencies(type_name, tu_item_dict, tu_type_dict):
    """
    (新增独立函数) 递归地标记一个类型及其所有依赖项 (包括底层类型和成员类型)。
    """
    if type_name in tu_item_dict and not tu_item_dict[type_name]['flag']:
        tu_item_dict[type_name]['flag'] = True

        type_info = tu_type_dict.get(type_name)
        if type_info:
            # 1. 递归处理底层类型 (underlying_type)
            if type_info.underlying_type:
                mark_type_and_dependencies(type_info.underlying_type, tu_item_dict, tu_type_dict)

            # 2. 递归处理所有成员类型 (type_set)
            for dependent_type in type_info.type_set:
                mark_type_and_dependencies(dependent_type, tu_item_dict, tu_type_dict)


# def collect_global_in_func(function_cursor, tu_item_dict, tu_type_dict):
#     """(已修改) 收集函数中使用的全局变量，并递归标记其类型。"""
#     for node in function_cursor.walk_preorder():
#         if node.kind == clang.cindex.CursorKind.DECL_REF_EXPR:
#             referenced = node.referenced
#             if referenced and referenced.kind == clang.cindex.CursorKind.VAR_DECL and referenced.spelling in tu_item_dict:
#                 if referenced.semantic_parent.kind == clang.cindex.CursorKind.TRANSLATION_UNIT:
#                     # 标记全局变量本身
#                     tu_item_dict[referenced.spelling]['flag'] = True
#                     # 递归标记该全局变量的类型
#                     var_type_name = get_type_name(referenced.type.spelling)
#                     mark_type_and_dependencies(var_type_name, tu_item_dict, tu_type_dict)


def collect_global_in_func(function_cursor, tu_item_dict, tu_type_dict):
    """(已修改) 收集函数中使用的全局变量，并递归标记其类型。"""
    for node in function_cursor.walk_preorder():
        if node.kind == clang.cindex.CursorKind.DECL_REF_EXPR:
            print(f'函数{function_cursor.spelling}的引用name为{node.spelling}')
            if node.spelling in tu_item_dict and tu_item_dict[node.spelling]['kind'] == 'variable':
                # 标记全局变量本身
                tu_item_dict[node.spelling]['flag'] = True
                # 递归标记该全局变量的类型
                var_type_name = get_type_name(node.type.spelling)
                mark_type_and_dependencies(var_type_name, tu_item_dict, tu_type_dict)

# def collect_global_in_func(function_cursor, tu_item_dict, tu_type_dict):
    # """
    # 【最小化修改版】使用显式递归代替 walk_preorder，以确保对所有节点的遍历。
    #
    # 此版本保持了您原有的核心逻辑，只解决了遍历可能不执行的问题。
    # """
    #
    # def recursive_visitor(node):
    #     """
    #     一个递归的辅助函数，用于访问给定节点及其所有子孙节点。
    #     """
    #     # --- 1. 在当前节点上执行您的原始逻辑 ---
    #     if node.kind == clang.cindex.CursorKind.DECL_REF_EXPR:
    #         print(f'函数 {function_cursor.spelling} 的引用 name 为 {node.spelling}')
    #
    #         # 您的原始 if 条件
    #         if node.spelling in tu_item_dict and tu_item_dict[node.spelling]['kind'] == 'variable':
    #             # 标记全局变量本身
    #             tu_item_dict[node.spelling]['flag'] = True
    #             # 递归标记该全局变量的类型
    #             # (假设 mark_type_and_dependencies 和 get_type_name 已定义)
    #             var_type_name = get_type_name(node.type.spelling)
    #             mark_type_and_dependencies(var_type_name, tu_item_dict, tu_type_dict)
    #
    #     # --- 2. 递归访问所有子节点 ---
    #     for child in node.get_children():
    #         recursive_visitor(function_cursor)
    #
    # # 从起始节点开始递归遍历
    # recursive_visitor(function_cursor)
    # """
    #    【混合方案 v2】
    #    1. 使用 Tree-sitter 提取所有候选标识符的名字。
    #    2. 拿着这些名字，直接在整个翻译单元(TU)的顶层作用域中查找匹配的全局变量。
    #    """
    #
    # # --- 阶段一：Tree-sitter 提取候选者 ---
    # candidate_names = extract_all_identifiers_ts(function_code)
    # print(f"    [Tree-sitter] 在函数 '{function_cursor.spelling}' 中找到 {len(candidate_names)} 个候选标识符。")
    # if not candidate_names:
    #     return set()  # 返回一个空集合
    #
    # var_set = set()  # 存储最终确认的全局变量名
    #
    # # --- 阶段二：Libclang 在整个 TU 中验证 ---
    # # 我们不再遍历函数体，而是遍历 TU 的顶层节点
    # for node in tu.cursor.get_children():
    #
    #     # 我们只关心全局变量声明
    #     if node.kind == clang.cindex.CursorKind.VAR_DECL:
    #         var_name = node.spelling
    #
    #         # 检查这个全局变量的名字是否在我们的候选名单里
    #         if var_name in candidate_names:
    #             # 确认这是一个真正的全局变量 (虽然 get_children() 应该保证了这一点)
    #             if node.semantic_parent.kind == clang.cindex.CursorKind.TRANSLATION_UNIT:
    #
    #                 if var_name not in var_set:
    #                     print(f"    [Libclang] 确认 '{var_name}' 是一个全局变量依赖。")
    #                     var_set.add(var_name)
    #
    #                     # 在主字典中标记它
    #                     if var_name in tu_item_dict:
    #                         tu_item_dict[var_name]['flag'] = True
    #                     else:
    #                         print(f"    警告: 依赖的全局变量 '{var_name}' 在预扫描中未找到。")
    #
    #                     # 从这个顶层节点获取精确的类型信息
    #                     var_type_name = get_type_name(node.type.spelling)
    #                     mark_type_and_dependencies(var_type_name, tu_item_dict, tu_type_dict)

    # return var_set


# def collect_global_in_func(function_cursor, tu_item_dict, tu_type_dict):
#     """
#     【最终修正版】深度遍历函数 AST，可靠地收集所有对全局变量的引用。
#
#     此版本修复了以下问题：
#     1. 通过检查多种节点类型 (DECL_REF_EXPR, MEMBER_REF_EXPR 等) 来捕获间接引用。
#     2. 移除了不安全的 `in tu_item_dict` 检查，确保不会因为预扫描不完整而漏掉依赖。
#     """
#
#     # 使用一个集合来存储已经找到的全局变量名，避免重复处理
#     found_globals = set()
#
#     for node in function_cursor.walk_preorder():
#
#         # 我们寻找任何可能引用一个变量的节点
#         # DECL_REF_EXPR: 直接引用, e.g., `g_var`
#         # MEMBER_REF_EXPR: 成员引用, e.g., `g_struct.member`
#         # ARRAY_SUBSCRIPT_EXPR: 数组下标, e.g., `g_array[i]`
#
#         referenced_cursor = None
#
#         # Case 1: 直接引用或数组引用 (数组名本身是 DECL_REF_EXPR)
#         if node.kind == clang.cindex.CursorKind.DECL_REF_EXPR:
#             referenced_cursor = node.referenced
#
#         # Case 2: 结构体/联合体成员引用
#         elif node.kind == clang.cindex.CursorKind.MEMBER_REF_EXPR:
#             # `g_struct.member` -> 我们需要找到 `g_struct`
#             # 它通常是 MEMBER_REF_EXPR 的第一个子节点
#             base_of_member_access = None
#             for child in node.get_children():
#                 base_of_member_access = child
#                 break  # 只需要第一个子节点
#
#             if base_of_member_access and hasattr(base_of_member_access, 'referenced'):
#                 referenced_cursor = base_of_member_access.referenced
#
#         if referenced_cursor:
#             # 检查被引用的对象是否是一个全局变量
#             if referenced_cursor.kind == clang.cindex.CursorKind.VAR_DECL and \
#                     referenced_cursor.semantic_parent.kind == clang.cindex.CursorKind.TRANSLATION_UNIT:
#
#                 var_name = referenced_cursor.spelling
#
#                 # 如果是新发现的全局变量，则进行标记
#                 if var_name not in found_globals:
#                     print(f"    函数 '{function_cursor.spelling}' 依赖全局变量: {var_name}")
#                     found_globals.add(var_name)
#
#                     # --- 执行标记操作 ---
#                     # 标记全局变量本身
#                     if var_name in tu_item_dict:
#                         tu_item_dict[var_name]['flag'] = True
#                     else:
#                         # 如果预扫描没找到它，这是一个警告
#                         print(f"    警告: 函数依赖的全局变量 '{var_name}' 在预扫描阶段未找到定义。")
#
#                     # 递归标记该全局变量的类型
#                     # (您提到类型分析没问题，所以这里保留原有逻辑)
#                     var_type_name = get_type_name(referenced_cursor.type.spelling)
#                     mark_type_and_dependencies(var_type_name, tu_item_dict, tu_type_dict)


def collect_and_mark_types(function_cursor, tu_item_dict, tu_type_dict):
    """(已修改) 收集函数AST中直接使用的类型，然后交给标记函数处理。"""
    used_types = set()
    for node in function_cursor.walk_preorder():
        if hasattr(node, 'type') and node.type.spelling and not is_from_standard_library(node):
            used_types.add(get_type_name(node.type.spelling))

    for t in used_types:
        mark_type_and_dependencies(t, tu_item_dict, tu_type_dict)


# def collect_callees(function_cursor, tu_item_dict):
#     callee_names = set()
#     for node in function_cursor.walk_preorder():
#         if node.kind == clang.cindex.CursorKind.CALL_EXPR:
#             callee_cursor = node.referenced
#             if callee_cursor and callee_cursor.spelling in tu_item_dict:
#                 if tu_item_dict[callee_cursor.spelling]['kind'] == 'function':
#                     callee_names.add(callee_cursor.spelling)
#     return list(callee_names)

def collect_callees(function_cursor):
    """
    收集一个函数内部所有直接调用的其他函数的名称。

    这个版本不依赖任何外部字典，并且只处理直接的、通过名称进行的函数调用。
    它会忽略通过函数指针进行的间接调用。

    Args:
        function_cursor (clang.cindex.Cursor):
            要分析的函数声明的 libclang cursor。

    Returns:
        list[str]: 一个包含所有被调用函数名称的列表（已去重）。
    """
    callee_names = set()

    # 使用 walk_preorder 遍历函数体内的所有 AST 节点
    for node in function_cursor.walk_preorder():
        # 1. 检查节点类型是否为函数调用表达式
        if node.kind == clang.cindex.CursorKind.CALL_EXPR:

            # 2. 获取被调用函数所引用的声明 cursor
            #    node.referenced 对于直接调用会指向函数的 FUNCTION_DECL
            callee_cursor = node.referenced

            # 3. 检查 callee_cursor 是否有效，并且它确实是一个函数声明
            #    这可以过滤掉一些意外情况，比如 C++ 中的重载运算符调用等
            if callee_cursor and callee_cursor.kind == clang.cindex.CursorKind.FUNCTION_DECL:
                # 4. 将找到的函数名添加到集合中（set 会自动处理重复）
                callee_names.add(callee_cursor.spelling)

    # 将集合转换为列表并返回
    return list(callee_names)


def parse_function(file_path, function_name, tu, file_cache, tu_item_dict, tu_type_dict):
    function_cursor = find_function_cursor(tu, function_name)
    if not function_cursor:
        print(f"错误: 在文件 {file_path} 中未找到函数 '{function_name}' 的定义。")
        return None, None, None

    file_code = read_file_content(file_path, file_cache)
    function_code = record_range_content(file_code, record_content_range(function_cursor))
    callee_names = collect_callees(function_cursor)

    # 依赖标记
    collect_and_mark_types(function_cursor, tu_item_dict, tu_type_dict)
    collect_global_in_func(function_cursor, tu_item_dict, tu_type_dict)
    print(f'函数{function_name}的tu_item_dict为{tu_item_dict}')

    fun_item_dict = {name: item['kind'] for name, item in tu_item_dict.items() if item['flag']}

    return function_code, callee_names, fun_item_dict


# --- 主执行函数 ---

def main():
    # 准备环境
    root_dir, main_c_path = "test_project", "test_project/main.c"
    if not os.path.exists(root_dir): os.makedirs(root_dir)
    c_code_content = """
#include <stdio.h>

// 类型 1: 基本 struct
typedef struct {
    int id;
    char name[50];
} User;

// 类型 2: 另一个 struct
struct Config {
    int version;
};
// 类型 3: 类型2的 typedef
typedef struct Config Config_t;

// 全局变量 (其中一个是 struct 类型)
int g_request_count = 0;
User g_current_user = {1, "Admin"};

// 目标分析函数
void process_request(Config_t* config) {
    // 1. 使用全局变量 g_request_count
    g_request_count++;

    // 2. 使用全局变量 g_current_user (这会依赖 User 类型)
    printf("Processing for user: %s\\n", g_current_user.name);

    // 3. 使用参数 config (这会依赖 Config_t 和 Config 类型)
    printf("Config version: %d\\n", config->version);
}

int main() {
    struct Config main_config = {101};
    process_request(&main_config);
    return 0;
}
"""
    with open(main_c_path, "w", encoding="utf-8") as f:
        f.write(c_code_content)
    print(f"虚拟 C 工程已创建: {main_c_path}\n")

    # --- 开始执行分析 ---
    tu_dict, file_cache = {}, {}
    target_c_file = main_c_path

    print("--- 阶段 1: 全局扫描 ---")
    tu = create_tu(target_c_file, tu_dict)
    tu_types, _, _, tu_items = parse_file(tu, file_cache)
    print(f"全局扫描完成。共找到 {len(tu_items)} 个全局项目。\n")

    target_function_name = "process_request"
    print(f"--- 阶段 2: 聚焦分析函数 '{target_function_name}' ---")

    for item in tu_items.values(): item['flag'] = False

    code, callees, items = parse_function(
        target_c_file, target_function_name, tu, file_cache, tu_items, tu_types
    )

    if code:
        print("\n" + "=" * 20 + " 分析结果 " + "=" * 20)
        print(f"\n[1] 目标函数 '{target_function_name}' 的代码:")
        print("-" * 52, f"\n{code}\n", "-" * 52, sep="")

        print(f"\n[2] '{target_function_name}' 调用的函数 (Callees):")
        print(callees if callees else "无")

        print(f"\n[3] '{target_function_name}' 依赖的全局项目 (fun_item_dict):")
        if not items:
            print("  无")
        else:
            sorted_items = sorted(items.items(), key=lambda x: (x[1], x[0]))
            for name, kind in sorted_items:
                print(f"  - {name:<15} (种类: {kind})")
        print("\n" + "=" * 52)


if __name__ == '__main__':
    main()
#
#
# def collect_relevant_headers(function_cursor):
#     """记录所有在函数中使用的非标准库头文件"""
#     relevant_header_set = set()
#
#     def traverse(cursor):
#         if cursor.location.file:
#             if not is_from_standard_library(cursor):
#                 file_path = cursor.location.file.name
#                 relevant_header_set.add(file_path)
#
#         for child in cursor.get_children():
#             traverse(child)
#
#     traverse(function_cursor)
#
#     return relevant_header_set
#
#
# def collect_global_in_func(node, tu_item_dict):
#     """
#     收集目标函数中所有在 tu_item_dict 中出现的全局变量
#     """
#
#     def visit(cursor):
#         # 检查当前节点是否是全局变量的引用
#         if cursor.kind == clang.cindex.CursorKind.DECL_REF_EXPR:
#             referenced_cursor = cursor.referenced
#             if referenced_cursor and referenced_cursor.kind == clang.cindex.CursorKind.VAR_DECL:
#                 var_name = referenced_cursor.spelling
#                 if var_name in tu_item_dict:
#                     tu_item_dict[var_name]['flag'] = True
#
#         # 递归遍历子节点
#         for child in cursor.get_children():
#             visit(child)
#
#     visit(node)
#
#
# # def collect_and_mark_macro():
# #     """收集目标函数所有的macro"""
#
#
#
# def collect_and_mark_types(function_cursor, tu_item_dict, tu_type_dict):
#     """
#     收集目标函数中出现的所有类型，并将tu_item_dict中相应类型的flag置为True。
#
#     :param function_cursor: 目标函数的Cursor
#     :param tu_item_dict: 全局项目字典
#     :param tu_type_dict: 全局类型字典
#     """
#     types_used = set()  # 存储在函数中使用的类型
#
#     def types_used_update(cursor):
#         type_name = get_type_name(cursor.type.spelling)
#         types_used.add(type_name)
#
#
#
#
#
#     def traverse(node):
#         # 收集函数签名中的参数类型
#         if not is_from_standard_library(node):
#             if node.kind == clang.cindex.CursorKind.FUNCTION_DECL:
#                 for child in node.get_children():
#                     if child.kind == clang.cindex.CursorKind.PARM_DECL:
#                         types_used_update(child)
#
#             # 收集函数调用中的参数类型
#             elif node.kind == clang.cindex.CursorKind.CALL_EXPR:
#                 for arg in node.get_arguments():
#                     types_used_update(arg)
#
#             # 收集变量引用的类型（包括全局变量）
#             elif node.kind == clang.cindex.CursorKind.DECL_REF_EXPR:
#                 types_used_update(node)
#
#             # 收集局部变量声明中的类型
#             elif node.kind == clang.cindex.CursorKind.VAR_DECL:
#                 types_used_update(node)
#
#             # 收集结构体成员引用中的类型
#             elif node.kind == clang.cindex.CursorKind.MEMBER_REF_EXPR:
#                 types_used_update(node)
#
#         # 递归处理子节点
#         for child in node.get_children():
#             traverse(child)
#
#     # 遍历函数体，收集所有类型
#     traverse(function_cursor)
#
#
#     # 递归查找tu_type_dict中的相关类型
#     def update_related_types(type_name):
#         if type_name in tu_type_dict:
#             type_info = tu_type_dict[type_name]
#             for related_item in type_info.include_item_set:
#                 if related_item in tu_item_dict and not tu_item_dict[related_item]['flag']:
#                     tu_item_dict[related_item]['flag'] = True
#                     # 递归查找相关类型
#                     if related_item in tu_type_dict:
#                         update_related_types(related_item)
#
#     print(f'\ntypes_used:{types_used}\n')
#     # 更新tu_item_dict中的flag
#     for identifier in tu_item_dict:
#         if identifier.split('@')[0] in types_used and not tu_item_dict[identifier]['flag']:
#             tu_item_dict[identifier]['flag'] = True
#             update_related_types(identifier)
#
#
#
# def is_standard_library_function(callee_cursor):
#     """
#     判断被调用函数是否来自标准库。
#
#     :param callee_cursor: 被调用函数的 Cursor
#     :return: 如果是标准库函数，返回 True；否则返回 False
#     """
#     if not callee_cursor or not callee_cursor.location.file:
#         return False
#
#     # 获取函数定义所在的文件路径
#     file_path = callee_cursor.location.file.name.lower()
#
#     # 检查文件路径是否包含标准库头文件路径
#     standard_library_headers = [
#         'stdio.h', 'stdlib.h', 'string.h', 'math.h', 'time.h', 'errno.h',
#         'ctype.h', 'locale.h', 'setjmp.h', 'signal.h', 'stdarg.h', 'stddef.h',
#         'stdint.h', 'inttypes.h', 'iso646.h', 'limits.h', 'float.h', 'complex.h',
#         'fenv.h', 'tgmath.h', 'wchar.h', 'wctype.h', 'assert.h', 'stdalign.h',
#         'stdatomic.h', 'stdbool.h', 'stdnoreturn.h', 'threads.h', 'uchar.h'
#     ]
#
#     # 检查文件路径是否以常见的标准库路径开头
#     standard_library_paths = [
#         '/usr/include/', '/usr/local/include/',
#         '/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/'
#     ]
#
#     # 检查文件路径是否包含标准库头文件
#     if any(header in file_path for header in standard_library_headers):
#         return True
#
#     # 检查文件路径是否以标准库路径开头
#     if any(file_path.startswith(path) for path in standard_library_paths):
#         return True
#
#     return False
#
#
# # def analyze_return_stmts(function_code):
# #     """
# #     直接从函数源代码中查找所有return语句的位置
# #
# #     :param function_code: 函数的源代码字符串
# #     :return: 包含所有return语句范围的列表
# #     """
# #     ret_range_list = []
# #     lines = function_code.splitlines()
# #
# #     # 正则表达式匹配return语句，考虑前后可能有空格
# #     # 不匹配注释中的return
# #     pattern = r'^\s*return\s+.*?;|^\s*return\s*;'
# #
# #     for line_idx, line in enumerate(lines):
# #         # 跳过注释行
# #         if re.match(r'^\s*//', line) or re.match(r'^\s*/\*', line):
# #             continue
# #
# #         # 检查行中是否有注释，如果有，在注释前查找return
# #         comment_start = line.find('//')
# #         if comment_start != -1:
# #             line_to_check = line[:comment_start]
# #         else:
# #             line_to_check = line
# #
# #         # 查找return语句
# #         match = re.search(pattern, line_to_check)
# #         if match:
# #             start_col = match.start()
# #             end_col = match.end()
# #
# #             # 记录return语句的范围 [start_line, start_col, end_line, end_col]
# #             ret_range_list.append([line_idx, start_col, line_idx, end_col])
# #
# #     return ret_range_list
#
#
# def print_decl_stmt(function_cursor):
#     """打印所有的decl_stmt节点并输出相应的代码"""
#     function_start_line = function_cursor.extent.start.line
#
#     print("\n=== DECL_STMT 节点信息 ===\n")
#
#     # 使用迭代方法遍历所有节点
#     def traverse_iterative():
#         stack = [function_cursor]
#         visited = set()
#
#         while stack:
#             cursor = stack.pop()
#
#             # 避免重复处理同一个节点
#             cursor_id = str(cursor.hash)
#             if cursor_id in visited:
#                 continue
#             visited.add(cursor_id)
#
#             # 检查是否是声明语句
#             if cursor.kind == clang.cindex.CursorKind.VAR_DECL:
#                 try:
#                     # 获取节点范围
#
#                     range_info = record_content_range(cursor)
#
#                     # 获取源代码
#                     file_path = cursor.location.file.name
#                     with open(file_path, 'r') as f:
#                         file_content = f.read()
#
#                     code_snippet = record_range_content(file_content, range_info)
#
#                     # 打印信息
#                     print(f"位置: 第 {range_info[0]+1} 行, 第 {range_info[1]+1} 列 到 第 {range_info[2]+1} 行, 第 {range_info[3]+1} 列")
#                     print("代码片段:")
#                     print("-" * 40)
#                     print(code_snippet)
#                     print("-" * 40)
#
#                     # 打印子节点信息
#                     print("变量声明:")
#                     for child in cursor.get_children():
#                         if child.kind == clang.cindex.CursorKind.VAR_DECL:
#                             print(f"  - 名称: {child.spelling}")
#                             print(f"    类型: {child.type.spelling}")
#
#                             # 检查是否有初始化表达式
#                             init_expr = None
#                             for init_child in child.get_children():
#                                 init_expr = init_child
#                                 break
#
#                             if init_expr:
#                                 init_tokens = [token.spelling for token in init_expr.get_tokens()]
#                                 init_str = ' '.join(init_tokens)
#                                 print(f"    初始值: {init_str}")
#
#                     print("\n")
#                 except Exception as e:
#                     print(f"处理 DECL_STMT 时出错: {e}")
#
#             # 将子节点添加到栈中
#             for child in cursor.get_children():
#                 stack.append(child)
#
#     # 执行迭代遍历
#     traverse_iterative()
#
#     print("=== DECL_STMT 节点信息结束 ===\n")
#
#
# def parse_function(root_dir, file_path, function_name, tu, file_cache, tu_dict, tu_item_dict, tu_type_dict,
#                    function_info_dict):
#
#     unparsed_fun_set = set()
#
#     print(f'caller_name: {function_name}   file_path: {file_path}')
#     function_cursor = find_function_cursor(tu, function_name)
#
#     if(function_name == 'luaM_saferealloc_'):
#         print(function_name)
#     file_code = read_file_content(file_path, file_cache)
#
#     content_range = record_content_range(function_cursor)
#
#
#     # print(secondary_range)
#
#     function_code = record_range_content(file_code, content_range)
#
#     # print(caller_code)
#
#     relevant_header_set = collect_relevant_headers(function_cursor)  # 记录所有与该函数相关的非标准库头文件
#
#     collect_and_mark_types(function_cursor, tu_item_dict, tu_type_dict)  # 直接使用tu_item_dict更新类型标志
#
#     print(function_code)
#     print(file_path)
#     macro_expr_info_list = extract_function_macros(function_code, root_dir, tu_dict, tu_item_dict,
#                                                    unparsed_fun_set)  # 标记所有的函数中的宏并提取函数中所有含参宏
#     print(f'macro_expr_info_list:{macro_expr_info_list}')
#     callee_info_list = callees_info_init(root_dir, tu_dict, function_cursor, file_cache, tu_item_dict,
#                                          function_info_dict,
#                                          unparsed_fun_set)  # 创建callee的列表,记录他们的name,在原.c文件中的范围,其形参和caller实参的对应和sub_function_info_list
#
#     func_type = function_cursor.result_type.spelling  # 提取函数的类型
#
#     ret_range_list = []  # 分析return语句
#
#     # refine tu_item_dict
#     fun_item_dict = {}
#     print(f'\ntu_item_dict:{tu_item_dict}\n')
#     for identifier in tu_item_dict:
#         if tu_item_dict[identifier]['flag'] == True:
#             fun_item_dict[identifier] = tu_item_dict[identifier]['kind']
#
#
#     # 打印函数信息
#     print_function_info(fun_item_dict, relevant_header_set, content_range, function_code, callee_info_list, func_type, ret_range_list, macro_expr_info_list)
#
#     # print_decl_stmt(function_cursor)
#
#     return (relevant_header_set, content_range, function_code,
#             fun_item_dict, macro_expr_info_list, callee_info_list,
#             function_cursor, func_type, ret_range_list, unparsed_fun_set)
#
#
# def print_function_info(fun_item_dict, relevant_header_set, content_range, function_code, callee_info_list, func_type, ret_range_list, macro_expr_info_list):
#     """
#     打印函数信息，包括全局项目字典、相关头文件、函数代码、被调用信息、返回类型、返回语句范围和宏表达式信息。
#
#     :param fun_item_dict: 函数项目字典
#     :param relevant_header_set: 相关头文件集合
#     :param content_range: 函数的内容范围
#     :param function_code: 函数的源代码
#     :param callee_info_list: 被调用信息列表
#     :param func_type: 函数返回类型
#     :param ret_range_list: 返回语句范围列表
#     :param macro_expr_info_list: 函数中的宏表达式信息列表
#     """
#     print("=== 函数信息 ===")
#
#     # 打印函数项目字典
#     print("函数项目字典:")
#     for identifier, kind in fun_item_dict.items():
#         print(f"  - {kind.capitalize()}: {identifier}")
#
#     # 打印相关头文件
#     print("\n相关头文件:")
#     for header in relevant_header_set:
#         print(f"  - {header}")
#
#     # 打印内容范围
#     print(f"\n内容范围: {content_range}")
#
#     # 打印函数代码
#     print("\n函数源代码:")
#     print(function_code)
#
#     # 打印返回类型
#     print(f"\n返回类型: {func_type}")
#
#     # 打印返回语句范围
#     print("\n返回语句范围:")
#     for ret_range in ret_range_list:
#         print(f"  - 行: {ret_range[0]}, 列: {ret_range[1]} 到 行: {ret_range[2]}, 列: {ret_range[3]}, 代码:{record_range_content(function_code, ret_range)}")
#
#     # 打印被调用信息
#     print("\n被调用信息:")
#     for callee in callee_info_list:
#         print(f"  - 被调用函数: {callee.name}, 文件: {callee.file_path}, 范围: {callee.content_range}, 代码: {record_range_content(function_code, callee.content_range)}")
#         for param in callee.var_mapping:
#             print(f"    - 形参: {param}, 实参: {callee.var_mapping[param]['arg']}")
#         for sub_func in callee.sub_function_info_list:
#             print(f"    - 子函数名称: {sub_func.name}, 参数映射: {sub_func.var_mapping}")
#     print("\n函数内含参宏信息:")
#     for fun_macro_expr in macro_expr_info_list:
#         print(f"    - 被调用含参宏: {fun_macro_expr.name}, 代码: {fun_macro_expr.body}, 范围:{fun_macro_expr.content_range}")
#         for sub_function_info in fun_macro_expr.sub_function_info_list:
#             print(f"  - 子函数名称: {sub_function_info.name}, 原始范围: {sub_function_info.content_range}, 代码: {record_range_content(function_code, sub_function_info.content_range)}")
#
#
#
# if __name__ == "__main__":
#
#     # 缓存已读取的文件内容
#     # file_path = '../Input/SAMCode_V1.01/g4eapp.c'
#     # root_dir = '../Input/SAMCode_V1.01'
#     # function_name = 'DSSDataGet'
#     # function_name = 'GyroStateGet'
#
#
#     # file_path = '../Input/test16/test.c'
#     # root_dir = '../Input/test16'
#     # function_name = 'main'
#     # bc_file_name = 'myproject'
#
#
#     # file_path = '../Input/test16/test.c'
#     # root_dir = '../Input/test16'
#     # function_name = 'main'
#     # bc_file_name = 'myproject'
#
#     # file_path = '../Input/lua/lgc.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'sweeplist'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#     # file_path = '../Input/lua/lgc.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'freeobj'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#
#     # file_path = '../Input/lua/lmem.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'luaM_saferealloc_'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#     #
#     file_path = '../Input/lua/ldo.c'
#     root_dir = '../Input/lua'
#     function_name = 'luaD_seterrorobj'
#     bc_file_name = 'lua'
#
#
#
#     tu_dict = {}  # tu缓存
#     file_cache = {}         #文件代码缓存
#     function_info_dict = {}
#     tu = create_tu(file_path, tu_dict)
#     global_type_dict = {}
#     global_macro_dict = {}
#     global_var_dict = {}
#
#
#     # 分析文件中的枚举类型及其使用情况
#     tu_type_dict, tu_macro_dict, tu_var_dict, tu_item_dict = parse_file(root_dir, tu, file_cache, global_type_dict, global_macro_dict, global_var_dict)
#
#
#
#
#     (relevant_header_set, content_range, function_code,
#      fun_item_dict, macro_expr_info_list, callee_info_list,
#      function_cursor, func_type, ret_range_list, unparsed_fun_set) \
#         = parse_function(root_dir, file_path, function_name, tu, file_cache,
#                          tu_dict, tu_item_dict, tu_type_dict,function_info_dict)
#
#
