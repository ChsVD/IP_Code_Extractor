# test_macro_extraction.py

import os
import json
from pathlib import Path

# 假设你的工具函数在 your_tool.py 中
from create_common_h import extract_macros_from_file_ts


def test_extract_macros():
    # 路径设置
    test_dir = Path("./test_project")
    output_dir = Path("./output")
    input_file = test_dir / "macro_test.h"
    output_file = output_dir / "extracted_macros.json"

    # 确保目录存在
    output_dir.mkdir(exist_ok=True)

    # 读取测试文件
    with open(input_file, "rb") as f:
        content = f.read()

    # 调用工具函数
    macros = extract_macros_from_file_ts(content)

    # 写入输出（便于人工检查）
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(macros, f, indent=2, ensure_ascii=False)

    # 断言关键宏是否存在
    expected_keys = {
        "MAX_SIZE",
        "PI",
        "DEBUG_MODE",
        "SQUARE",
        "MIN",
        "OUTER",
        "INNER",
        "VERSION",
        "MULTILINE"
    }

    assert set(macros.keys()) == expected_keys, f"Missing or extra macros: {set(macros.keys()) ^ expected_keys}"

    # 验证部分宏内容
    assert macros["MAX_SIZE"] == "#define MAX_SIZE 1024"
    assert "SQUARE(x)" in macros["SQUARE"]
    assert "do {" in macros["MULTILINE"]

    print("✅ 宏提取测试通过！")
    print(f"输出已保存至: {output_file.resolve()}")


if __name__ == "__main__":
    test_extract_macros()