from utils import remove_static_keyword
from parse_function import *
from main_class import *

import os
from typing import Dict, Any, List, Set




# ==============================================================================
# 核心逻辑：DFS 收集依赖项
# ==============================================================================

def collect_dependencies_dfs(
        ip_function_name: str,
        function_info_dict: Dict[str, FunctionInfo]
) -> (List[str], List[str], List[str]):
    """
    使用深度优先搜索 (DFS)，自底向上地收集所有依赖项和函数调用。
    这精确地复现了您提供的 dfs_collect_items 逻辑。

    Returns:
        (ordered_types, ordered_vars, all_function_names)
    """
    ordered_types: List[str] = []
    ordered_vars: List[str] = []
    all_function_names: List[str] = []

    # 使用集合来快速检查是否已添加，以保持列表的唯一性
    seen_types = set()
    seen_vars = set()
    seen_funcs = set()

    # 递归的 DFS 辅助函数
    def dfs_visitor(func_name: str):
        # 如果已经访问过此函数节点，则返回，防止无限循环
        if func_name in seen_funcs:
            return

        # 确保函数在我们的分析结果中
        if func_name not in function_info_dict:
            # 这是一个外部函数，只记录名字，没有内部依赖
            if func_name not in seen_funcs:
                all_function_names.append(func_name)
                seen_funcs.add(func_name)
            return

        # 先递归访问所有子节点 (callee)
        info = function_info_dict[func_name]
        for callee_name in info.callee_names:
            dfs_visitor(callee_name)

        # 后序位置：在访问完所有子节点后，处理当前节点

        # 1. 收集当前函数的依赖项 (类型和变量)
        for item_name, kind in info.fun_item_dict.items():
            if kind == 'type' and item_name not in seen_types:
                ordered_types.append(item_name)
                seen_types.add(item_name)
            elif kind == 'variable' and item_name not in seen_vars:
                ordered_vars.append(item_name)
                seen_vars.add(item_name)

        # 2. 将当前函数名加入总列表
        if func_name not in seen_funcs:
            all_function_names.append(func_name)
            seen_funcs.add(func_name)

    # 从入口函数开始 DFS
    dfs_visitor(ip_function_name)

    return ordered_types, ordered_vars, all_function_names


# ==============================================================================
# 文件生成器
# ==============================================================================




def generate_h_file(
        ip_name: str,
        ordered_types: List[str],
        ordered_vars: List[str],
        all_function_names: List[str],
        global_type_dict: Dict[str, TypeInfo],
        global_var_dict: Dict[str, str],
        global_func_dict: Dict[str, str]
) -> str:
    """根据收集到的有序依赖项，生成 .h 文件的内容。"""

    # 1. 提取类型定义代码
    type_defs = []
    for name in ordered_types:
        if name in global_type_dict:
            code = global_type_dict[name].def_code
            code = remove_static_keyword(code)
            type_defs.append(code)

    # 2. 提取全局变量 (根据新要求，不再转换为 extern)
    var_defs = []  # 变量名从 var_decls 改为 var_defs 以反映其为定义
    for name in ordered_vars:
        if name in global_var_dict:
            # 获取原始定义代码
            code = global_var_dict[name]

            # 仅移除 static 关键字，保留包括初始化在内的所有其他部分
            code = remove_static_keyword(code)

            var_defs.append(code)

    # 3. 提取函数原型
    func_decls = []
    for func_name in sorted(all_function_names):
        if func_name in global_func_dict:
            code = global_func_dict[func_name]
            code = remove_static_keyword(code)

            body_start_pos = code.find('{')
            if body_start_pos != -1:
                prototype = code[:body_start_pos].strip() + ';'
                func_decls.append(prototype)

    # 4. 拼接文件内容
    header_guard = f"{ip_name.upper()}_H"
    content = [
        f"#ifndef {header_guard}",
        f"#define {header_guard}\n",
        "#include <stdio.h> // 示例: 添加通用头文件\n",
        "#include \"common.h\"\n",
        "/* --- 类型定义 --- */",
        "\n".join(type_defs) + "\n" if type_defs else "",
        "/* --- 全局变量定义 --- */",  # 标题更新
        "\n".join(var_defs) + "\n" if var_defs else "",
        "/* --- 函数原型 --- */",
        "\n".join(func_decls) + "\n" if func_decls else "",
        f"#endif // {header_guard}"
    ]
    return "\n".join(content)


def generate_c_file(
        ip_name: str,
        all_function_names: List[str],
        function_info_dict: Dict[str, FunctionInfo]
) -> str:
    """生成 .c 文件的内容。"""

    header_include = f'#include "{ip_name}.h"'

    # 提取所有函数的实现代码，按照 DFS 后序遍历得到的顺序
    implementations = []
    for func_name in all_function_names:
        if func_name in function_info_dict:
            code = remove_static_keyword(function_info_dict[func_name].code)
            implementations.append(code)

    content = [
        header_include,
        "\n// =======================================================",
        "// 函数实现",
        "// =======================================================\n",
        "\n\n".join(implementations)
    ]
    return "\n".join(content)


