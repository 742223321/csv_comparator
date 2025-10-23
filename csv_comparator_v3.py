#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV文件比较工具
支持基于key字段的智能匹配和逐列比较
支持一对多匹配场景
支持列特征分析
支持简化报告和详细报告
"""

import pandas as pd
import numpy as np
import argparse
import json
from datetime import datetime
import os
from collections import Counter
import difflib


class CSVComparator:
    def __init__(self):
        self.df1 = None
        self.df2 = None
        self.key_columns = None
        self.comparison_results = []
        self.column_analysis = {
            'file1': {},
            'file2': {}
        }
        self.columns_to_skip = []
        self.report_type = 'detailed'  # 'detailed' or 'simplified'
        self.simplified_categories = {
            'numeric_zero_vs_nonzero': [],
            'numeric_negative_vs_positive': [],
            'numeric_value_mismatch': [],
            'string_partial_match': []
        }

    def load_csv(self, file_path, encoding='utf-8'):
        """加载CSV文件"""
        try:
            df = pd.read_csv(file_path, encoding=encoding)
            print(f"成功加载文件: {file_path}")
            print(f"数据形状: {df.shape}")
            print(f"列名: {list(df.columns)}")
            return df
        except Exception as e:
            print(f"加载文件失败 {file_path}: {str(e)}")
            raise

    def set_key_columns(self, key_columns):
        """设置key字段"""
        self.key_columns = key_columns
        print(f"设置key字段: {key_columns}")

    def validate_key_columns(self):
        """验证key字段是否存在于两个DataFrame中"""
        if self.key_columns is None:
            raise ValueError("请先设置key字段")

        for df, name in [(self.df1, "文件1"), (self.df2, "文件2")]:
            missing_keys = [key for key in self.key_columns if key not in df.columns]
            if missing_keys:
                raise ValueError(f"{name} 缺少key字段: {missing_keys}")

    def sort_by_key(self):
        """按照key字段排序"""
        if self.key_columns is not None:
            self.df1 = self.df1.sort_values(by=self.key_columns).reset_index(drop=True)
            self.df2 = self.df2.sort_values(by=self.key_columns).reset_index(drop=True)
            print("已按key字段排序")

    def analyze_columns(self):
        """在join之前分析每一列的特征"""
        print("\n开始列特征分析...")

        # 分析文件1的列
        for col in self.df1.columns:
            if col in self.key_columns:
                continue

            values = self.df1[col].dropna()
            unique_values = values.unique()
            value_counts = Counter(values)

            # 尝试识别数据类型
            data_type = 'string'
            try:
                # 尝试转换为数值类型
                pd.to_numeric(values)
                data_type = 'numeric'
            except (ValueError, TypeError):
                pass

            analysis = {
                'total_rows': len(self.df1),
                'non_null_count': len(values),
                'null_count': len(self.df1) - len(values),
                'unique_count': len(unique_values),
                'unique_values': [self._convert_to_python_type(v) for v in unique_values[:10]],  # 只显示前10个
                'is_single_value': len(unique_values) == 1,
                'dominant_value': self._convert_to_python_type(unique_values[0]) if len(unique_values) > 0 else None,
                'dominant_count': value_counts.get(unique_values[0], 0) if len(unique_values) > 0 else 0,
                'dominant_percentage': (value_counts.get(unique_values[0], 0) / len(values) * 100) if len(
                    values) > 0 else 0,
                'data_type': data_type
            }

            self.column_analysis['file1'][col] = analysis

        # 分析文件2的列
        for col in self.df2.columns:
            if col in self.key_columns:
                continue

            values = self.df2[col].dropna()
            unique_values = values.unique()
            value_counts = Counter(values)

            # 尝试识别数据类型
            data_type = 'string'
            try:
                # 尝试转换为数值类型
                pd.to_numeric(values)
                data_type = 'numeric'
            except (ValueError, TypeError):
                pass

            analysis = {
                'total_rows': len(self.df2),
                'non_null_count': len(values),
                'null_count': len(self.df2) - len(values),
                'unique_count': len(unique_values),
                'unique_values': [self._convert_to_python_type(v) for v in unique_values[:10]],  # 只显示前10个
                'is_single_value': len(unique_values) == 1,
                'dominant_value': self._convert_to_python_type(unique_values[0]) if len(unique_values) > 0 else None,
                'dominant_count': value_counts.get(unique_values[0], 0) if len(unique_values) > 0 else 0,
                'dominant_percentage': (value_counts.get(unique_values[0], 0) / len(values) * 100) if len(
                    values) > 0 else 0,
                'data_type': data_type
            }

            self.column_analysis['file2'][col] = analysis

        # 识别需要跳过比较的列
        self._identify_columns_to_skip()

        print("列特征分析完成")

    def _identify_columns_to_skip(self):
        """识别需要跳过比较的列"""
        common_columns = set(self.df1.columns) & set(self.df2.columns)
        non_key_columns = [col for col in common_columns if col not in self.key_columns]

        for col in non_key_columns:
            analysis1 = self.column_analysis['file1'].get(col, {})
            analysis2 = self.column_analysis['file2'].get(col, {})

            # 场景1: A文件该列只有一个值，但B文件有多个值
            if analysis1.get('is_single_value', False) and analysis2.get('unique_count', 0) > 1:
                self.columns_to_skip.append({
                    'column': col,
                    'reason': 'file1_single_value_file2_multiple_values',
                    'file1_value': analysis1.get('dominant_value'),
                    'file2_unique_count': analysis2.get('unique_count')
                })
            # 场景2: A和B文件该列都只有一个值，但值不相等
            elif (analysis1.get('is_single_value', False) and
                  analysis2.get('is_single_value', False) and
                  analysis1.get('dominant_value') != analysis2.get('dominant_value')):
                self.columns_to_skip.append({
                    'column': col,
                    'reason': 'both_single_value_but_different',
                    'file1_value': analysis1.get('dominant_value'),
                    'file2_value': analysis2.get('dominant_value')
                })

    def compare_files(self, file1_path, file2_path, key_columns, report_type='detailed',
                      encoding1='utf-8', encoding2='utf-8'):
        """比较两个CSV文件"""
        self.report_type = report_type

        # 加载文件
        self.df1 = self.load_csv(file1_path, encoding1)
        self.df2 = self.load_csv(file2_path, encoding2)

        # 设置key字段
        self.set_key_columns(key_columns)

        # 验证key字段
        self.validate_key_columns()

        # 列特征分析
        self.analyze_columns()

        # 按key排序
        self.sort_by_key()

        # 执行比较
        self._perform_comparison()

        # 如果是简化报告，筛选结果
        if self.report_type == 'simplified':
            self._simplify_results()

        return self.comparison_results

    def _perform_comparison(self):
        """执行实际的比较逻辑"""
        print("\n开始执行文件比较...")

        # 创建key的字符串表示，用于匹配
        def create_key_string(df):
            return df[self.key_columns].astype(str).agg('|'.join, axis=1)

        self.df1['_key_string'] = create_key_string(self.df1)
        self.df2['_key_string'] = create_key_string(self.df2)

        # 获取所有唯一的key
        all_keys = set(self.df1['_key_string'].unique()) | set(self.df2['_key_string'].unique())

        comparison_count = 0

        for key_str in sorted(all_keys):
            # 获取两个文件中具有相同key的所有记录
            df1_matches = self.df1[self.df1['_key_string'] == key_str].copy()
            df2_matches = self.df2[self.df2['_key_string'] == key_str].copy()

            if df1_matches.empty and df2_matches.empty:
                continue

            # 处理一对多的情况
            max_matches = max(len(df1_matches), len(df2_matches))

            for i in range(max_matches):
                # 获取当前要比较的记录
                row1 = df1_matches.iloc[i % len(df1_matches)] if not df1_matches.empty else None
                row2 = df2_matches.iloc[i % len(df2_matches)] if not df2_matches.empty else None

                comparison_result = self._compare_single_pair(row1, row2, key_str, i)
                if comparison_result:
                    self.comparison_results.append(comparison_result)
                    comparison_count += 1

        print(f"完成比较，共找到 {comparison_count} 个差异项")

    def _simplify_results(self):
        """生成简化报告，筛选代表性的差异"""
        print("\n生成简化报告...")

        # 重置分类
        self.simplified_categories = {
            'numeric_zero_vs_nonzero': [],
            'numeric_negative_vs_positive': [],
            'numeric_value_mismatch': [],
            'string_partial_match': []
        }

        # 遍历所有比较结果，进行分类
        for result in self.comparison_results:
            if result['status'] != 'both_exist' or not result['differences']:
                continue

            for diff in result['differences']:
                col = diff['column']
                val1 = diff['file1_value']
                val2 = diff['file2_value']

                # 检查列的数据类型
                col_analysis1 = self.column_analysis['file1'].get(col, {})
                col_analysis2 = self.column_analysis['file2'].get(col, {})
                data_type = col_analysis1.get('data_type', 'string')

                if data_type == 'numeric':
                    self._categorize_numeric_diff(result, diff, val1, val2)
                else:
                    self._categorize_string_diff(result, diff, val1, val2)

        # 为每个分类选择一条代表性记录
        simplified_results = []

        # 添加数值类型的代表性差异
        for category in ['numeric_zero_vs_nonzero', 'numeric_negative_vs_positive', 'numeric_value_mismatch']:
            if self.simplified_categories[category]:
                # 选择第一条记录作为代表
                representative = self.simplified_categories[category][0]
                simplified_results.append(representative)

        # 添加字符串类型的代表性差异
        if self.simplified_categories['string_partial_match']:
            # 选择匹配度最高的记录
            best_match = max(self.simplified_categories['string_partial_match'],
                             key=lambda x: x.get('similarity_score', 0))
            simplified_results.append(best_match)

        # 添加仅存在于一个文件中的记录（各取一条）
        only_in_file1 = [r for r in self.comparison_results if r['status'] == 'only_in_file1']
        only_in_file2 = [r for r in self.comparison_results if r['status'] == 'only_in_file2']

        if only_in_file1:
            simplified_results.append(only_in_file1[0])
        if only_in_file2:
            simplified_results.append(only_in_file2[0])

        # 更新比较结果为简化版本
        self.comparison_results = simplified_results
        print(f"简化报告生成完成，保留了 {len(simplified_results)} 条代表性差异")

    def _categorize_numeric_diff(self, result, diff, val1, val2):
        """分类数值类型的差异"""
        try:
            num1 = float(val1) if val1 is not None else None
            num2 = float(val2) if val2 is not None else None

            if num1 is not None and num2 is not None:
                # 情况1: A为0，B不为0 或反之
                if (num1 == 0 and num2 != 0) or (num2 == 0 and num1 != 0):
                    if not self.simplified_categories['numeric_zero_vs_nonzero']:
                        self.simplified_categories['numeric_zero_vs_nonzero'].append({
                            **result,
                            'representative_category': 'numeric_zero_vs_nonzero',
                            'representative_diff': diff
                        })
                # 情况2: A为负数，B为正数 或反之
                elif (num1 < 0 and num2 > 0) or (num2 < 0 and num1 > 0):
                    if not self.simplified_categories['numeric_negative_vs_positive']:
                        self.simplified_categories['numeric_negative_vs_positive'].append({
                            **result,
                            'representative_category': 'numeric_negative_vs_positive',
                            'representative_diff': diff
                        })
                # 情况3: 单纯的值不一致
                else:
                    if not self.simplified_categories['numeric_value_mismatch']:
                        self.simplified_categories['numeric_value_mismatch'].append({
                            **result,
                            'representative_category': 'numeric_value_mismatch',
                            'representative_diff': diff
                        })
        except (ValueError, TypeError):
            # 无法转换为数值，当作字符串处理
            self._categorize_string_diff(result, diff, val1, val2)

    def _categorize_string_diff(self, result, diff, val1, val2):
        """分类字符串类型的差异"""
        if val1 is not None and val2 is not None and isinstance(val1, str) and isinstance(val2, str):
            # 计算字符串相似度
            similarity = difflib.SequenceMatcher(None, val1, val2).ratio()

            # 相似度大于0.5认为是部分匹配
            if similarity > 0.5:
                self.simplified_categories['string_partial_match'].append({
                    **result,
                    'representative_category': 'string_partial_match',
                    'representative_diff': diff,
                    'similarity_score': similarity
                })

    def _convert_to_python_type(self, value):
        """将numpy类型转换为Python原生类型"""
        if pd.isna(value):
            return None
        elif isinstance(value, np.integer):
            return int(value)
        elif isinstance(value, np.floating):
            return float(value)
        elif isinstance(value, np.ndarray):
            return value.tolist()
        else:
            return value

    def _compare_single_pair(self, row1, row2, key_str, match_index):
        """比较一对记录"""
        result = {
            'key_string': key_str,
            'match_index': match_index,
            'differences': [],
            'skipped_columns': []
        }

        # 获取key值
        key_values = {}
        if row1 is not None:
            key_values['file1'] = {key: self._convert_to_python_type(row1[key]) for key in self.key_columns}
        if row2 is not None:
            key_values['file2'] = {key: self._convert_to_python_type(row2[key]) for key in self.key_columns}
        result['key_values'] = key_values

        # 检查记录存在性
        if row1 is None:
            result['status'] = 'only_in_file2'
            result['message'] = f"记录仅存在于文件2中"
            return result
        elif row2 is None:
            result['status'] = 'only_in_file1'
            result['message'] = f"记录仅存在于文件1中"
            return result

        result['status'] = 'both_exist'

        # 获取所有非key字段进行比较
        non_key_columns1 = [col for col in self.df1.columns
                            if col not in self.key_columns and col != '_key_string']
        non_key_columns2 = [col for col in self.df2.columns
                            if col not in self.key_columns and col != '_key_string']

        # 确保两个文件有相同的非key字段
        all_non_key_columns = set(non_key_columns1) | set(non_key_columns2)

        for col in sorted(all_non_key_columns):
            # 检查是否需要跳过该列的比较
            skip_info = next((info for info in self.columns_to_skip if info['column'] == col), None)
            if skip_info:
                result['skipped_columns'].append(skip_info)
                continue

            val1 = self._convert_to_python_type(row1[col]) if col in row1 else None
            val2 = self._convert_to_python_type(row2[col]) if col in row2 else None

            # 处理NaN值比较
            if val1 is None and val2 is None:
                continue
            elif val1 is None or val2 is None:
                result['differences'].append({
                    'column': col,
                    'file1_value': val1,
                    'file2_value': val2,
                    'difference_type': 'one_none'
                })
            elif str(val1) != str(val2):
                # 尝试转换为数值进行更精确的比较
                try:
                    num1 = float(val1)
                    num2 = float(val2)
                    if not np.isclose(num1, num2):
                        result['differences'].append({
                            'column': col,
                            'file1_value': val1,
                            'file2_value': val2,
                            'difference_type': 'value_mismatch',
                            'numeric_difference': float(abs(num1 - num2))
                        })
                except (ValueError, TypeError):
                    # 非数值类型，直接字符串比较
                    result['differences'].append({
                        'column': col,
                        'file1_value': val1,
                        'file2_value': val2,
                        'difference_type': 'value_mismatch'
                    })

        return result

    def generate_report(self, output_format='json', output_file=None):
        """生成比较报告"""
        if not self.comparison_results and not self.columns_to_skip:
            print("没有发现差异，也没有需要说明的特殊列")
            return None

        report = {
            'comparison_summary': {
                'total_differences': len(self.comparison_results),
                'only_in_file1': len([r for r in self.comparison_results if r['status'] == 'only_in_file1']),
                'only_in_file2': len([r for r in self.comparison_results if r['status'] == 'only_in_file2']),
                'both_exist_with_differences': len(
                    [r for r in self.comparison_results if r['status'] == 'both_exist' and r['differences']]),
                'both_exist_no_differences': len(
                    [r for r in self.comparison_results if r['status'] == 'both_exist' and not r['differences']]),
                'report_type': self.report_type,
                'timestamp': datetime.now().isoformat()
            },
            'column_analysis_summary': {
                'total_columns_analyzed': len(self.column_analysis['file1']) + len(self.column_analysis['file2']),
                'columns_skipped_comparison': len(self.columns_to_skip),
                'skipped_columns_details': self.columns_to_skip
            },
            'detailed_results': self.comparison_results
        }

        if output_file is None:
            output_file = f"csv_comparison_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            if self.report_type == 'simplified':
                output_file += "_simplified"

        if output_format == 'json':
            output_file += '.json'
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            print(f"JSON报告已保存到: {output_file}")
        elif output_format == 'csv':
            output_file += '.csv'
            self._generate_csv_report(report, output_file)
        elif output_format == 'text':
            output_file += '.txt'
            self._generate_text_report(report, output_file)
        else:
            raise ValueError(f"不支持的输出格式: {output_format}")

        return output_file

    def _generate_csv_report(self, report, output_file):
        """生成CSV格式报告"""
        rows = []

        # 添加报告类型信息
        rows.append({
            'key': 'REPORT_INFO',
            'status': f'报告类型: {report["comparison_summary"]["report_type"].upper()}',
            'column': '',
            'file1_value': '',
            'file2_value': '',
            'difference_type': ''
        })

        # 首先添加列分析摘要
        if report['column_analysis_summary']['columns_skipped_comparison'] > 0:
            for skip_info in report['column_analysis_summary']['skipped_columns_details']:
                rows.append({
                    'key': 'COLUMN_ANALYSIS',
                    'status': 'SKIPPED_COLUMN',
                    'column': skip_info['column'],
                    'file1_value': skip_info.get('file1_value', ''),
                    'file2_value': skip_info.get('file2_value',
                                                 str(skip_info.get('file2_unique_count', '')) + ' unique values'),
                    'difference_type': skip_info['reason']
                })

        # 然后添加详细比较结果
        for result in report['detailed_results']:
            key_values = result['key_values']
            key_str = ' | '.join([f"{k}={v}" for k, v in key_values.get('file1', key_values.get('file2')).items()])

            # 如果是简化报告，添加分类信息
            category_info = ''
            if result.get('representative_category'):
                category_map = {
                    'numeric_zero_vs_nonzero': '数值0 vs 非0',
                    'numeric_negative_vs_positive': '负数 vs 正数',
                    'numeric_value_mismatch': '数值不匹配',
                    'string_partial_match': '字符串部分匹配'
                }
                category_info = f"[{category_map.get(result['representative_category'], '代表性差异')}] "

            # 添加跳过的列信息
            for skip_info in result.get('skipped_columns', []):
                rows.append({
                    'key': key_str,
                    'status': category_info + 'SKIPPED_COLUMN',
                    'column': skip_info['column'],
                    'file1_value': skip_info.get('file1_value', ''),
                    'file2_value': skip_info.get('file2_value',
                                                 str(skip_info.get('file2_unique_count', '')) + ' unique values'),
                    'difference_type': skip_info['reason']
                })

            if result['status'] == 'only_in_file1':
                rows.append({
                    'key': key_str,
                    'status': category_info + '仅在文件1中',
                    'column': '',
                    'file1_value': '',
                    'file2_value': '',
                    'difference_type': ''
                })
            elif result['status'] == 'only_in_file2':
                rows.append({
                    'key': key_str,
                    'status': category_info + '仅在文件2中',
                    'column': '',
                    'file1_value': '',
                    'file2_value': '',
                    'difference_type': ''
                })
            else:
                if result['differences']:
                    # 如果是简化报告，可能只有一个代表性差异
                    diffs_to_show = [result.get('representative_diff')] if result.get('representative_diff') else \
                    result['differences']
                    for diff in diffs_to_show:
                        rows.append({
                            'key': key_str,
                            'status': category_info + '字段不匹配',
                            'column': diff['column'],
                            'file1_value': diff['file1_value'],
                            'file2_value': diff['file2_value'],
                            'difference_type': diff['difference_type']
                        })
                else:
                    rows.append({
                        'key': key_str,
                        'status': category_info + '完全匹配',
                        'column': '',
                        'file1_value': '',
                        'file2_value': '',
                        'difference_type': ''
                    })

        df_report = pd.DataFrame(rows)
        df_report.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"CSV报告已保存到: {output_file}")

    def _generate_text_report(self, report, output_file):
        """生成文本格式报告"""
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"CSV文件比较报告 - {'简化版' if self.report_type == 'simplified' else '详细版'}\n")
            f.write("=" * 80 + "\n\n")

            # 写入报告类型信息
            f.write(f"报告类型: {'简化版' if self.report_type == 'simplified' else '详细版'}\n")
            if self.report_type == 'simplified':
                f.write("说明: 简化版报告仅展示代表性差异，每种类型取一条记录\n\n")

            # 写入列分析摘要
            col_summary = report['column_analysis_summary']
            if col_summary['columns_skipped_comparison'] > 0:
                f.write("=" * 40 + "\n")
                f.write("列特征分析摘要\n")
                f.write("=" * 40 + "\n")
                f.write(f"跳过比较的列数: {col_summary['columns_skipped_comparison']}\n\n")

                for i, skip_info in enumerate(col_summary['skipped_columns_details'], 1):
                    f.write(f"{i}. 列名: {skip_info['column']}\n")
                    if skip_info['reason'] == 'file1_single_value_file2_multiple_values':
                        f.write(
                            f"   原因: 文件1该列所有值都是 '{skip_info['file1_value']}', 文件2该列有 {skip_info['file2_unique_count']} 个不同值\n")
                    elif skip_info['reason'] == 'both_single_value_but_different':
                        f.write(
                            f"   原因: 文件1该列所有值都是 '{skip_info['file1_value']}', 文件2该列所有值都是 '{skip_info['file2_value']}', 但两个值不相等\n")
                f.write("\n")

            # 写入比较摘要信息
            summary = report['comparison_summary']
            f.write("=" * 40 + "\n")
            f.write("比较结果摘要\n")
            f.write("=" * 40 + "\n")
            f.write(f"总差异数: {summary['total_differences']}\n")
            f.write(f"仅在文件1中: {summary['only_in_file1']}\n")
            f.write(f"仅在文件2中: {summary['only_in_file2']}\n")
            f.write(f"双方都存在但有差异: {summary['both_exist_with_differences']}\n")
            f.write(f"双方都存在且完全匹配: {summary['both_exist_no_differences']}\n")
            f.write(f"比较时间: {summary['timestamp']}\n\n")

            # 如果是简化报告，说明分类标准
            if self.report_type == 'simplified':
                f.write("=" * 40 + "\n")
                f.write("简化报告分类标准\n")
                f.write("=" * 40 + "\n")
                f.write("数值类型差异:\n")
                f.write("  1. 0值 vs 非0值 - A文件为0，B文件不为0或反之\n")
                f.write("  2. 负数 vs 正数 - 数值符号相反\n")
                f.write("  3. 数值不匹配 - 其他数值差异\n")
                f.write("字符串类型差异:\n")
                f.write("  4. 部分匹配 - 字符串相似度较高(>50%)\n")
                f.write("\n")

            # 写入详细结果
            f.write("=" * 40 + "\n")
            f.write("详细差异分析\n")
            f.write("=" * 40 + "\n")

            for i, result in enumerate(report['detailed_results'], 1):
                key_values = result['key_values']
                key_display = ' | '.join(
                    [f"{k}={v}" for k, v in key_values.get('file1', key_values.get('file2')).items()])

                # 添加分类标签
                category_label = ""
                if result.get('representative_category'):
                    category_map = {
                        'numeric_zero_vs_nonzero': '[数值0 vs 非0]',
                        'numeric_negative_vs_positive': '[负数 vs 正数]',
                        'numeric_value_mismatch': '[数值不匹配]',
                        'string_partial_match': '[字符串部分匹配]'
                    }
                    category_label = category_map.get(result['representative_category'], '[代表性差异]') + ' '

                f.write(f"{i}. {category_label}Key: {key_display}\n")
                f.write(f"   状态: {self._get_status_display(result['status'])}\n")

                # 显示跳过的列
                if result.get('skipped_columns'):
                    f.write(f"   跳过的列: {len(result['skipped_columns'])}\n")
                    for skip_info in result['skipped_columns']:
                        if skip_info['reason'] == 'file1_single_value_file2_multiple_values':
                            f.write(
                                f"     {skip_info['column']}: 文件1固定为'{skip_info['file1_value']}', 文件2有多种值\n")
                        elif skip_info['reason'] == 'both_single_value_but_different':
                            f.write(
                                f"     {skip_info['column']}: 文件1='{skip_info['file1_value']}', 文件2='{skip_info['file2_value']}'\n")

                # 显示差异字段
                if result['differences']:
                    # 如果是简化报告，可能只有一个代表性差异
                    diffs_to_show = [result.get('representative_diff')] if result.get('representative_diff') else \
                    result['differences']
                    f.write(f"   差异字段: {len(diffs_to_show)}\n")
                    for diff in diffs_to_show:
                        f.write(f"     {diff['column']}:\n")
                        f.write(f"       文件1: {diff['file1_value']}\n")
                        f.write(f"       文件2: {diff['file2_value']}\n")
                        if 'numeric_difference' in diff:
                            f.write(f"       数值差异: {diff['numeric_difference']}\n")
                        # 字符串相似度
                        if result.get('similarity_score'):
                            f.write(f"       字符串相似度: {result['similarity_score']:.2%}\n")
                f.write("\n")

        print(f"文本报告已保存到: {output_file}")

    def _get_status_display(self, status):
        """获取状态的中文显示"""
        status_map = {
            'only_in_file1': '仅存在于文件1',
            'only_in_file2': '仅存在于文件2',
            'both_exist': '双方都存在'
        }
        return status_map.get(status, status)

    def print_summary(self):
        """打印比较摘要"""
        if not self.comparison_results and not self.columns_to_skip:
            print("\n比较完成，没有发现差异，也没有需要说明的特殊列")
            return

        print("\n" + "=" * 60)
        print(f"CSV文件比较结果摘要 - {'简化版' if self.report_type == 'simplified' else '详细版'}")
        print("=" * 60)

        # 打印报告类型信息
        if self.report_type == 'simplified':
            print(f"报告类型: 简化版 (展示代表性差异)")
        else:
            print(f"报告类型: 详细版 (展示所有差异)")

        # 打印列分析摘要
        if self.columns_to_skip:
            print(f"\n列特征分析:")
            print(f"  跳过比较的列数: {len(self.columns_to_skip)}")
            for skip_info in self.columns_to_skip:
                if skip_info['reason'] == 'file1_single_value_file2_multiple_values':
                    print(
                        f"  - {skip_info['column']}: 文件1固定为'{skip_info['file1_value']}', 文件2有{skip_info['file2_unique_count']}个不同值")
                elif skip_info['reason'] == 'both_single_value_but_different':
                    print(
                        f"  - {skip_info['column']}: 文件1='{skip_info['file1_value']}', 文件2='{skip_info['file2_value']}'")

        # 打印比较结果摘要
        if self.comparison_results:
            only_in_file1 = len([r for r in self.comparison_results if r['status'] == 'only_in_file1'])
            only_in_file2 = len([r for r in self.comparison_results if r['status'] == 'only_in_file2'])
            both_exist_with_diff = len(
                [r for r in self.comparison_results if r['status'] == 'both_exist' and r['differences']])
            both_exist_no_diff = len(
                [r for r in self.comparison_results if r['status'] == 'both_exist' and not r['differences']])

            print(f"\n比较结果:")
            print(f"  总比较记录数: {len(self.comparison_results)}")
            print(f"  仅在文件1中: {only_in_file1} 条")
            print(f"  仅在文件2中: {only_in_file2} 条")
            print(f"  双方都存在但有差异: {both_exist_with_diff} 条")
            print(f"  双方都存在且完全匹配: {both_exist_no_diff} 条")

        print("=" * 60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='CSV文件比较工具')
    parser.add_argument('file1', help='第一个CSV文件路径')
    parser.add_argument('file2', help='第二个CSV文件路径')
    parser.add_argument('--key', required=True, help='用于匹配的key字段，多个字段用逗号分隔')
    parser.add_argument('--encoding1', default='utf-8', help='第一个文件的编码格式')
    parser.add_argument('--encoding2', default='utf-8', help='第二个文件的编码格式')
    parser.add_argument('--output', default='json', choices=['json', 'csv', 'text'],
                        help='输出报告格式 (json, csv, text)')
    parser.add_argument('--output-file', help='输出文件名（不包含扩展名）')
    parser.add_argument('--analyze-only', action='store_true', help='仅进行列特征分析，不进行详细比较')
    parser.add_argument('--report-type', default='detailed', choices=['detailed', 'simplified'],
                        help='报告类型: detailed (详细版) 或 simplified (简化版)')

    args = parser.parse_args()

    try:
        # 解析key字段
        key_columns = [k.strip() for k in args.key.split(',') if k.strip()]
        if not key_columns:
            parser.error('key字段不能为空')

        # 创建比较器实例
        comparator = CSVComparator()

        # 执行比较
        results = comparator.compare_files(
            args.file1,
            args.file2,
            key_columns,
            report_type=args.report_type,
            encoding1=args.encoding1,
            encoding2=args.encoding2
        )

        # 如果是仅分析模式，清空比较结果
        if args.analyze_only:
            comparator.comparison_results = []

        # 打印摘要
        comparator.print_summary()

        # 生成报告
        if comparator.comparison_results or comparator.columns_to_skip:
            output_file = comparator.generate_report(
                output_format=args.output,
                output_file=args.output_file
            )
            print(f"\n报告已生成: {output_file}")
        else:
            print("\n两个文件完全一致，没有生成报告")

    except Exception as e:
        print(f"比较过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()