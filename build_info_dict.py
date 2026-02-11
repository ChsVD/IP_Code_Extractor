from extract_all import parse_file
from parse_function import *
import clang.cindex
from extract_all import parse_file,create_tu
import os
from main_class import *
from extract_IP_var import extract_IP_var, find_file_path
from utils import find_c_file_path
import os
from typing import Dict, List, Set, Any
from pathlib import Path
import glob
import sys
os.environ['LLVM_COMPILER'] = 'clang'


# class FunctionInfo:
#     """(简化版) 存储单个函数分析结果的类。"""
#
#     def __init__(self, path, code, fun_item_dict, callee_names):
#         self.path = path
#         self.code = code
#         self.fun_item_dict = fun_item_dict
#         self.callee_names = callee_names


# def analyze_call_graph(start_function_name, file_path, tu, file_cache, tu_item_dict, tu_type_dict):
#     """从一个入口函数开始，迭代分析整个调用链，并构建 function_info_dict。"""
#     functions_to_process, processed_functions, function_info_dict = [start_function_name], set(), {}
#     while functions_to_process:
#         current_function_name = functions_to_process.pop(0)
#         if current_function_name in processed_functions: continue
#         print(f"--- 正在分析函数: {current_function_name} ---")
#         processed_functions.add(current_function_name)
#         for item in tu_item_dict.values(): item['flag'] = False
#         code, callees, items = parse_function(file_path, current_function_name, tu, file_cache, tu_item_dict,
#                                               tu_type_dict)
#         if code is None:
#             print(f"警告: 未找到函数 '{current_function_name}' 的定义，跳过。")
#             continue
#         info = FunctionInfo(path=file_path, code=code, fun_item_dict=items, callee_names=callees)
#         function_info_dict[current_function_name] = info
#         for callee_name in callees:
#             if callee_name not in processed_functions: functions_to_process.append(callee_name)
#     print("\n所有相关函数分析完成。")
#     return function_info_dict
def find_all_function_locations(root_dir: str, tu_cache: Dict) -> Dict[str, str]:
    """
    扫描项目，构建函数名到文件路径的映射。
    这是一个辅助函数，由主分析器调用。
    """
    function_location_map = {}
    c_files = [str(p) for p in Path(root_dir).rglob("*.c")]

    if not c_files:
        print(f"错误: 在目录 '{root_dir}' 中未找到任何 .c 文件。")
        return {}

    print(f"在项目中发现 {len(c_files)} 个 C 文件，开始扫描所有函数定义...")

    for file_path in c_files:
        tu = create_tu(file_path, tu_cache)
        if not tu: continue
        for node in tu.cursor.get_children():
            if node.kind == clang.cindex.CursorKind.FUNCTION_DECL and node.is_definition():
                func_name = node.spelling
                if func_name in function_location_map:
                    print(
                        f"    警告: 函数 '{func_name}' 在多个文件中被定义。将使用在 '{os.path.basename(file_path)}' 中的定义。")
                function_location_map[func_name] = file_path

    print(f"项目扫描完成，共找到 {len(function_location_map)} 个函数定义。")
    return function_location_map