def parse_function_params(func_name: str, func_code: str) -> List[Dict[str, str]]:
    """
    简单的 C 语言函数参数解析器。
    从函数源码中提取参数列表，返回 [{'decl': 'int a', 'name': 'a'}, ...]
    """
    if not func_code:
        return []

    # 1. 定位参数列表括号 ()
    # 查找 "func_name ... (" 模式
    # 注意：这里假设代码格式相对标准
    pattern = re.compile(f"{re.escape(func_name)}\\s*\\(([^)]*)\\)")
    match = pattern.search(func_code)

    if not match:
        return []

    params_str = match.group(1).strip()

    if not params_str or params_str == "void":
        return []

    # 2. 分割参数
    # 简单按逗号分割（暂不处理复杂的函数指针参数中包含逗号的情况）
    raw_params = [p.strip() for p in params_str.split(',')]

    parsed_params = []
    for p in raw_params:
        # 3. 提取变量名
        # 假设变量名是参数字符串中最后一个标识符（忽略数组的 []）
        # 匹配：最后一个单词，后面可能跟随着 []，且位于字符串结尾
        # 例如: "int *ptr" -> ptr, "char arr[]" -> arr, "const int x" -> x
        name_match = re.search(r"([a-zA-Z_][a-zA-Z0-9_]*)(?:\s*\[.*\])?$", p)

        if name_match:
            name = name_match.group(1)
            parsed_params.append({
                'decl': p,  # 完整声明，如 "int *ptr"
                'name': name  # 变量名，如 "ptr"
            })

    return parsed_params




def generate_ip_package(
        ip_function_name: str,
        function_info_dict: Dict[str, FunctionInfo],
        global_type_dict: Dict[str, Any],
        global_var_dict: Dict[str, Any],
        global_func_dict: Dict[str, Any],
        output_dir: str
):
    """
    为单个入口函数生成 IPXX.c 和 IPXX.h 文件的主函数。
    """


    print(f"现在的global_var_dict为'{global_var_dict}'")
    ip_name = f"IP_{ip_function_name}"
    print(f"\n--- 开始为入口函数 '{ip_function_name}' 生成 IP 核 '{ip_name}' ---")

    # 步骤 1: 使用 DFS 收集所有有序的依赖项和函数
    ordered_types, ordered_vars, all_function_names = collect_dependencies_dfs(
        ip_function_name, function_info_dict
    )

    print(f"  - 依赖的函数 ({len(all_function_names)}): {', '.join(all_function_names)}")
    print(f"  - 依赖的类型 ({len(ordered_types)}): {', '.join(ordered_types)}")
    print(f"  - 依赖的变量 ({len(ordered_vars)}): {', '.join(ordered_vars)}")

    # 步骤 2: 生成 .h 文件内容
    h_file_content = generate_h_file(
        ip_name, ordered_types, ordered_vars, all_function_names,
        global_type_dict, global_var_dict, global_func_dict
    )

    # 步骤 3: 生成 .c 文件内容
    c_file_content = generate_c_file(
        ip_name, all_function_names, function_info_dict
    )


    # 步骤 4: 写入文件
    os.makedirs(output_dir, exist_ok=True)
    h_file_path = os.path.join(output_dir, f"{ip_name}.h")
    c_file_path = os.path.join(output_dir, f"{ip_name}.c")

    try:
        with open(h_file_path, "w", encoding="utf-8") as f:
            f.write(h_file_content)
        print(f"  - 成功生成头文件: {h_file_path}")

        with open(c_file_path, "w", encoding="utf-8") as f:
            f.write(c_file_content)
        print(f"  - 成功生成源文件: {c_file_path}")


    except IOError as e:
        print(f"  - 错误: 写入文件失败。原因: {e}")

    print(f"--- IP 核 '{ip_name}' 生成完毕 ---")



