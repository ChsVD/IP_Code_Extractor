import os
import shutil
import argparse


def flatten_files(source_dir, destination_dir):
    """
    递归地将源目录中的 .c 和 .h 文件复制到目标目录，并处理重名文件。

    参数:
    source_dir (str): 要搜索的源文件夹路径。
    destination_dir (str): 用于存放所有 .c 和 .h 文件的目标文件夹路径。
    """

    # --- 1. 检查路径有效性 ---
    if not os.path.isdir(source_dir):
        print(f"错误：源文件夹 '{source_dir}' 不存在或不是一个有效的目录。")
        return

    # --- 2. 如果目标文件夹不存在，则创建它 ---
    try:
        os.makedirs(destination_dir, exist_ok=True)
        print(f"目标文件夹 '{destination_dir}' 已确认存在。")
    except OSError as e:
        print(f"错误：无法创建目标文件夹 '{destination_dir}'。原因: {e}")
        return

    # 用于记录已复制到目标文件夹的文件名，以处理重名问题
    copied_filenames = set()

    # --- 3. 递归遍历源文件夹 ---
    print(f"\n开始从 '{source_dir}' 搜索 .c 和 .h 文件...")
    for root, _, files in os.walk(source_dir):
        for filename in files:
            # --- 4. 检查文件扩展名 ---
            if filename.endswith('.c') or filename.endswith('.h'):
                source_file_path = os.path.join(root, filename)

                # --- 5. 处理潜在的重名文件 ---
                target_filename = filename
                counter = 1
                # 分离文件名和扩展名，以便插入后缀
                name_part, extension_part = os.path.splitext(target_filename)

                # 如果目标文件夹中已存在同名文件，则生成新的文件名
                while target_filename in copied_filenames:
                    target_filename = f"{name_part}_{counter}{extension_part}"
                    counter += 1

                destination_file_path = os.path.join(destination_dir, target_filename)

                # --- 6. 执行文件复制 ---
                try:
                    shutil.copy2(source_file_path, destination_file_path)
                    print(f"  已复制: {source_file_path} -> {destination_file_path}")
                    # 将最终确定的文件名添加到集合中
                    copied_filenames.add(target_filename)
                except IOError as e:
                    print(f"  复制失败: {source_file_path}。原因: {e}")

    print("\n所有 .c 和 .h 文件处理完毕。")


# --- 主程序入口 ---
if __name__ == "__main__":
    # --- 7. 设置命令行参数解析 ---
    parser = argparse.ArgumentParser(
        description="将指定文件夹（包括子目录）中的所有 .c 和 .h 文件，平坦化地复制到另一个指定的目录中。",
        formatter_class=argparse.RawTextHelpFormatter  # 美化帮助信息的格式
    )

    parser.add_argument(
        "source_directory",
        type=str,
        help="要搜索的源文件夹的路径。\n脚本将递归地遍历此文件夹。"
    )

    parser.add_argument(
        "destination_directory",
        type=str,
        help="用于存放所有找到的 .c 和 .h 文件的目标文件夹路径。\n如果该文件夹不存在，脚本会自动创建。"
    )

    args = parser.parse_args()

    # --- 8. 调用核心功能函数 ---
    flatten_files(args.source_directory, args.destination_directory)