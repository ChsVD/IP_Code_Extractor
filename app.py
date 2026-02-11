import os
from extract_all import *
from parse_function import *
from build_info_dict import *
from utils import *
import os
import sys
import argparse
import glob
from pathlib import Path  # 导入 Path, 用于更方便地进行路径操作
import clang.cindex  # 导入 clang.cindex 以便在辅助函数中使用

from build_info_dict import analyze_call_graph
from fun_to_ip import generate_ip_package
from generate_demo import generate_demo_file
from fun_to_ip import collect_dependencies_dfs # 确保导入了这个函数

# ==============================================================================
# 新增的辅助函数
# ==============================================================================

def discover_all_functions_in_project(root_dir: str, tu_cache: dict) -> list[str]:
    """
    扫描项目根目录下的所有 .c 文件，找到所有函数定义的名称。

    :param root_dir: 项目的根目录。
    :param tu_cache: 用于缓存已创建的 Translation Unit，避免重复解析。
    :return: 一个包含所有找到的函数名的列表，已排序并去重。
    """
    print("\n[模式: ALL_FUNCTION] 开始在项目中扫描所有 C 文件以发现函数...")

    # 使用 pathlib.Path.rglob 查找所有 .c 文件，这比 glob 更强大
    root_path = Path(root_dir)
    c_files = list(root_path.rglob("*.c"))

    if not c_files:
        print(f"错误: 在目录 '{root_dir}' 及其子目录中未找到任何 .c 文件。")
        sys.exit(1)

    print(f"发现 {len(c_files)} 个 C 文件，开始扫描函数定义...")

    all_function_names = set()

    for c_file_path in c_files:
        c_file_str = str(c_file_path)
        print(f"  - 正在扫描: {c_file_str}")

        # 使用您项目中的 create_tu 函数来创建或获取翻译单元
        # 假设 create_tu 能够处理好头文件路径等问题
        tu = create_tu(c_file_str, tu_cache)
        if not tu:
            print(f"    警告: 无法解析文件 {c_file_str}，跳过。")
            continue

        # 遍历AST的顶层节点，寻找函数定义
        for node in tu.cursor.get_children():
            # 确保节点是函数定义，并且它定义在当前正在扫描的 .c 文件中（而不是在被 include 的头文件中）
            if (node.kind == clang.cindex.CursorKind.FUNCTION_DECL and
                    node.is_definition() and
                    node.location.file and
                    node.location.file.name == c_file_str):

                # 过滤掉来自标准库的函数（虽然通常不会在这里出现，但作为保险）
                if is_from_standard_library(node):
                    continue

                all_function_names.add(node.spelling)

    print(f"扫描完成。共发现 {len(all_function_names)} 个唯一的函数定义。")
    return sorted(list(all_function_names))


# ==============================================================================
# 主程序 (修改版)
# ==============================================================================