# def generate_h_file(ip_function_name, all_function_names, function_info_dict, tu_type_dict, tu_var_dict, tu_func_dict):
#     ordered_types, ordered_vars, visited_funcs = [], [], set()
#
#     def dfs_collect_items(func_name):
#         if func_name in visited_funcs: return
#         visited_funcs.add(func_name)
#         info = function_info_dict[func_name]
#         for callee in info.callee_names:
#             if callee in function_info_dict: dfs_collect_items(callee)
#         for item_name, kind in info.fun_item_dict.items():
#             if kind == 'type' and item_name not in ordered_types:
#                 ordered_types.append(item_name)
#             elif kind == 'variable' and item_name not in ordered_vars:
#                 ordered_vars.append(item_name)
#
#     dfs_collect_items(ip_function_name)
#     type_defs = [tu_type_dict[name].def_code for name in ordered_types if name in tu_type_dict]
#     var_decls = [f"extern {tu_var_dict[name]['type']} {name};" for name in ordered_vars if name in tu_var_dict]
#     func_decls = []
#     for func_name in sorted(all_function_names):
#         if func_name in tu_func_dict:
#             cursor = tu_func_dict[func_name]['cursor']
#             params = [param.type.spelling + " " + param.spelling for param in cursor.get_arguments()]
#             func_decls.append(f"{cursor.result_type.spelling} {func_name}({', '.join(params) if params else 'void'});")
#     header_guard = f"IP_{ip_function_name.upper()}_H"
#     content = [f"#ifndef {header_guard}", f"#define {header_guard}\n", "#include <stdio.h>\n",
#                "/* --- 类型定义 --- */", "\n".join(type_defs) + "\n", "/* --- 全局变量声明 --- */",
#                "\n".join(var_decls) + "\n", "/* --- 函数原型 --- */", "\n".join(func_decls) + "\n",
#                f"#endif // {header_guard}"]
#     return "\n".join(content)
#
#
# def generate_c_file(ip_function_name, all_function_names, function_info_dict):
#     code_snippets = [function_info_dict[ip_function_name].code]
#     other_functions = sorted([name for name in all_function_names if name != ip_function_name])
#     for func_name in other_functions:
#         if func_name in function_info_dict.keys():
#          code_snippets.append(function_info_dict[func_name].code)
#     return f'#include "IP{ip_function_name}.h"\n\n' + "\n\n".join(code_snippets)
#
#
# def generate_output_files(ip_function_name, function_info_dict, tu_type_dict, tu_var_dict, tu_func_dict,
#                           output_dir="output"):
#     """(已修改) 为单个指定的IP函数生成 .c 和 .h 文件。"""
#     if not os.path.exists(output_dir): os.makedirs(output_dir)
#
#     if ip_function_name not in function_info_dict:
#         print(f"错误: IP函数 '{ip_function_name}' 未在分析结果中找到，无法生成文件。")
#         return
#
#     print(f"\n--- 正在为 IP 函数 '{ip_function_name}' 生成文件 ---")
#
#     q, all_funcs = [ip_function_name], set()
#     while q:
#         curr = q.pop(0)
#         if curr in all_funcs: continue
#         all_funcs.add(curr)
#         if curr in function_info_dict:
#             for callee in function_info_dict[curr].callee_names: q.append(callee)
#
#     h_content = generate_h_file(ip_function_name, all_funcs, function_info_dict, tu_type_dict, tu_var_dict,
#                                 tu_func_dict)
#     h_path = os.path.join(output_dir, f"IP{ip_function_name}.h")
#     with open(h_path, "w", encoding="utf-8") as f:
#         f.write(h_content)
#     print(f"成功生成头文件: {h_path}")
#
#     c_content = generate_c_file(ip_function_name, all_funcs, function_info_dict)
#     c_path = os.path.join(output_dir, f"IP{ip_function_name}.c")
#     with open(c_path, "w", encoding="utf-8") as f:
#         f.write(c_content)
#     print(f"成功生成源文件: {c_path}")



if __name__ == '__main__':
    main()


