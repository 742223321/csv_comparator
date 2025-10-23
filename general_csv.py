#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成用于测试简化报告功能的CSV文件
包含各种类型的差异情况
"""

import pandas as pd
import numpy as np

# 创建测试文件A和B，包含多种差异类型
# 文件A：测试数据
test_data_a = {
    'id': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    'name': ['张三', '李四', '王五', '赵六', '钱七', '孙八', '周九', '吴十', '郑十一', '王十二'],
    'age': [25, 30, 35, 40, 45, 50, 55, 60, 65, 70],
    'salary': [5000, 6000, 7000, 8000, 9000, 10000, 11000, 12000, 13000, 14000],
    'bonus': [0, 1000, 2000, -500, 1500, 0, 2500, -1000, 3000, 0],
    'department': ['技术部', '销售部', '技术部', '财务部', '销售部', '技术部', '财务部', '销售部', '技术部', '人事部'],
    'email': ['zhangsan@company.com', 'lisi@company.com', 'wangwu@company.com',
              'zhaoliu@company.com', 'qianqi@company.com', 'sunba@company.com',
              'zhoujiu@company.com', 'wushi@company.com', 'zhengshiyi@company.com', 'wangshier@company.com'],
    'address': ['北京市朝阳区', '上海市浦东新区', '广州市天河区', '深圳市南山区', '杭州市西湖区',
                '南京市玄武区', '武汉市洪山区', '成都市锦江区', '西安市雁塔区', '重庆市渝中区']
}

# 文件B：修改后的数据，包含各种差异类型
test_data_b = {
    'id': [1, 2, 3, 4, 5, 6, 7, 8, 11, 12],  # 缺少9,10，新增11,12
    'name': ['张三', '李四', '王五', '赵六', '钱七', '孙八', '周九', '吴十', '陈十三', '褚十四'],
    'age': [25, 31, 35, 41, 45, 51, 55, 61, 75, 80],  # 部分年龄有变化
    'salary': [5000, 6500, 7000, 8500, 9000, 10500, 11000, 12500, 15000, 16000],  # 部分薪资有变化
    'bonus': [1000, 1000, 0, 500, 1500, 2000, 2500, 1000, 3000, -500],  # 包含0 vs 非0，正负变化
    'department': ['技术部', '销售部', '技术部', '财务部', '销售部', '技术部', '财务部', '销售部', '技术部', '人事部'],
    'email': ['zhangsan@company.com', 'lisi@company.org', 'wangwu@company.com.cn',
              'zhaoliu@company.com', 'qianqi@company.org', 'sunba@company.com',
              'zhoujiu@company.org', 'wushi@company.com', 'chenshisan@company.com', 'chushisi@company.com'],  # 部分邮箱域名变化
    'address': ['北京市朝阳区', '上海市浦东新区', '广州市天河区', '深圳市南山区', '杭州市西湖区',
                '南京市玄武区', '武汉市洪山区', '成都市锦江区', '苏州市姑苏区', '无锡市梁溪区']
}

# 保存文件
pd.DataFrame(test_data_a).to_csv('test_data_a.csv', index=False, encoding='utf-8-sig')
pd.DataFrame(test_data_b).to_csv('test_data_b.csv', index=False, encoding='utf-8-sig')

print("测试文件生成完成：")
print("1. test_data_a.csv - 原始测试数据")
print("2. test_data_b.csv - 修改后的测试数据")

# 显示文件内容预览
print("\n文件内容预览：")
print("\ntest_data_a.csv:")
df_a = pd.read_csv('test_data_a.csv')
print(df_a.head())

print("\ntest_data_b.csv:")
df_b = pd.read_csv('test_data_b.csv')
print(df_b.head())

# 说明差异类型
print("\n" + "="*60)
print("测试数据包含的差异类型：")
print("="*60)
print("数值类型差异：")
print("  1. 0值 vs 非0值：bonus列中的0和非0变化")
print("  2. 负数 vs 正数：bonus列中的正负变化")
print("  3. 单纯数值不匹配：age、salary列的变化")
print("\n字符串类型差异：")
print("  4. 部分匹配：email列的域名变化（@company.com ↔ @company.org）")
print("\n记录存在性差异：")
print("  5. 仅在文件A中：id=9,10")
print("  6. 仅在文件B中：id=11,12")
print("="*60)