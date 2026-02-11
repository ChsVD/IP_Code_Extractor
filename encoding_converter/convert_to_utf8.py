# convert_to_utf8.py

import argparse
from encoding_converter_lib import convert_directory_encoding_inplace

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="【预处理】原地将指定目录下的 .c/.h 文件编码从 GB2312 转换为 UTF-8。",
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument(
        "project_directory",
        help="要处理的项目根目录的路径。\n此目录下的文件将被直接修改。"
    )

    args = parser.parse_args()

    # 调用核心函数，执行 GB2312 -> UTF-8 的转换
    convert_directory_encoding_inplace(
        target_dir=args.project_directory,
        from_encoding='GB2312',
        to_encoding='UTF-8'
    )