def analyze_call_graph(
        start_function_name: str,
        root_dir: str,
        # 以下是接收由 app.py 初始化的数据结构
        function_info_dict: Dict[str, FunctionInfo],
        global_var_dict: Dict[str, Any],
        global_type_dict: Dict[str, Any],
        global_func_dict: Dict[str, Any],
        tu_cache: Dict[str, clang.cindex.TranslationUnit],
        file_cache: Dict[str, List[str]]
):
    """
    从一个入口函数开始，递归分析整个调用链。
    此函数会直接修改传入的字典和缓存，不返回任何值。
    """

    # --- 阶段一：全局扫描，建立函数位置地图 ---

    function_location_map = find_all_function_locations(root_dir, tu_cache)
    if start_function_name not in function_location_map:
        print(f"致命错误：指定的入口函数 '{start_function_name}' 在项目中未找到定义。")
        # 可以选择抛出异常或 sys.exit
        raise ValueError(f"入口函数 '{start_function_name}' 未找到。")

    # --- 阶段二：从入口点开始，递归爬取调用链 ---
    functions_to_process: List[str] = [start_function_name]
    # 使用 function_info_dict 的键来跟踪已处理的函数，避免重复
    processed_functions: Set[str] = set(function_info_dict.keys())

    while functions_to_process:
        current_function_name = functions_to_process.pop(0)

        if current_function_name in processed_functions:
            continue
        processed_functions.add(current_function_name)

        # 步骤 1: 找到函数所在的 .c 文件路径
        file_path = function_location_map.get(current_function_name)
        if not file_path:
            print(f"信息: 函数 '{current_function_name}' 在项目中未找到定义 (可能是外部库函数)，跳过。")
            continue

        print(f"--- 正在分析函数: '{current_function_name}' (位于: {os.path.basename(file_path)}) ---")

        # 步骤 2: 获取或创建TU，并解析文件级的全局信息
        tu = create_tu(file_path, tu_cache)
        if not tu:
            print(f"警告: 无法为文件 '{file_path}' 创建TU，函数 '{current_function_name}' 无法被分析。")
            continue

        # 解析文件，获取该文件内所有的全局定义
        tu_type_dict, tu_var_dict, tu_func_dict, tu_item_dict = parse_file(tu, file_cache)

        # 将本次解析到的全局信息合并到全局字典中
        global_type_dict.update(tu_type_dict)
        # global_var_dict.update(tu_var_dict)
        global_func_dict.update(tu_func_dict)

        # # 创建一个临时的 tu_item_dict，它包含了目前为止发现的所有全局项
        # current_tu_item_dict = {}
        # current_tu_item_dict.update(global_type_dict)
        # current_tu_item_dict.update(global_var_dict)
        # current_tu_item_dict.update(global_func_dict)

        # 步骤 3: 解析当前函数
        # 注意：这里的 parse_function 是您自己的实现


        function_code, callees, fun_item_dict = parse_function(
            file_path, current_function_name, tu, file_cache, tu_item_dict, tu_type_dict
        )

        if function_code is None:
            print(f"严重警告: 在文件 '{file_path}' 中未找到函数 '{current_function_name}' 的定义，跳过。")
            continue

        # 使用您提供的 FunctionInfo 类创建实例
        info = FunctionInfo(
            path=file_path,
            code=function_code,
            fun_item_dict=fun_item_dict,
            callee_names=callees
            # 其他参数使用默认值或后续填充
        )
        # 将新创建的 FunctionInfo 对象存入主字典
        function_info_dict[current_function_name] = info

        # 步骤 4: 将新发现的 callee 添加到待处理队列
        for callee_name in callees:
            if callee_name not in processed_functions:
                functions_to_process.append(callee_name)

    print("\n调用链分析完成。")



if __name__ == '__main__':
    main()
