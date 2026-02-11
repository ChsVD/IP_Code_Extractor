import os
import argparse


def export_python_files_to_txt(directory, output_file):
    """
    搜索指定目录及其子目录中的所有.py文件，并将它们的内容合并到一个txt文件中。

    :param directory: 要搜索的根目录路径。
    :param output_file: 输出的txt文件名。
    """
    # 检查输入目录是否存在
    if not os.path.isdir(directory):
        print(f"错误：目录 '{directory}' 不存在。")
        return

    try:
        # 使用 'w' 模式打开文件，如果文件已存在则会覆盖。使用 utf-8 编码。
        with open(output_file, 'w', encoding='utf-8') as outfile:
            print(f"正在扫描 '{directory}' 目录...")
            file_count = 0

            # os.walk() 会递归地遍历目录树
            for root, dirs, files in os.walk(directory):
                for filename in files:
                    # 检查文件扩展名是否为 .py
                    if filename.endswith('.py'):
                        file_path = os.path.join(root, filename)
                        file_count += 1

                        print(f"  -> 正在添加: {file_path}")

                        # 写入一个清晰的分隔符和文件名头
                        outfile.write('=' * 80 + '\n')
                        outfile.write(f"文件路径: {file_path}\n")
                        outfile.write('=' * 80 + '\n\n')

                        try:
                            # 读取.py文件的内容并写入输出文件
                            with open(file_path, 'r', encoding='utf-8') as infile:
                                outfile.write(infile.read())

                            # 在文件内容后添加两个换行符，以获得更好的可读性
                            outfile.write('\n\n')
                        except Exception as e:
                            # 如果某个文件读取失败，则记录错误并继续
                            error_message = f"*** 无法读取文件 {file_path}: {e} ***\n\n"
                            print(error_message)
                            outfile.write(error_message)

            if file_count > 0:
                print(f"\n成功！共 {file_count} 个 .py 文件的内容已输出到 '{output_file}'。")
            else:
                print(f"在 '{directory}' 目录中没有找到任何 .py 文件。")

    except IOError as e:
        print(f"错误：无法写入到文件 '{output_file}': {e}")
    except Exception as e:
        print(f"发生未知错误: {e}")


if __name__ == '__main__':
    # 创建命令行参数解析器
    parser = argparse.ArgumentParser(
        description="将一个目录中所有 .py 文件的代码合并到一个 .txt 文件中。"
    )

    # 添加 'directory' 参数，'. ' 表示当前目录
    parser.add_argument(
        'directory',
        type=str,
        nargs='?',
        default='.',
        help="要扫描的目录路径 (默认为当前目录)。"
    )

    # 添加 'output' 参数
    parser.add_argument(
        '-o', '--output',
        type=str,
        default='combined_code.txt',
        help="输出的 txt 文件名 (默认为 'combined_code.txt')。"
    )

    args = parser.parse_args()

    # 使用解析出的参数调用主函数
    export_python_files_to_txt(args.directory, args.output)