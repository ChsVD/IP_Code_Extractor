import os
import sys
import argparse
from typing import Set,Dict
import datetime

# --- Tree-sitter Configuration ---
try:
    import tree_sitter_c as tspython
    from tree_sitter import Language, Parser
except ImportError:
    print("错误: 'tree-sitter' 或 'tree-sitter-c' 未安装。")
    print("请使用 'pip install tree-sitter tree-sitter-c' 命令进行安装。")
    sys.exit(1)

# Initialize the C language parser once
C_LANGUAGE = Language(tspython.language())
c_parser = Parser(C_LANGUAGE)


# --- Core Extraction Functions ---

def find_source_files(root_dir: str):
    """递归查找指定目录下的所有 .c 和 .h 文件。"""
    for root, _, files in os.walk(root_dir):
        for file in files:
            if file.endswith(('.c', '.h')):
                yield os.path.join(root, file)


def extract_macros_from_file_ts(file_content_bytes: bytes) -> Dict[str, str]:
    """
    修改版：提取宏定义，并以 {宏名: 宏定义全文} 的字典形式返回。
    使用迭代遍历 AST 节点，避免递归导致的栈溢出。
    """
    macros = {}
    tree = c_parser.parse(file_content_bytes)

    # 使用显式栈进行深度优先遍历（DFS）
    stack = [tree.root_node]
    while stack:
        node = stack.pop()

        if node.type == 'preproc_def':
            name_node = node.child_by_field_name('name')
            value_node = node.child_by_field_name('value')
            if name_node and value_node:
                macro_name = name_node.text.decode('utf-8', errors='ignore')
                macro_text = node.text.decode('utf-8', errors='ignore')
                macros[macro_name] = macro_text

        elif node.type == 'preproc_function_def':
            name_node = node.child_by_field_name('name')
            value_node = node.child_by_field_name('value')
            if name_node and value_node:
                macro_name = name_node.text.decode('utf-8', errors='ignore')
                macro_text = node.text.decode('utf-8', errors='ignore')
                macros[macro_name] = macro_text

        # 将子节点压入栈（注意顺序：为了保持与递归相同的遍历顺序，可以逆序压入）
        # 但对宏提取而言，顺序无关紧要，所以直接 extend 即可
        stack.extend(reversed(node.children))

    return macros


# (在 create_common_h.py 中)

def extract_enums_from_file_ts(file_content_bytes: bytes) -> Set[str]:
    """
    【最终版，遵循用户思路】通过自顶向下的递归遍历，精确提取 enum 定义，并防止重复提取。

    该算法严格遵循以下逻辑：
    1. 优先寻找 `typedef` 语句，检查其内部是否包含 enum 定义。如果是，则提取整个 typedef 语句并停止对该分支的深入。
    2. 如果不是 typedef，再寻找 `declaration` 语句，检查其内部是否包含 enum 定义。如果是，则提取整个 declaration 语句并停止深入。
    3. 这种“尽早捕获并返回”的策略，从根本上杜绝了对同一 enum 的重复提取。
    """
    enums = set()
    tree = c_parser.parse(file_content_bytes)

    # 辅助函数：递归检查一个节点内部是否包含一个真正的 enum 定义体
    def contains_enum_definition(start_node):
        if start_node.type == 'enum_specifier':
            # 检查是否有 {...} 定义体 (enumerator_list)
            return any(child.type == 'enumerator_list' for child in start_node.children)

        # 递归检查所有子节点
        for child in start_node.children:
            if contains_enum_definition(child):
                return True
        return False

    # 主递归函数：自顶向下查找并提取
    def find_and_extract_enums(node):

        # 步骤 1: 优先处理 typedef 节点
        if node.type == 'type_definition':
            if contains_enum_definition(node):
                enum_text = node.text.decode('utf-8', errors='ignore')
                if not enum_text.strip().endswith(';'):
                    enum_text += ';'
                enums.add(enum_text)

                # 【关键】处理完后立刻返回，不再深入此节点的子节点
                return

        # 步骤 2: 如果不是 typedef，再处理 declaration 节点
        elif node.type == 'enum_specifier':
            # print(node.text.decode('utf-8', errors='ignore'))
            if contains_enum_definition(node):
                enum_text = node.text.decode('utf-8', errors='ignore')
                if not enum_text.strip().endswith(';'):
                    enum_text += ';'
                enums.add(enum_text)

                # 【关键】处理完后立刻返回，不再深入此节点的子节点
                return

        # 步骤 3: 如果当前节点未被处理，则继续对其子节点进行递归
        for child in node.children:
            find_and_extract_enums(child)

    # 从根节点开始执行
    find_and_extract_enums(tree.root_node)
    return enums