#
#
# # 辅助函数：检查一个范围是否在另一个范围内
# def is_range_inside(inner_range, outer_range):
#     """
#     检查inner_range是否完全在outer_range内部
#
#     :param inner_range: [start_line, start_col, end_line, end_col]
#     :param outer_range: [start_line, start_col, end_line, end_col]
#     :return: 如果inner_range在outer_range内，返回True；否则返回False
#     """
#     # 检查起始位置
#     if inner_range[0] < outer_range[0] or (inner_range[0] == outer_range[0] and inner_range[1] < outer_range[1]):
#         return False
#
#     # 检查结束位置
#     if inner_range[2] > outer_range[2] or (inner_range[2] == outer_range[2] and inner_range[3] > outer_range[3]):
#         return False
#
#     return True
#
#
# # Add the new function to initialize global dictionaries
# def global_dict_init(root_dir, file_path, function_name, function_info_dict, tu_dict, file_cache, global_type_dict,
#                      global_macro_dict, global_var_dict, bc_file_name):
#     """
#     使用迭代方法初始化全局字典，避免递归处理大量数据
#
#     :param root_dir: 项目根目录
#     :param file_path: 文件路径
#     :param function_name: 函数名称
#     :param function_info_dict: 函数信息字典
#     :param tu_dict: 翻译单元字典
#     :param file_cache: 文件缓存
#     :param global_type_dict: 全局类型字典
#     :param global_macro_dict: 全局宏字典
#     :param global_var_dict: 全局变量字典
#     :param bc_file_name: BC文件名称
#     """
#     # 使用队列存储待处理的函数
#     functions_to_process = [(file_path, function_name)]
#     processed_functions = set()
#
#     # 使用迭代方法处理所有函数
#     while functions_to_process:
#         current_file_path, current_function_name = functions_to_process.pop(0)
#
#         # 如果函数已经处理过，跳过
#         if current_function_name in processed_functions or current_function_name in function_info_dict:
#             continue
#
#         processed_functions.add(current_function_name)
#         print(f'开始创建函数Info: {current_function_name},path:{current_file_path}')
#         # 创建翻译单元
#         tu = create_tu(current_file_path, tu_dict)
#
#         # 获取该tu的信息
#         tu_type_dict, tu_macro_dict, tu_var_dict, tu_item_dict = parse_file(root_dir, tu, file_cache, global_type_dict, global_macro_dict, global_var_dict)
#
#         # 获取该函数的所有信息
#         relevant_header_set, content_range, function_code, fun_item_dict, macro_expr_info_list, callee_info_list, function_cursor, func_type, ret_range_list, unparsed_fun_set \
#             = parse_function(root_dir, current_file_path, current_function_name, tu, file_cache, tu_dict, tu_item_dict,
#                              tu_type_dict,
#                              function_info_dict)
#
#         subdirs = find_file_path(root_dir)
#         # 获取接口信息
#         fun_var_dict, IP_var_dict = extract_IP_var(root_dir, bc_file_name, subdirs, current_function_name)
#
#         # 处理 fun_var_dict 和 IP_var_dict
#         if fun_var_dict and IP_var_dict:
#             # 删除那些在 output 类别中但不在 input 类别中的变量
#             if 'output' in IP_var_dict and 'input' in IP_var_dict:
#                 output_only_vars = set()
#                 for var_name in IP_var_dict['output']:
#                     if var_name not in IP_var_dict['input']:
#                         output_only_vars.add(var_name)
#
#                 # 从 fun_var_dict 中删除这些变量
#                 for var_name in output_only_vars:
#                     if var_name in fun_var_dict:
#                         print(f"从 fun_var_dict 中删除输出变量: {var_name}")
#                         del fun_var_dict[var_name]
#
#                 # 从 IP_var_dict['output'] 中删除这些变量
#                 for var_name in output_only_vars:
#                     if var_name in IP_var_dict['output']:
#                         print(f"从 IP_var_dict['output'] 中删除变量: {var_name}")
#                         del IP_var_dict['output'][var_name]
#
#         # 更新全局字典
#         global_type_dict.update(tu_type_dict)
#         global_macro_dict.update(tu_macro_dict)
#         global_var_dict.update(tu_var_dict)
#
#         # 创建函数的function_info并加入字典
#         function_info_dict[current_function_name] = FunctionInfo(
#             path=current_file_path,
#             code=function_code,
#             fun_item_dict=fun_item_dict,
#             macro_expr_info_list=macro_expr_info_list,
#             callee_info_list=callee_info_list,
#             fun_var_dict=fun_var_dict,
#             IP_var_dict=IP_var_dict,
#             function_cursor=function_cursor,
#             func_type=func_type,
#             ret_range_list=ret_range_list,
#         )
#
#         print(f'成功处理函数: {current_function_name}')
#
#         # 将所有被调用的函数添加到待处理队列
#         if callee_info_list:
#             for callee_info in callee_info_list:
#                 if callee_info.name not in processed_functions and callee_info.name not in function_info_dict:
#                     functions_to_process.append((callee_info.file_path, callee_info.name))
#         if unparsed_fun_set:
#             for unparsed_fun in unparsed_fun_set:
#                 if unparsed_fun not in processed_functions and unparsed_fun not in function_info_dict:
#                     unparsed_fun_file_path = find_c_file_path(root_dir, unparsed_fun, tu_dict)
#                     functions_to_process.append((unparsed_fun_file_path, unparsed_fun))
#
#     print('全局字典初始化完成')
#     print(f'已处理函数:')
#     for func_name in function_info_dict:
#         print(f'name: {func_name}; path: {function_info_dict[func_name].path}')
#
#
#
# def remove_macro_expr_callee(callee_info_list, fun_macro_expr_info_list:list[FunMacroExprInfo]):
#     for callee_info in callee_info_list:
#         for fun_macro_expr_info in fun_macro_expr_info_list:
#             if is_range_inside(callee_info.content_range, fun_macro_expr_info.content_range):
#                 print(f"删除了含参宏中的callee:{callee_info.name}")
#                 callee_info_list.remove(callee_info)
#
#     #
#     # # 删除所有在含参宏内的callee
#     # filtered_callee_info_list = []
#     # for callee_info in callee_info_list:
#     #     is_in_macro = False
#     #     for macro_expr in macro_expr_info_list:
#     #         # 检查callee的范围是否在宏表达式的范围内
#     #         if is_range_inside(callee_info.secondary_range, macro_expr.secondary_range):
#     #             is_in_macro = True
#     #             print(f"移除在宏 {macro_expr.name} 内的函数调用: {callee_info.name}")
#     #             break
#     #     if not is_in_macro:
#     #         filtered_callee_info_list.append(callee_info)
#     #
#     # # 更新callee_info_list
#     # callee_info_list = filtered_callee_info_list
#     # print(f"过滤后的callee数量: {len(callee_info_list)}")
#
# def global_dict_update(function_info_dict, global_type_dict, global_macro_dict, global_var_dict, item_count_dict):
#     """
#     使用迭代方法对global_type_dict, global_macro_dict, global_var_dict中item进行记数，
#     确定哪些item需要通过条件编译避免重复编译，并为每个function_info创建集合callee_item_set
#
#     :param function_info_dict: 函数信息字典
#     :param global_type_dict: 全局类型字典
#     :param global_macro_dict: 全局宏字典
#     :param global_var_dict: 全局变量字典
#     :param item_count_dict: 项目计数字典
#     """
#     print(f'开始处理全局字典')
#
#     # 初始化item_count_dict
#     for key in global_type_dict:
#         item_count_dict[key] = 0
#     for key in global_macro_dict:
#         item_count_dict[key] = 0
#     for key in global_var_dict:
#         item_count_dict[key] = 0
#
#     print(f'初始化item_count_dict完成')
#
#     # 使用拓扑排序的思想处理函数依赖关系
#     # 首先计算每个函数的入度（被依赖的次数）
#     in_degree = {func_name: 0 for func_name in function_info_dict}
#     for func_name, func_info in function_info_dict.items():
#         for callee_info in func_info.callee_info_list:
#             if callee_info.name in in_degree:
#                 in_degree[callee_info.name] += 1
#
#     # 使用队列存储入度为0的函数（没有被其他函数依赖的函数）
#     queue = [func_name for func_name, degree in in_degree.items() if degree == 0]
#
#     # 处理所有函数
#     while queue:
#         current_func_name = queue.pop(0)
#         current_func_info = function_info_dict[current_func_name]
#
#         # 收集相关callee的信息
#         callee_item_set = set()
#
#         # 收集所有callee的item
#         for callee_info in current_func_info.callee_info_list:
#             if callee_info.name in function_info_dict:
#                 callee_func_info = function_info_dict[callee_info.name]
#
#                 # 添加callee的callee_item_set
#                 if callee_func_info.callee_item_set:
#                     callee_item_set.update(callee_func_info.callee_item_set)
#
#                 # 添加callee的fun_item_dict
#                 if callee_func_info.fun_item_dict:
#                     callee_item_set.update(callee_func_info.fun_item_dict.keys())
#
#         # 将callee_item_set传给function_info
#         current_func_info.callee_item_set = callee_item_set
#
#         # 更新item_count_dict
#         for item_name in item_count_dict:
#             # 当该item未被其他函数依赖:
#             if item_name in current_func_info.fun_item_dict and item_count_dict[item_name] == 0:
#                 item_count_dict[item_name] += 1
#             # 当该item已经被其他函数依赖:
#             elif item_name in current_func_info.fun_item_dict and item_count_dict[item_name] > 0:
#                 # 如果该item未被callee引用过,代表被其他不相关函数使用,count+1
#                 if item_name not in callee_item_set:
#                     item_count_dict[item_name] += 1
#
#         # 更新依赖当前函数的函数的入度
#         for func_name, func_info in function_info_dict.items():
#             for callee_info in func_info.callee_info_list:
#                 if callee_info.name == current_func_name:
#                     in_degree[func_name] -= 1
#                     if in_degree[func_name] == 0:
#                         queue.append(func_name)
#
#     print(f'全局字典处理完成')
#
#
# def print_global_dicts(global_type_dict, global_macro_dict, global_var_dict, function_info_dict, item_count_dict):
#     """
#     Print the contents of the global dictionaries.
#
#     :param global_type_dict: Dictionary containing global types.
#     :param global_macro_dict: Dictionary containing global macros.
#     :param global_var_dict: Dictionary containing global variables.
#     :param function_info_dict: Dictionary containing function information.
#     :param item_count_dict: Dictionary containing callee usage counts.
#     """
#     print("\n=== Global Type Dictionary ===")
#     for key, value in global_type_dict.items():
#         print(f"{key}: {value}")
#
#     print("\n=== Global Macro Dictionary ===")
#     for key, value in global_macro_dict.items():
#         print(f"{key}: {value}")
#
#     print("\n=== Global Variable Dictionary ===")
#     for key, value in global_var_dict.items():
#         print(f"{key}: {value}")
#
#     print("\n=== Function Information Dictionary ===")
#     for key, function_info in function_info_dict.items():
#         print(f"{key}: {function_info}")
#
#     print("\n=== Item Count Dictionary ===")
#     for key, count in item_count_dict.items():
#         print(f"{key}: {count}")
#
#
# if __name__ == '__main__':
#
#     # file_path = '../Input/test7/main.c'
#     # file_path = '../Input/SAMCode_V1.01/g4eapp.c'
#     # root_dir = '../Input/SAMCode_V1.01'
#     # bc_file_name = 'myproject'
#     # function_name = 'main'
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
#     file_path = '../Input/lua/lstring.c'
#     root_dir = '../Input/lua'
#     function_name = 'luaS_newlstr'
#     bc_file_name = 'lua'  # debug:当顶层出现函数调用,此时上下文为none,会将none传回
#
#
#     global_type_dict = {}
#     global_macro_dict = {}
#     global_var_dict = {}
#     tu_dict = {}
#     file_cache = {}
#     function_info_dict = {}
#     item_count_dict = {} #记录item被并行使用次数
#
#     #初始化全局字典
#     global_dict_init(root_dir, file_path, function_name, function_info_dict, tu_dict, file_cache, global_type_dict,
#                      global_macro_dict, global_var_dict, bc_file_name)
#
#     print('更新全局字典')
#     #更新全局字典
#     global_dict_update(function_info_dict, global_type_dict,global_macro_dict, global_var_dict, item_count_dict)
#
#     #删去代码实际为宏的callee
#     for function_info in function_info_dict.values():
#         remove_macro_expr_callee(function_info.callee_info_list, function_info.macro_expr_info_list)
#
#     # Print the contents of the global dictionaries
#     print_global_dicts(global_type_dict, global_macro_dict, global_var_dict, function_info_dict, item_count_dict)
#
#
#