#
#
# def find_function_header_range(code):
#     """
#     查找指定函数实现部分的头在源代码中的位置。
#
#     :param code: 提取的函数源代码字符串
#     :return: 包含起始行、起始列、结束行、结束列的列表 [start_line, start_column, end_line, end_column]，基于0开始计数
#     """
#     # 函数的起始位置总是code的最开头，因此起始行列为0, 0
#     start_line = 0
#     start_column = 0
#
#     # 找到第一个出现的 '{' 的位置
#
#     brace_pos = code.find('{')
#
#     if brace_pos == -1:
#         raise ValueError("函数体没有找到起始括号 '{'")
#
#     # 计算结束位置的实际行列号
#     lines_before_brace = code.count('\n', 0, brace_pos)  # 计算行数
#     end_line = lines_before_brace
#
#     if '\n' in code[:brace_pos]:
#         last_newline_pos = code.rfind('\n', 0, brace_pos)
#         end_column = brace_pos - (last_newline_pos + 1)  # 列数是从上一个换行符之后开始计算，基于0开始
#     else:
#         end_column = brace_pos  # 如果没有换行符，那么就是从第0列开始计算
#
#     # # 结束位置是 '{' 左边一个单位的位置
#     # end_column -= 1
#
#     return [start_line, start_column, end_line, end_column]
#
#
# def var_dict_update(function_info):
#     """由于修改了原函数的返回值,function_info的fun_var_dict和IP_var_dict中的作为返回值的变量,需要做一定的修改"""
#
#     # 从return语句中提取变量名
#     ret_vars = set()  # 使用集合存储所有返回的变量名
#     for ret_range in function_info.ret_range_list:
#         # 获取return语句的内容
#         content = record_range_content(function_info.code, ret_range)
#         # 去掉return关键字并清理空白
#         expr = content.replace('return', '').strip()
#         # 如果是单个变量（不包含运算符和函数调用）
#         if re.match(r'^[*&]*[a-zA-Z_][a-zA-Z0-9_]*$', expr):
#             # 去除指针和引用符号
#             var_name = re.sub(r'^[*&]+', '', expr)
#             ret_vars.add(var_name)
#
#     # 从IP_var_dict中删除这些变量
#     for var in ret_vars:
#         for section in ['input', 'output', 'stateVar', 'argVar']:
#             if var in function_info.IP_var_dict[section]:
#                 del function_info.IP_var_dict[section][var]
#
#     # 从fun_var_dict中删除这些变量
#     for var in ret_vars:
#         if var in function_info.fun_var_dict:
#             del function_info.fun_var_dict[var]
#
#     # 添加ret变量到字典中
#     ret_type = function_info.func_type
#     #当函数是非void函数式,才加入ret变量
#     if not ret_type == 'void':
#         if not "*" in ret_type:
#             ret_type = ret_type + "*"
#
#         # 添加到IP_var_dict的output部分
#         function_info.IP_var_dict['output']['ret'] = ret_type
#
#         # 添加到fun_var_dict
#         function_info.fun_var_dict['ret'] = ret_type
#
#
# def find_var_pos(source_code, fun_var_dict):
#     """
#     找到所有在 fun_var_dict 中出现的变量的位置。
#     会包含变量名前的*和&符号，以及类型转换。
#     位置是相对于函数源代码的开始位置。
#
#     :param source_code: 函数源代码字符串
#     :param fun_var_dict: 需要修改的变量字典 (key 是变量名)
#     :return: 匹配结果列表 [([开始行, 开始列, 结束行, 结束列], "pIp -> ")...]
#     """
#     result = []
#     lines = source_code.splitlines()  # 按行分割源代码
#
#     # 构建正则表达式模式，匹配所有 fun_var_dict 中的变量名及其前面的修饰符
#     # 匹配:
#     # 1. 可选的类型转换 ((type*))
#     # 2. 可选的指针/引用操作符 (*&)
#     # 3. 变量名
#     pattern = r'(?:\([^)]+\)\s*)?[*&]*\b(' + '|'.join(re.escape(var) for var in fun_var_dict.keys()) + r')\b'
#
#     # 跳过函数声明部分
#     start_line = 0
#     for i, line in enumerate(lines):
#         if '{' in line:
#             start_line = i + 1
#             break
#
#     # 遍历每一行，查找变量名
#     for line_index, line in enumerate(lines[start_line:], start=start_line):
#         # 跳过注释行
#         if line.strip().startswith('//') or line.strip().startswith('/*'):
#             continue
#
#         # 处理行内注释
#         code_line = line
#         comment_start = line.find('//')
#         if comment_start != -1:
#             code_line = line[:comment_start]
#
#         # 查找所有匹配
#         for match in re.finditer(pattern, code_line):
#             var_start = match.start()  # 包含修饰符的起始位置
#             var_end = match.end()  # 变量结束位置
#
#             # 检查是否在字符串中
#             in_string = False
#             for i, char in enumerate(code_line[:var_start]):
#                 if char == '"' and (i == 0 or code_line[i-1] != '\\'):
#                     in_string = not in_string
#             if in_string:
#                 continue
#
#             # 记录变量位置和替换标记
#             result.append(
#                 ([
#                     line_index,  # 开始行（相对于函数开始的位置）
#                     var_start,   # 开始列（包含修饰符）
#                     line_index,  # 结束行
#                     var_start    # 结束列（插入点是变量开始的地方）
#                 ], "pIp -> ")
#             )
#
#     # 按行号和列号排序结果
#     result.sort(key=lambda x: (x[0][0], x[0][1]))
#     return result
#
#
# def record_modify_place(function_info_dict, function_name):
#     """将所有在原函数中需要修改的地方和将最后修改为的代码同时记录在字典中(行数由小到大记录)"""
#     modifications = [] #用于存储多个范围及其对应的替换内容
#     function_info = function_info_dict[function_name]
#     fun_var_dict = function_info.fun_var_dict
#
#     #需要先对function_info的var_dict做处理
#     var_dict_update(function_info)
#
#     function_cursor = function_info.function_cursor
#     function_start_line = function_cursor.location.line
#
#     # 处理源代码的header:
#     header_range = find_function_header_range(function_info.code)
#     replace_content = f'void {function_name}Fun(void *p) \n'
#     modifications.append((header_range, replace_content))
#
#     #处理源代码的IP化的callee:
#     print("开始处理IP化的callee")
#     node_item_map = get_callee_context(function_info.code, function_info.callee_info_list, function_info.macro_expr_info_list)
#     new_modifications = record_modified_range_and_content(function_name, function_info_dict, node_item_map, fun_var_dict)
#     modifications.extend(new_modifications)
#
#     # 处理return语句
#     print("开始处理return语句")
#     modifications.extend(record_ret_range_and_content(function_info))
#
#     #处理IP函数以外需要加pIp ->部分:
#     print("开始处理'pIp ->'")
#     modifications.extend(record_IP_var_pos(function_info, modifications))
#
#
#     return modifications
#
#
# def apply_modifications(code, modifications):
#     """
#     根据 modifications 列表对代码进行修改。
#
#     :param code: 原始代码字符串
#     :param modifications: 修改列表，形如 [([开始行, 开始列, 结束行, 结束列], 替换内容), ...]
#     :return: 修改后的代码字符串
#     """
#     # 如果没有修改，直接返回原代码
#     if not modifications:
#         return code
#
#     # 将代码按行分割
#     lines = code.splitlines()
#
#     # 第一步：按照结束位置从后往前排序
#     modifications.sort(key=lambda x: (x[0][2], x[0][3]), reverse=True)
#     print("modifications", modifications)
#     # 第二步：合并相邻的修改
#     merged_modifications = []
#     i = 0
#     while i < len(modifications):
#         current_mod = modifications[i]
#         current_range, current_content = current_mod
#
#         # 查找是否有相邻的修改
#         adjacent_mod = None
#         for j in range(i + 1, len(modifications)):
#             next_range, next_content = modifications[j]
#
#             # 检查是否相邻（结束位置和起始位置相同）
#             if (current_range[0] == next_range[2] and current_range[1] == next_range[3]) or \
#                (current_range[2] == next_range[0] and current_range[3] == next_range[1]):
#                 adjacent_mod = modifications[j]
#                 break
#
#         if adjacent_mod:
#             # 合并相邻的修改
#             adj_range, adj_content = adjacent_mod
#
#             # 确定合并后的范围
#             if current_range[0] < adj_range[0] or (current_range[0] == adj_range[0] and current_range[1] < adj_range[1]):
#                 merged_range = (current_range[0], current_range[1], adj_range[2], adj_range[3])
#                 merged_content = current_content + adj_content
#             else:
#                 merged_range = (adj_range[0], adj_range[1], current_range[2], current_range[3])
#                 merged_content = adj_content + current_content
#
#             merged_modifications.append((merged_range, merged_content))
#
#             # 从原列表中移除已合并的修改
#             modifications.pop(j)
#             modifications.pop(i)
#
#             # 将合并后的修改添加回原列表，以便继续检查是否有其他可合并的修改
#             modifications.insert(i, (merged_range, merged_content))
#         else:
#             # 如果没有相邻的修改，添加到结果列表并继续
#             merged_modifications.append(current_mod)
#             i += 1
#
#     # 第三步：删除被包含在其他修改中的修改
#     filtered_modifications = []
#     for i, (pos1, content1) in enumerate(modifications):
#         is_contained = False
#         for j, (pos2, content2) in enumerate(modifications):
#             if i != j:  # 不与自身比较
#                 # 检查pos1是否被pos2包含
#                 if (pos2[0] < pos1[0] or (pos2[0] == pos1[0] and pos2[1] <= pos1[1])) and \
#                    (pos2[2] > pos1[2] or (pos2[2] == pos1[2] and pos2[3] >= pos1[3])):
#                     is_contained = True
#                     break
#
#         if not is_contained:
#             filtered_modifications.append((pos1, content1))
#
#     # 第四步：应用修改
#     for pos, replacement in filtered_modifications:
#         start_row, start_col, end_row, end_col = pos
#
#         # 检查是否是点插入（起始位置和结束位置相同）
#         is_point_insertion = (start_row == end_row and start_col == end_col)
#
#         # 处理单行修改
#         if start_row == end_row:
#             line = lines[start_row]
#
#             if is_point_insertion:
#                 # 点插入：默认插入到左边，除非是 '}'
#                 if replacement == '}':
#                     # 插入到右边
#                     new_line = line[:start_col + 1] + replacement + line[start_col + 1:]
#                 else:
#                     # 插入到左边
#                     new_line = line[:start_col] + replacement + line[start_col:]
#             else:
#                 # 普通替换
#                 new_line = line[:start_col] + replacement
#                 if end_col < len(line):
#                     new_line += line[end_col:]
#
#             lines[start_row] = new_line
#         else:
#             # 多行替换
#             # 处理第一行
#             lines[start_row] = lines[start_row][:start_col] + replacement.split('\n')[0]
#
#             # 如果替换内容有多行，处理中间行
#             if '\n' in replacement:
#                 replacement_lines = replacement.split('\n')
#
#                 # 插入新行
#                 for i, repl_line in enumerate(replacement_lines[1:], 1):
#                     if start_row + i < len(lines):
#                         # 替换现有行
#                         if i == len(replacement_lines) - 1:  # 最后一行
#                             if end_col < len(lines[end_row]):
#                                 lines[start_row + i] = repl_line + lines[end_row][end_col:]
#                             else:
#                                 lines[start_row + i] = repl_line
#                         else:
#                             lines[start_row + i] = repl_line
#                     else:
#                         # 添加新行
#                         lines.append(repl_line)
#
#                 # 删除原来的多余行
#                 if start_row + len(replacement_lines) <= end_row:
#                     del lines[start_row + len(replacement_lines):end_row + 1]
#             else:
#                 # 如果替换内容只有一行，删除原来的多余行
#                 if start_row + 1 <= end_row:
#                     del lines[start_row + 1:end_row + 1]
#
#     # 合并修改后的代码
#     return "\n".join(lines)
#
# def create_include_IP_headers(function_info: FunctionInfo):
#
#     include_IP_list = []
#     callee_info_list = function_info.callee_info_list
#     if callee_info_list:
#         for callee_info in callee_info_list:
#             if f'#include "{callee_info.name}.h"' not in include_IP_list:
#                 include_IP_list.append(f'#include "{callee_info.name}.h"')
#
#     return '\n'.join(include_IP_list) + '\n\n'
#
# def create_IP_item(function_info: FunctionInfo, global_type_dict, global_macro_dict, item_count_dict):
#     """记录所有该IP非callee相关的类型和宏定义,并根据item_count_dict判断是否添加编译条件"""
#
#     fun_item_dict = function_info.fun_item_dict
#     callee_item_set = function_info.callee_item_set
#     item_code_list = []
#     for item_name in fun_item_dict:
#         #
#         # #当该item不属于callee且不是全局变量时
#         # if item_name not in callee_item_set and not fun_item_dict[item_name] == 'global':
#         #
#         #     #item是宏是
#         #     if fun_item_dict[item_name] == 'macro':
#         #         item_code = f"#define {item_name.split('@')[0]} {global_macro_dict[item_name].def_code}"
#         #     #item是type时
#         #     else:
#         #         item_code = global_type_dict[item_name].def_code
#         #     #当该item未被其他函数使用时
#         #     if item_count_dict[item_name] == 1:
#         #         item_code_list.append(item_code)
#         #     #否则有并行使用的函数,需要添加编译条件
#         #     else:
#         #         item_code_list.append(f'#ifndef _{item_name.upper().split("@")[0]}_\n'
#         #                               f'#define _{item_name.upper().split("@")[0]}_\n'
#         #                               f'\t{item_code.replace('\n','\n\t')}\n'
#         #                               f'#endif\n')
#         if not fun_item_dict[item_name] == 'global':
#             #item是宏是
#             if fun_item_dict[item_name] == 'macro':
#                 item_code = f"#define {item_name.split('@')[0]} {global_macro_dict[item_name].def_code}"
#             #item是type时
#             else:
#                 item_code = global_type_dict[item_name].def_code
#             item_code_list.append(f'#ifndef _{item_name.split("@")[0]}_\n'
#                                           f'#define _{item_name.split("@")[0]}_\n'
#                                           # python3.11不支持"\n"，故不再追求缩进
#                                           # f'\t{item_code.replace("\n",'\n\t')}\n'
#                                             f'\t{item_code}\n'
#                                           f'#endif\n')
#
#     fun_item_code = '\n'.join(item_code_list)
#     return fun_item_code
#
# def create_IP_struct(function_name, IP_var_dict, function_info):
#
#     #由于 IP_var_dict的type会有type[]表示数组,需要对这类进行修改
#     new_IP_var_dict = {'input': {},'output': {},'stateVar': {},'argVar': {}}
#     for var_type in ['input', 'output', 'stateVar', 'argVar']:
#         for key in IP_var_dict[var_type]:
#             if '[' in IP_var_dict[var_type][key]:
#                 type_name = IP_var_dict[var_type][key].split('[')[0]
#                 arr_sign = '[' + '['.join(IP_var_dict[var_type][key].split('[')[1:])
#                 new_IP_var_dict[var_type][f'{key}{arr_sign}'] = type_name
#             else:
#                 new_IP_var_dict[var_type][key] = IP_var_dict[var_type][key]
#     # new_IP_var_dict = {k: v for k, v in dict(new_IP_var_dict).items() if k is not None}
#     # print('打印new_IP_var_dict')
#     # print(new_IP_var_dict)
#
#     out_in_put = {}
#     for key in new_IP_var_dict['input']:
#         if key in new_IP_var_dict['output'] and new_IP_var_dict['input'][key] == new_IP_var_dict['output'][key]:
#             out_in_put[key] = new_IP_var_dict['output'][key]
#             # del new_IP_var_dict['output'][key], new_IP_var_dict['input'][key]
#     IP_struct = []
#     IP_struct.append(f'void {function_name}Fun(void *p);\n\n'
#                      f'typedef struct __{function_name}\n{{\n'
#                      f'\t/* Functional Interface */\n\tFun\t\t\tfun;\n'
#                      f'\t/* Input Variables */')
#     for key in new_IP_var_dict['input']:
#         if key not in out_in_put:
#             IP_struct.append(f'\t{new_IP_var_dict["input"][key]}\t\t\t{key};')
#
#     #在输出端口,输入输出端口,状态变量中,可能会包含返回值,我们需要将这些返回值全部转换为指针形式
#     def trans_to_point(var_dict, ret_dict):
#         for var in var_dict:
#             if var in ret_dict:
#                 if not ret_dict[var]:
#                     var_dict[var] = var_dict[var] + '*'
#         return var_dict
#
#     new_IP_var_dict["output"] = trans_to_point(new_IP_var_dict["output"], function_info.ret_range_list)
#     out_in_put = trans_to_point(out_in_put, function_info.ret_range_list)
#     new_IP_var_dict["stateVar"] = trans_to_point(new_IP_var_dict["stateVar"], function_info.ret_range_list)
#
#     IP_struct.append('\t/* Output Variables */')
#     for key in new_IP_var_dict['output']:
#         if key not in out_in_put:
#             IP_struct.append(f'\t{new_IP_var_dict["output"][key]}\t\t\t{key};')
#
#     IP_struct.append('\t/* In&Output Variables */')
#     for key in out_in_put:
#         IP_struct.append(f'\t{out_in_put[key]}\t\t\t{key};')
#
#     IP_struct.append('\t/* Statement Variables*/')
#     for key in new_IP_var_dict['stateVar']:
#         IP_struct.append(f'\t{new_IP_var_dict["stateVar"][key]}\t\t\t{key};')
#
#     IP_struct.append('\t/* Argument Variables */')
#     for key in new_IP_var_dict['argVar']:
#         IP_struct.append(f'\t{new_IP_var_dict["argVar"][key]}\t\t\t{key};')
#
#     IP_struct.append(f'}} {function_name};')
#
#     return '\n'.join(IP_struct)
#
#
# def write_IP_to_h(function_name, IP_struct, IP_item_code, include_IP_headers):
#     """
#
#     """
#
#     # 确保输出目录存在
#     output_dir = "../Output"
#     if not os.path.exists(output_dir):
#         os.makedirs(output_dir)
#
#     # 构建文件路径
#     file_path = f"../Output/{function_name}.h"
#     with open(file_path, 'w') as file:
#
#         file.write(f'#if !defined(__{function_name.upper()}_H__)\n'
#                    f'#define __{function_name.upper()}_H__\n\n')
#
#         file.write('#include "common.h"\n')  # 公共组件
#         file.write(include_IP_headers)  #相关IP头文件
#         # 写入非callee相关item
#         file.write(f'{IP_item_code}\n')
#         # 写入创建的函数参数结构体
#         file.write(f'\n{IP_struct}\n')
#         #写入IP函数声明
#         # file.write(f'void {function_name}Fun(void *p);\n\n')
#
#         file.write(f'\n#endif // __{function_name.upper()}_H__')
#
#     print(f"Successfully wrote {file_path}")
#
#
# def insert_pIp_declaration(code, function_name, function_info):
#     """
#     在函数体 { 的下一行插入 pIp 声明语句，并删除所有 return 语句。
#
#     :param code: 原始代码字符串
#     :param function_name: 函数名称
#     :return: 修改后的代码字符串
#     """
#
#     # 将代码按行分割
#     lines = code.splitlines()
#
#     # 查找函数体开始位置（即 '{' 所在行）
#     start_brace_index = None
#     for i, line in enumerate(lines):
#         if "{" in line.strip() and not line.strip().startswith("//"):
#             # 找到函数体开始的 '{'
#             start_brace_index = i
#             break
#     if start_brace_index is None:
#         raise ValueError("无法找到函数体开始的 '{'")
#
#     # 构造插入的声明语句
#     declaration = f"    {function_name} *pIp = ({function_name}*)p;"
#
#     # 插入声明语句并在删除 return 语句后重新构建代码
#     modified_lines = []
#     inserted_declaration = False
#     for i, line in enumerate(lines):
#         # 删除 return 语句
#         # if "return" in line.strip() and line.strip().endswith(";"):
#         #     for key in function_info.ret_range_list:
#         #         if function_info.ret_range_list[key]:
#         #             new_line = line.replace("return", f'{key} =&')
#         #         else:
#         #             new_line = line.replace("return", f'{key} =')
#         #     continue
#
#         # 插入 pIp 声明语句
#         if i == start_brace_index + 1 and not inserted_declaration:
#             modified_lines.append(declaration)
#             inserted_declaration = True
#
#         modified_lines.append(line)
#
#     # 合并修改后的代码
#     return "\n".join(modified_lines)
#
#
# def create_c_file(code, function_name):
#     # 删除注释
#     # cleaned_code = remove_comments(code)
#
#     # 构建文件路径
#     file_path = f"../Output/{function_name}.c"
#     with open(file_path, 'w') as file:
#         file.write(f'#include "{function_name}.h"\n')
#         file.write(code)
#
# def remove_volatile(code):
#     cleaned_code = re.sub(r'\bvolatile \b', '', code)
#     return cleaned_code
#
# def create_common_file(function_info_dict, function_name, root_dir):
#     """创建common.h文件，包含所有需要的头文件和宏定义"""
#
#     # 创建输出目录
#     os.makedirs('../Output', exist_ok=True)
#
#     # 收集所有函数中使用的头文件
#     all_headers = set()
#     for func_info in function_info_dict.values():
#         if hasattr(func_info, 'path') and func_info.path:
#             # 提取文件所在目录
#             file_dir = os.path.dirname(func_info.path)
#             # 添加相对路径的头文件
#             all_headers.add(f'#include "{os.path.basename(func_info.path)}"')
#
#     # 扫描根目录中的所有.c和.h文件，查找库头文件引用
#     library_headers = set()
#
#     def scan_file_for_headers(file_path):
#         try:
#             with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
#                 content = f.read()
#
#             # 使用正则表达式查找所有的 #include <...> 格式的头文件引用
#             # 这种格式通常用于标准库或系统头文件
#             lib_headers = re.findall(r'#include\s*<([^>]+)>', content)
#             for header in lib_headers:
#                 library_headers.add(f'#include <{header}>')
#
#         except Exception as e:
#             print(f"扫描文件 {file_path} 时出错: {e}")
#
#     # 递归扫描根目录中的所有.c和.h文件
#     for root, dirs, files in os.walk(root_dir):
#         for file in files:
#             if file.endswith(('.c', '.h')):
#                 scan_file_for_headers(os.path.join(root, file))
#
#     # 写入common.h文件
#     with open('../Output/common.h', 'w') as f:
#         f.write('#ifndef COMMON_H\n')
#         f.write('#define COMMON_H\n\n')
#
#         # 写入库头文件引用
#         f.write('/* standard library */\n')
#         for header in sorted(library_headers):
#             f.write(f'{header}\n')
#         f.write('\n')
#
#         f.write('\ntypedef void (*Fun)(void *);')
#         f.write('#define IPCALL(IpName, InstName, ...) {IpName InstName = {.fun = IpName##Fun, __VA_ARGS__ };(InstName.fun(&InstName));}\n')
#
#
#         f.write('\n#endif /* COMMON_H */\n')
#
#     print(f"已创建common.h文件，包含 {len(library_headers)} 个库头文件和 {len(all_headers)} 个项目头文件")
#
#
# def create_IP_file(function_info_dict, function_name, global_type_dict, global_macro_dict, item_count_dict):
#     """对所有需要IP化的函数进行处理,生成相应的.c和.h文件"""
#
#     processed_functions = []
#
#     for func_name, func_info in function_info_dict.items():
#         # 只处理需要IP化的函数
#
#         # 处理当前函数
#         print(f'开始生成{func_name}的IP文件')
#         print(f'{function_info_dict[func_name].code}')
#         print(f'{function_info_dict[func_name].path}')
#         modifications = record_modify_place(function_info_dict, func_name)
#         modify_code = apply_modifications(func_info.code, modifications)
#         modify_code = insert_pIp_declaration(modify_code, func_name, func_info)
#         create_c_file(modify_code, func_name)
#
#         include_IP_headers = create_include_IP_headers(func_info)
#         IP_item_code = create_IP_item(func_info, global_type_dict, global_macro_dict, item_count_dict)
#         IP_struct = create_IP_struct(func_name, func_info.IP_var_dict, func_info)
#         IP_struct = remove_volatile(IP_struct)
#         write_IP_to_h(func_name, IP_struct, IP_item_code, include_IP_headers)
#
#         processed_functions.append(func_name)
#
#     print(f"已处理的函数: {', '.join(processed_functions)}")
#
# # @timer
# # def process_ip_conversion(file_path, function_name):
# #     """
# #     处理IP转换的主函数
# #     """
# #     root_dir = '/'.join(file_path.split('/')[:-1])
# #     function_info_dict = {}
# #     tu_dict = {}
# #
# #     create_IP_file(function_info_dict, function_name, global_type_dict, global_macro_dict, item_count_dict,
# #                    )
# #
# #     create_common_file(function_info_dict, function_name)
# #
# #     clean_temp_files(root_dir)
#
#     # file_path = '../Input/lua/lzio.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'luaZ_fill'
#     # bc_file_name = 'lua'
#
#     # file_path = '../Input/lua/ldo.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'luaD_pretailcall'
#     # bc_file_name = 'lua'
#
#     # file_path = '../Input/lua/ldo.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'luaD_seterrorobj'
#     # bc_file_name = 'lua'
#
#     # file_path = '../Input/lua/lstring.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'internshrstr'
#     # bc_file_name = 'lua'             #debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#     # file_path = '../Input/lua/lgc.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'sweeplist'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#     # file_path = '../Input/lua/ldo.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'stackinuse'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#
#
#
#     #
#     # file_path = '../Input/lua/lua.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'main'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#     # file_path = '../Input/lua/ldo.c'
#     # root_dir = '../Input/lua'
#     # function_name = 'luaD_seterrorobj'
#     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#
#     # file_path = '../Input/test19/test.c'
#     # root_dir = '../Input/test19'
#     # function_name = 'main'
#     # bc_file_name = 'myproject'
#
#     # file_path = '../Input/SAMCode_V1.01/g4eapp.c'
#     # root_dir = '../Input/SAMCode_V1.01'
#     # function_name = 'main'
#     # bc_file_name = 'myproject'
#
# @timer
# def app(file_path, root_dir, function_name, bc_file_name):
#
#     global_type_dict = {}
#     global_macro_dict = {}
#     global_var_dict = {}
#     tu_dict = {}
#     file_cache = {}
#     function_info_dict = {}
#     item_count_dict = {}  # 记录item被并行使用次数
#
#     # 初始化全局字典
#     global_dict_init(root_dir, file_path, function_name, function_info_dict, tu_dict, file_cache, global_type_dict,
#                      global_macro_dict, global_var_dict, bc_file_name)
#
#     print('更新全局字典')
#     # 更新全局字典
#     global_dict_update(function_info_dict, global_type_dict, global_macro_dict, global_var_dict, item_count_dict)
#
#     for function_info in function_info_dict.values():
#         remove_macro_expr_callee(function_info.callee_info_list, function_info.macro_expr_info_list)
#
#     #test create_IP_item
#     fun_item_code = create_IP_item(function_info_dict[function_name], global_type_dict, global_macro_dict, item_count_dict)
#     print(f"主函数item code:\n{fun_item_code}\n")
#     create_IP_file(function_info_dict, function_name, global_type_dict, global_macro_dict, item_count_dict)
#     create_common_file(function_info_dict, function_name, root_dir)
#     clean_temp_files(root_dir)
#
# # if __name__ == '__main__':
# #
# #     # file_path = '../Input/lua/llex.c'
# #     # root_dir = '../Input/lua'
# #     # function_name = 'save'
# #     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
# #     #
# #     # file_path = '../Input/lua/lua.c'
# #     # root_dir = '../Input/lua'
# #     # function_name = 'msghandler'
# #     # bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
# #
# #     file_path = '../Input/lua/loadlib.c'
# #     root_dir = '../Input/lua'
# #     function_name = 'lsys_load'
# #     bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
# #
# #
# #
# #     # file_path = '../Input/SAMCode_V1.01/g4eapp.c'
# #     # root_dir = '../Input/SAMCode_V1.01'
# #     # function_name = 'main'
# #     # bc_file_name = 'myproject'
# #
# #     # file_path = '../Input/test19/test.c'
# #     # root_dir = '../Input/test19'
# #     # function_name = 'main'
# #     # bc_file_name = 'myproject'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
# #
# # app(file_path, root_dir, function_name, bc_file_name)