# --- Main Orchestrator ---

def main(root_dir: str, output_dir: str):
    # ... (前面的代码保持不变) ...

    print(f"开始扫描目录: {root_dir}")

    # 【修改 1】 all_macros 改为字典，用于按“名”去重
    all_macros = {}
    all_enums = set()

    source_files = list(find_source_files(root_dir))
    # ... (中间代码保持不变) ...

    for file_path in source_files:
        print(f"  -> 正在处理: {file_path}")
        try:
            with open(file_path, 'rb') as f:
                content_bytes = f.read()

            # 【修改 2】 处理宏提取的字典更新
            # update() 方法会自动覆盖相同的 Key (宏名)，从而实现去重
            # 如果你希望保留“第一次”出现的值而不是“最后一次”，可以使用 setdefault 或 if not in 判断
            file_macros = extract_macros_from_file_ts(content_bytes)
            all_macros.update(file_macros)

            # 枚举保持原样 (Set)
            all_enums.update(extract_enums_from_file_ts(content_bytes))

        except IOError as e:
            print(f"警告: 无法读取文件 {file_path}: {e}，已跳过。")
            continue

    # ... (中间代码保持不变) ...

    # --- File Writing ---
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'common.h')

    # 【修改 3】 将字典的 Values 转回列表进行排序
    sorted_macros = sorted(list(all_macros.values()))
    sorted_enums = sorted(list(all_enums))

    print(sorted_enums)

    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            # 写入文件头
            f.write("/**\n")
            f.write(" * @file common.h\n")
            f.write(" * @brief 自动提取的项目全局宏和枚举定义\n")
            f.write(
                f" * @note 此文件由 create_common_h.py 脚本自动生成于 {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(" */\n\n")

            # 写入头文件保护
            f.write("#ifndef AUTO_GENERATED_COMMON_H\n")
            f.write("#define AUTO_GENERATED_COMMON_H\n\n")

            # 写入宏定义部分
            if sorted_macros:
                f.write("/* --- 自动提取的宏定义 (MACROS) --- */\n\n")
                for macro in sorted_macros:
                    f.write(macro + "\n\n")

            # 写入枚举定义部分
            if sorted_enums:
                f.write("/* --- 自动提取的枚举定义 (ENUMS) --- */\n\n")
                for enum in sorted_enums:
                    f.write(enum + "\n\n")

            # 关闭头文件保护
            f.write("#endif // AUTO_GENERATED_COMMON_H\n")

        print("\n" + "=" * 50)
        print("🎉 提取成功!")
        print(f"共找到 {len(sorted_macros)} 个唯一的宏和 {len(sorted_enums)} 个唯一的枚举。")
        print(f"结果已保存到: {os.path.abspath(output_path)}")
        print("=" * 50)

    except IOError as e:
        print(f"错误: 无法写入输出文件 {output_path}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="使用 tree-sitter 从 C/C++ 源文件中提取所有宏和枚举定义，并生成一个 common.h 文件。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "root_dir",
        help="要扫描的源文件根目录。"
    )
    parser.add_argument(
        "-o", "--output_dir",
        default=".",
        help="用于存放生成的 common.h 的输出目录 (默认为当前目录)。"
    )

    args = parser.parse_args()
    main(args.root_dir, args.output_dir)