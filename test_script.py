#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV比较工具优化版文本报告功能验证脚本
重点测试按字段分组的输出格式
"""

import subprocess
import os


def run_test(test_name, command, expected_outputs=None):
    """运行测试"""
    print(f"\n{'=' * 70}")
    print(f"测试: {test_name}")
    print(f"命令: {command}")
    print(f"{'=' * 70}")

    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        print("输出:")
        print(result.stdout)

        # 检查预期输出
        if expected_outputs:
            all_found = True
            for expected in expected_outputs:
                if expected not in result.stdout:
                    print(f"✗ 验证失败: 未找到预期输出 '{expected}'")
                    all_found = False
                else:
                    print(f"✓ 验证通过: 找到预期输出 '{expected}'")
            if all_found:
                print(f"✓ 所有预期输出都已找到")

        if result.stderr:
            print("错误:")
            print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"测试失败: {str(e)}")
        return False


def test_text_format_details():
    """测试文本报告格式的详细内容"""
    print(f"\n{'=' * 70}")
    print("详细测试: 文本报告格式验证")
    print(f"{'=' * 70}")

    # 生成详细报告
    subprocess.run(
        "python csv_comparator.py employees_v1.csv employees_v2.csv --key id --report-type detailed --output text --output-file test_format",
        shell=True, capture_output=True)

    # 读取报告内容
    with open("test_format.txt", 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查关键格式要素
    checks = [
        ("字段差异分析（按字段分组）", "字段分组标题"),
        ("department:", "department字段分组"),
        ("position:", "position字段分组"),
        ("salary:", "salary字段分组"),
        ('值不同 "销售部"(file1) VS "市场部"(file) 设置的key是(id=2)', "department差异格式"),
        ('值不同 "工程师"(file1) VS "高级工程师"(file) 设置的key是(id=1)', "position差异格式"),
        ('值不同 "8000"(file1) VS "8500"(file) 设置的key是(id=1)', "salary差异格式"),
        ("##################################################", "字段分隔线"),
        ("记录存在性差异", "存在性差异标题"),
        ("仅存在于文件1 设置的key是(id=5)", "存在性差异格式1"),
        ("仅存在于文件2 设置的key是(id=6)", "存在性差异格式2")
    ]

    all_passed = True
    for check_text, description in checks:
        if check_text in content:
            print(f"✓ {description}: 找到 '{check_text}'")
        else:
            print(f"✗ {description}: 未找到 '{check_text}'")
            all_passed = False

    return all_passed


def test_multi_key_format():
    """测试多key组合的格式"""
    print(f"\n{'=' * 70}")
    print("详细测试: 多key组合格式验证")
    print(f"{'=' * 70}")

    # 生成多key报告
    subprocess.run(
        "python csv_comparator.py order_main.csv order_detail.csv --key order_id,product_id --report-type simplified --output text --output-file test_multi_key",
        shell=True, capture_output=True)

    # 读取报告内容
    with open("test_multi_key.txt", 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查多key格式
    checks = [
        ('值不同 "80.0"(file1) VS "85.0"(file) 设置的key是(order_id=1003 | product_id=4)', "多key差异格式"),
        ("仅存在于文件1 设置的key是(order_id=1004 | product_id=5)", "多key存在性格式1"),
        ("仅存在于文件2 设置的key是(order_id=1004 | product_id=8)", "多key存在性格式2")
    ]

    all_passed = True
    for check_text, description in checks:
        if check_text in content:
            print(f"✓ {description}: 找到 '{check_text}'")
        else:
            print(f"✗ {description}: 未找到 '{check_text}'")
            all_passed = False

    return all_passed


def test_simplified_format():
    """测试简化报告的格式"""
    print(f"\n{'=' * 70}")
    print("详细测试: 简化报告格式验证")
    print(f"{'=' * 70}")

    # 生成简化报告
    subprocess.run(
        "python csv_comparator.py employees_v1.csv employees_v2.csv --key id --report-type simplified --output text --output-file test_simplified_format",
        shell=True, capture_output=True)

    # 读取报告内容
    with open("test_simplified_format.txt", 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查简化报告格式
    checks = [
        ("简化报告分类标准", "简化报告分类标题"),
        ('值不同 "工程师"(file1) VS "高级工程师"(file) 设置的key是(id=1)', "简化报告差异格式"),
        ('值不同 "8000"(file1) VS "8500"(file) 设置的key是(id=1)', "简化报告数值格式"),
        ("##################################################", "简化报告分隔线")
    ]

    all_passed = True
    for check_text, description in checks:
        if check_text in content:
            print(f"✓ {description}: 找到 '{check_text}'")
        else:
            print(f"✗ {description}: 未找到 '{check_text}'")
            all_passed = False

    return all_passed


def main():
    """主测试函数"""
    print("CSV比较工具优化版文本报告功能验证测试")
    print("=" * 70)

    # 测试1：详细报告格式
    test1 = run_test(
        "详细报告格式验证",
        "python csv_comparator.py employees_v1.csv employees_v2.csv --key id --report-type detailed --output text | grep -A 20 '字段差异分析'",
        expected_outputs=["department:", "position:", "salary:", "值不同", "设置的key是"]
    )

    # 测试2：简化报告格式
    test2 = run_test(
        "简化报告格式验证",
        "python csv_comparator.py employees_v1.csv employees_v2.csv --key id --report-type simplified --output text | grep -A 15 '字段差异分析'",
        expected_outputs=["position:", "salary:", "值不同", "设置的key是"]
    )

    # 测试3：多key格式
    test3 = run_test(
        "多key组合格式验证",
        "python csv_comparator.py order_main.csv order_detail.csv --key order_id,product_id --report-type simplified --output text | grep -A 10 '字段差异分析'",
        expected_outputs=["price:", "值不同", "order_id=1003 | product_id=4"]
    )

    # 测试4：详细格式验证
    test4 = test_text_format_details()

    # 测试5：多key格式详细验证
    test5 = test_multi_key_format()

    # 测试6：简化报告格式详细验证
    test6 = test_simplified_format()

    # 显示测试结果摘要
    print(f"\n{'=' * 70}")
    print("测试结果摘要")
    print(f"测试1（详细报告格式）: {'通过' if test1 else '失败'}")
    print(f"测试2（简化报告格式）: {'通过' if test2 else '失败'}")
    print(f"测试3（多key格式）: {'通过' if test3 else '失败'}")
    print(f"测试4（详细格式验证）: {'通过' if test4 else '失败'}")
    print(f"测试5（多key格式验证）: {'通过' if test5 else '失败'}")
    print(f"测试6（简化报告验证）: {'通过' if test6 else '失败'}")

    all_passed = test1 and test2 and test3 and test4 and test5 and test6
    print(f"\n总体结果: {'所有测试通过！🎉' if all_passed else '部分测试失败！'}")

    # 清理测试文件
    print(f"\n清理测试文件...")
    for file_pattern in ['test_*.txt', 'employees_*.csv', 'order_*.csv']:
        subprocess.run(f"rm -f {file_pattern}", shell=True)
    print("测试完成！")


if __name__ == '__main__':
    main()