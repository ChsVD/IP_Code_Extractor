# convert_to_gb2312.py

import argparse
from encoding_converter_lib import convert_directory_encoding_inplace

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="【后处理】原地将指定目录下的 .c/.h 文件编码从 UTF-8 转换回 GB2312。",
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument(
        "project_directory",
        help="要处理的项目根目录的路径。\n此目录下的文件将被直接修改。"
    )

    args = parser.parse_args()

    # 调用核心函数，执行 UTF-8 -> GB2312 的转换
    convert_directory_encoding_inplace(
        target_dir=args.project_directory,
        from_encoding='UTF-8',
        to_encoding='GB2312'
    )