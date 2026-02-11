import os
import zipfile
import shutil
# 引入你原有的模块 (保持原有引用)
from extract_all import extract_all_global_var_definitions
from build_info_dict import analyze_call_graph
from fun_to_ip import generate_ip_package, collect_dependencies_dfs
from generate_demo import generate_demo_file


def process_single_function(root_dir: str, target_func: str, output_dir: str):
    """
    核心业务逻辑：处理单个函数并生成文件到指定目录
    """
    # 1. 初始化数据结构
    function_info_dict = {}
    global_type_dict = {}
    global_func_dict = {}
    tu_cache = {}
    file_cache = {}

    # 2. 提取全局变量 (这一步是必须的上下文准备)
    # 注意：如果项目很大，这一步可能比较耗时
    global_var_dict = extract_all_global_var_definitions(
        root_dir=root_dir,
        tu_dict=tu_cache,
        file_cache=file_cache
    )

    # 3. 分析调用链
    try:
        analyze_call_graph(
            start_function_name=target_func,
            root_dir=root_dir,
            function_info_dict=function_info_dict,
            global_var_dict=global_var_dict,
            global_type_dict=global_type_dict,
            global_func_dict=global_func_dict,
            tu_cache=tu_cache,
            file_cache=file_cache
        )
    except Exception as e:
        raise RuntimeError(f"分析调用链失败: {str(e)}")

    if target_func not in function_info_dict:
        raise ValueError(f"无法找到函数 '{target_func}' 的定义或分析失败。")

    # 4. 获取依赖顺序
    ordered_types, ordered_vars, all_funcs = collect_dependencies_dfs(
        target_func,
        function_info_dict
    )

    # 5. 生成 IP 包 (.c 和 .h)
    generate_ip_package(
        ip_function_name=target_func,
        function_info_dict=function_info_dict,
        global_type_dict=global_type_dict,
        global_var_dict=global_var_dict,
        global_func_dict=global_func_dict,
        output_dir=output_dir
    )

    # 6. 生成 Demo 文件 (demo.c)
    generate_demo_file(
        ip_function_name=target_func,
        ordered_vars=ordered_vars,
        global_var_dict=global_var_dict,
        global_type_dict=global_type_dict,
        global_func_dict=global_func_dict,
        output_dir=output_dir
    )

    return True


def create_zip_from_dir(source_dir, output_filename):
    """辅助函数：将目录打包成 ZIP"""
    with zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(source_dir):
            for file in files:
                file_path = os.path.join(root, file)
                # 保持相对路径，这样解压后不会带很深的目录结构
                arcname = os.path.relpath(file_path, start=source_dir)
                zipf.write(file_path, arcname)
    return output_filename