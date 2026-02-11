import os
import re
from typing import List, Dict, Any


def remove_keywords_for_demo(code: str) -> str:
    """
    清理变量定义代码，使其适合在 Demo.c 中作为实例化代码。
    """
    code = re.sub(r'\bextern\s+', '', code)
    code = re.sub(r'\bstatic\s+', '', code)
    return code.strip()


def is_basic_type(type_name: str) -> bool:
    """
    判断是否为 C 语言基本数据类型。
    """
    # 移除 const, volatile 等修饰符，移除 * 指针标记
    clean_name = type_name.replace('*', '').strip()

    basic_types = {
        'void', 'char', 'short', 'int', 'long', 'float', 'double',
        'signed', 'unsigned', 'bool', 'boolean',
        'uint8', 'uint16', 'uint32', 'uint64',
        'int8', 'int16', 'int32', 'int64',
        'uint8_t', 'uint16_t', 'uint32_t', 'uint64_t',
        'int8_t', 'int16_t', 'int32_t', 'int64_t',
        'size_t', 'unint32', 'siint32', 'float32', 'float64'
    }
    return clean_name in basic_types


def generate_demo_file(
        ip_function_name: str,
        ordered_vars: List[str],
        global_var_dict: Dict[str, str],
        global_type_dict: Dict[str, Any],
        global_func_dict: Dict[str, str],
        output_dir: str
):
    print(f"\n[Demo生成器] 正在基于全局变量列表生成 Demo.c ...")

    # 1. 准备变量定义 和 函数调用实参
    # -------------------------------------------------------
    var_definitions = []
    call_args_list = []

    for var_name in ordered_vars:
        if var_name not in global_var_dict:
            continue

        raw_code = global_var_dict[var_name]

        # 1.1 生成 Demo 中的实例化代码
        def_code = remove_keywords_for_demo(raw_code)
        var_definitions.append(def_code)

        # 1.2 判断是否需要传入函数 (规则：有初值全局变量，不传)
        # 注意：这里假设定义行包含 '=' 即为初始化。
        if '=' in def_code:
            continue

        # 1.3 分析变量属性以生成调用参数
        # -------------------------------------------

        # A. 判断是否为数组 (优先级最高)
        # 即使是指针数组 *arr[10], 也通常需要传数组首地址
        is_array = '[' in def_code

        # B. 判断是否为指针 (新增逻辑)
        # 如果不是数组，但定义中包含 '*' (例如 SystemEvent* p;), 则直接传值
        is_pointer = '*' in def_code

        # C. 判断是否为结构体
        # 获取类型名称
        first_token = def_code.split()[0]

        is_struct = False
        if not is_array and not is_pointer:
            if not is_basic_type(first_token):
                is_struct = True
            if first_token in global_type_dict:
                is_struct = True

        # 1.4 生成实参字符串
        # -------------------------------------------
        arg_str = var_name  # 默认传变量名 (基本类型 或 指针)

        if is_array:
            # 数组 -> 传数组引用: &var
            arg_str = f"&{var_name}"
        elif is_pointer:
            # 指针 -> 直接传变量名: var
            arg_str = var_name
        elif is_struct:
            # 结构体 -> 传引用: &var
            arg_str = f"&{var_name}"
        else:
            # 基本数据类型 -> 传变量名称
            pass

        call_args_list.append(arg_str)

    # 2. 生成调用语句
    # -------------------------------------------------------
    call_statement = f"{ip_function_name}({', '.join(call_args_list)});"

    # 3. 组装文件内容
    # -------------------------------------------------------
    header_filename = f"{ip_function_name}.h"

    content = []
    content.append('/*')
    content.append(f'#include "{header_filename}"')
    content.append("")
    content.append("// =======================================================")
    content.append("// 参数接口实例化")
    content.append("// =======================================================")

    if var_definitions:
        content.extend(var_definitions)
    else:
        content.append("// 无全局变量依赖")

    content.append("")
    content.append("// =======================================================")
    content.append("// Main 函数 (Demo)")
    content.append("// =======================================================")
    content.append("int main(int argc, char *argv[]) {")
    content.append("")
    content.append("\t// IP调用实例")
    content.append("\t// 参数列表： 结构体/数组->传引用(&), 指针/基本类型->传值, 有初值变量->不传")
    content.append(f"\t{call_statement}")
    content.append("")
    content.append("\treturn 0;")
    content.append("}")
    content.append('*/')

    # 4. 写入文件
    # -------------------------------------------------------
    demo_filename = f"IP_{ip_function_name}_Demo.c"
    demo_path = os.path.join(output_dir, demo_filename)

    try:
        with open(demo_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(content))
        print(f"成功生成 Demo 文件: {demo_path}")
    except IOError as e:
        print(f"写入文件失败: {e}")