def main():
    """
    程序主入口，负责协调整个分析和生成流程。
    """
    # --- 1. 解析命令行参数 ---
    parser = argparse.ArgumentParser(
        description="SIP502 C项目分析与IP核生成工具",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "--root-dir",
        required=True,
        help="C项目源文件的根目录。"
    )
    parser.add_argument(
        "--ip-functions",
        required=True,
        nargs='+',
        help="一个或多个作为IP核入口的函数名称，用空格分隔。\n"
             "使用 'ALL_FUNCTION' 关键字来自动发现并处理项目中的所有函数。"
    )
    parser.add_argument(
        "--output-dir",
        default="./output",
        help="用于存放生成的 IP 核文件的输出目录 (默认为: ./output)。"
    )

    args = parser.parse_args()

    root_directory = args.root_dir
    ip_function_names = args.ip_functions
    output_directory = args.output_dir

    # --- 2. 初始化贯穿整个流程的数据结构和缓存 ---
    function_info_dict: Dict[str, FunctionInfo] = {}
    # global_var_dict: Dict[str, Any] = {}
    global_type_dict: Dict[str, Any] = {}
    global_func_dict: Dict[str, Any] = {}
    tu_cache = {}
    file_cache = {}

    # --- 新增步骤：在分析调用链之前，先全局扫描所有变量定义 ---
    # from extract_globals import extract_all_global_var_definitions # 假设你把函数放在这个文件

    # 调用新函数，它会填充好所有全局变量的定义代码
    global_var_dict = extract_all_global_var_definitions(
        root_dir=root_directory,
        tu_dict=tu_cache,
        file_cache=file_cache
    )

    # --- 新增功能：处理 ALL_FUNCTION 关键字 ---
    if 'ALL_FUNCTION' in ip_function_names:
        if len(ip_function_names) > 1:
            print("警告: 检测到 'ALL_FUNCTION' 关键字，将忽略其他指定的函数名。")

        # 调用函数发现所有函数
        discovered_functions = discover_all_functions_in_project(root_directory, tu_cache)

        if not discovered_functions:
            print("未在项目中发现任何可处理的函数，程序退出。")
            sys.exit(0)

        print("\n----------------------------------------------")
        print("在项目中发现以下函数:")
        # 使用 ' '.join() 将列表中的所有函数名用空格连接成一个字符串后打印
        print(' '.join(discovered_functions))
        print("----------------------------------------------")

        # 请求用户确认
        try:
            confirm = input("是否要为以上所有函数生成 IP 核？ (y/n): ").lower().strip()
            if confirm == 'y':
                print("用户确认，将继续处理所有已发现的函数。")
                ip_function_names = discovered_functions  # 使用发现的函数列表覆盖原有列表
            else:
                print("用户取消操作，程序退出。")
                sys.exit(0)
        except KeyboardInterrupt:
            print("\n操作被中断，程序退出。")
            sys.exit(0)

    print("\n==============================================")
    print("=      SIP502 C Code to IP Core Tool       =")
    print("==============================================")
    print(f"项目根目录: {root_directory}")
    print(f"IP 入口函数: {', '.join(ip_function_names)}")
    print(f"输出目录: {output_directory}")
    print("----------------------------------------------")

    # --- 3. 调用分析引擎，填充数据结构 ---
    # (后续代码保持不变)
    print("\n[阶段 1/2] 开始进行调用链分析...")

    for start_func in ip_function_names:
        if start_func in function_info_dict:
            print(f"\n信息: 入口函数 '{start_func}' 已在之前的调用链中被分析，跳过重复分析。")
            continue

        try:
            analyze_call_graph(
                start_function_name=start_func,
                root_dir=root_directory,
                function_info_dict=function_info_dict,
                global_var_dict=global_var_dict,
                global_type_dict=global_type_dict,
                global_func_dict=global_func_dict,
                tu_cache=tu_cache,
                file_cache=file_cache
            )
        except ValueError as e:
            print(f"\n分析中止，出现致命错误: {e}")
            sys.exit(1)

    print("\n[阶段 1/2] 所有指定入口的调用链分析完成。")

    # --- 4. 调用代码生成器，生成最终文件 ---
    print("\n[阶段 2/2] 开始生成 IP 核文件...")
    if not function_info_dict:
        print("错误：分析阶段未能收集到任何函数信息，无法生成 IP 核文件。")
        sys.exit(1)

    for func_name in ip_function_names:
        if func_name not in function_info_dict:
            print(f"警告: 无法为入口函数 '{func_name}' 生成 IP 包，因为它在分析后未找到。可能是外部库函数或定义缺失。")
            continue

        # 1. 显式调用 DFS 获取依赖顺序 (这步原来是在 generate_ip_package 内部做的)
        #    为了传给 Demo 生成器，我们需要在这里获取一下
        #    (注意：如果 generate_ip_package 内部也会做这一步，这里只是重复计算一次，耗时极短，无伤大雅)
        ordered_types, ordered_vars, all_funcs = collect_dependencies_dfs(
            func_name,
            function_info_dict
        )

        # 2. 生成标准的 IP 包 (.h 和 .c)
        generate_ip_package(
            ip_function_name=func_name,
            function_info_dict=function_info_dict,
            global_type_dict=global_type_dict,
            global_var_dict=global_var_dict,
            global_func_dict=global_func_dict,
            output_dir=output_directory
        )

        # 3. [新增] 生成 Demo.c
        generate_demo_file(
            ip_function_name=func_name,
            ordered_vars=ordered_vars,  # 传入依赖的变量列表
            global_var_dict=global_var_dict,
            global_type_dict=global_type_dict,
            global_func_dict=global_func_dict,
            output_dir=output_directory
        )

    print("\n[阶段 2/2] 所有 IP 核文件生成完毕。")

    print("\n[阶段 2/2] 所有 IP 核文件生成完毕。")
    print("----------------------------------------------")
    print("流程执行成功！")


if __name__ == "__main__":
    main()