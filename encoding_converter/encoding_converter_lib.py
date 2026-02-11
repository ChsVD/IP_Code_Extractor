# encoding_converter_lib.py

import os
import subprocess


def convert_directory_encoding_inplace(target_dir, from_encoding, to_encoding):
    """
    原地覆盖地转换指定目录下所有 .c 和 .h 文件的编码。

    警告：此操作会直接修改原始文件，请务必提前备份！

    Args:
        target_dir (str): 要进行编码转换的根目录。
        from_encoding (str): 文件的原始编码。
        to_encoding (str): 要转换的目标编码。

    Returns:
        bool: 如果所有文件都成功转换，则返回 True，否则返回 False。
    """

    if not os.path.isdir(target_dir):
        print(f"错误：目录 '{target_dir}' 不存在或不是一个有效的目录。")
        return False

    print(f"\n警告：即将原地将 '{target_dir}' 目录下的 .c/.h 文件从 {from_encoding} 转换为 {to_encoding}。")
    print("此操作不可逆，请确保您已备份！")
    try:
        input("按 Enter 键继续，或按 Ctrl+C 取消...")
    except KeyboardInterrupt:
        print("\n操作已取消。")
        return False

    print(f"开始转换...")
    conversion_errors = []

    for root, _, files in os.walk(target_dir):
        for filename in files:
            if filename.endswith(('.c', '.h')):
                file_path = os.path.join(root, filename)
                temp_file_path = f"{file_path}.tmp"

                command = [
                    'iconv', '-f', from_encoding, '-t', to_encoding,
                    '-o', temp_file_path, file_path
                ]

                try:
                    subprocess.run(
                        command,
                        check=True,
                        capture_output=True,
                        text=True
                    )
                    os.replace(temp_file_path, file_path)
                    print(f"  成功: {file_path}")

                except FileNotFoundError:
                    print("错误：'iconv' 命令未找到。请确保它已安装并在您的 PATH 中。")
                    return False
                except subprocess.CalledProcessError as e:
                    print(f"  失败: {file_path}。错误: {e.stderr.strip()}")
                    conversion_errors.append(file_path)
                    if os.path.exists(temp_file_path):
                        os.remove(temp_file_path)

    if conversion_errors:
        print("\n转换过程中出现错误，以下文件可能转换失败：")
        for f in conversion_errors:
            print(f"- {f}")
        return False
    else:
        print(f"\n目录 '{target_dir}' 的编码转换已全部完成。")
        return True