# tools_ts.py
import os
import sys
import argparse
from typing import Set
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


def extract_all_identifiers_ts(function_code: str) -> Set[str]:
    """
    【无 Query 版】使用纯递归 AST 遍历，从函数代码字符串中提取所有标识符。

    此版本兼容所有 py-tree-sitter 库。
    """
    identifiers = set()
    tree = c_parser.parse(function_code.encode('utf8'))

    def recursive_visitor_ts(node):
        # 1. 检查当前节点是否是标识符
        if node.type == 'identifier':
            # 2. 进行一些简单的过滤，排除掉明显不是变量引用的情况
            parent_type = node.parent.type if node.parent else ''

            # 过滤掉函数名、类型名、goto标签等
            if parent_type not in (
                    'function_declarator',  # e.g., int my_func(...)
                    'type_identifier',  # e.g., MyStruct var;
                    'field_identifier',  # e.g., struct S { int field; };
                    'statement_identifier'  # for goto labels
            ):
                identifiers.add(node.text.decode('utf8'))

        # 3. 递归访问所有子节点
        for child in node.children:
            recursive_visitor_ts(child)

    recursive_visitor_ts(tree.root_node)
    return identifiers