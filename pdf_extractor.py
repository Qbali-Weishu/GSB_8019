#!/usr/bin/env python3
"""
PDF提取工具 - 从PDF报告或票据中提取文本和表格数据
支持命令行参数指定PDF文件路径、输出格式和提取模式
高级功能：坐标-based跨页合并、漏行校验、合并单元格处理、纵向表格转键值对、文本对齐模拟表格
"""

import argparse
import csv
import json
import os
import re
from typing import List, Dict, Any, Optional, Tuple
import pdfplumber
import pandas as pd
from pdfplumber.page import Page


class PDFExtractor:
    """PDF提取工具类"""
    
    def __init__(self, pdf_path: str):
        """
        初始化PDF提取器
        
        Args:
            pdf_path: PDF文件路径
        """
        self.pdf_path = pdf_path
        self.pdf = pdfplumber.open(pdf_path)
        self.pages = self.pdf.pages
        self.num_pages = len(self.pages)
        
    def extract_text(self) -> str:
        """
        提取PDF中的文本，按阅读顺序排列
        
        Returns:
            提取的文本内容
        """
        all_text = []
        
        for page_num, page in enumerate(self.pages):
            # 提取页面文本，使用pdfplumber的extract_text方法
            page_text = page.extract_text()
            if page_text:
                all_text.append(f"--- Page {page_num + 1} ---\n{page_text}\n")
        
        return "\n".join(all_text)
    
    def extract_tables(self, use_text_alignment: bool = True) -> List[Dict[str, Any]]:
        """
        提取PDF中的表格，自动检测表格区域并处理跨页表格
        
        Args:
            use_text_alignment: 是否在表格检测不到时使用文本对齐模拟表格
            
        Returns:
            表格数据列表，每个表格包含页范围、标题和数据
        """
        all_tables = []
        page_tables = []
        
        # 第一步：提取所有页面的表格
        for page_num, page in enumerate(self.pages):
            # 首先尝试使用默认设置提取表格
            tables = page.extract_tables()
            
            # 如果没有检测到表格，尝试使用text策略（适用于无边框表格）
            if not tables:
                table_settings = {
                    "vertical_strategy": "text",
                    "horizontal_strategy": "text",
                }
                tables = page.extract_tables(table_settings=table_settings)
            
            if tables:
                for table_idx, table in enumerate(tables):
                    if table and len(table) > 0:
                        # 清理表格数据，并处理合并单元格
                        # 返回值是元组：(表格数据, 合并信息矩阵)
                        cleaned_table, merged_info = self._clean_table_with_merged_cells(table)
                        if cleaned_table:
                            # 获取表格在页面上的坐标信息
                            table_bbox = self._get_table_bbox(page, table_idx)
                            
                            page_tables.append({
                                'page_num': page_num,
                                'table_index': table_idx,
                                'data': cleaned_table,
                                'merged_info': merged_info,
                                'num_rows': len(cleaned_table),
                                'num_cols': max(len(row) for row in cleaned_table) if cleaned_table else 0,
                                'bbox': table_bbox,
                                'source': 'pdfplumber'
                            })
            
            # 如果仍然没有检测到表格，且启用了文本对齐模拟，则尝试使用文本对齐模拟表格
            if not tables and use_text_alignment:
                simulated_tables = self._simulate_tables_from_text_alignment(page)
                for table_idx, table in enumerate(simulated_tables):
                    if table and len(table) > 0:
                        cleaned_table, merged_info = self._clean_table_with_merged_cells(table)
                        if cleaned_table:
                            table_bbox = self._get_simulated_table_bbox(page, cleaned_table)
                            
                            page_tables.append({
                                'page_num': page_num,
                                'table_index': table_idx,
                                'data': cleaned_table,
                                'merged_info': merged_info,
                                'num_rows': len(cleaned_table),
                                'num_cols': max(len(row) for row in cleaned_table) if cleaned_table else 0,
                                'bbox': table_bbox,
                                'source': 'text_alignment'
                            })
        
        # 第二步：校验和清理表格数据
        page_tables = self._validate_and_clean_tables(page_tables)
        
        # 第三步：合并跨页表格（使用坐标和行高连续判断）
        merged_tables = self._merge_cross_page_tables_with_coordinates(page_tables)
        
        # 第四步：处理纵向表格，转换为键值对
        processed_tables = []
        for table in merged_tables:
            processed_table = self._process_table_type(table)
            processed_tables.append(processed_table)
        
        # 第五步：整理表格数据
        for i, table in enumerate(processed_tables):
            all_tables.append({
                'table_id': i + 1,
                'pages': table.get('pages', []),
                'data': table.get('data', []),
                'merged_info': table.get('merged_info', []),
                'headers': table.get('headers', []),
                'table_type': table.get('table_type', 'standard'),
                'source': table.get('source', 'pdfplumber'),
                'key_value_pairs': table.get('key_value_pairs', None)
            })
        
        return all_tables
    
    def _get_table_bbox(self, page: Page, table_index: int) -> Optional[Dict[str, float]]:
        """
        获取表格在页面上的边界框坐标
        
        Args:
            page: pdfplumber页面对象
            table_index: 表格索引
            
        Returns:
            包含x0, top, x1, bottom的字典，或None
        """
        try:
            # 获取页面上的表格对象
            tables = page.find_tables()
            if tables and table_index < len(tables):
                table_obj = tables[table_index]
                return {
                    'x0': table_obj.bbox[0],
                    'top': table_obj.bbox[1],
                    'x1': table_obj.bbox[2],
                    'bottom': table_obj.bbox[3]
                }
        except Exception as e:
            pass
        
        return None
    
    def _get_simulated_table_bbox(self, page: Page, table_data: List[List]) -> Optional[Dict[str, float]]:
        """
        获取模拟表格的边界框坐标（基于文本位置）
        
        Args:
            page: pdfplumber页面对象
            table_data: 表格数据
            
        Returns:
            包含x0, top, x1, bottom的字典，或None
        """
        try:
            # 获取页面上的所有文本
            words = page.extract_words()
            if not words:
                return None
            
            # 找到表格中所有文本的边界
            all_text = " ".join([" ".join(row) for row in table_data])
            text_words = set(all_text.split())
            
            table_words = []
            for word in words:
                if word.get('text', '') in text_words:
                    table_words.append(word)
            
            if not table_words:
                return None
            
            # 计算边界框
            x0 = min(word['x0'] for word in table_words)
            top = min(word['top'] for word in table_words)
            x1 = max(word['x1'] for word in table_words)
            bottom = max(word['bottom'] for word in table_words)
            
            return {
                'x0': x0,
                'top': top,
                'x1': x1,
                'bottom': bottom
            }
        except Exception as e:
            pass
        
        return None
    
    def _simulate_tables_from_text_alignment(self, page: Page) -> List[List[List[str]]]:
        """
        使用文本对齐模拟表格（当表格检测不到时使用）
        改进版：能够区分多个表格，使用更精确的列聚类逻辑
        
        Args:
            page: pdfplumber页面对象
            
        Returns:
            模拟的表格列表
        """
        tables = []
        
        try:
            # 获取页面上的所有文本及其位置
            words = page.extract_words()
            if not words or len(words) < 5:
                return tables
            
            # 按y坐标分组（行）
            rows = {}
            for word in words:
                # 使用top和bottom的平均值作为行的y坐标
                y_center = (word['top'] + word['bottom']) / 2
                # 寻找最近的行（允许±5个单位的误差）
                found_row = False
                for row_y in list(rows.keys()):
                    if abs(row_y - y_center) < 8:
                        rows[row_y].append(word)
                        found_row = True
                        break
                if not found_row:
                    rows[y_center] = [word]
            
            # 按y坐标排序行
            sorted_rows = sorted(rows.items(), key=lambda x: x[0])
            
            if len(sorted_rows) < 2:
                return tables
            
            # 第一步：分析行之间的间距，识别可能的表格边界
            # 计算相邻行之间的距离
            row_distances = []
            for i in range(1, len(sorted_rows)):
                prev_y = sorted_rows[i-1][0]
                curr_y = sorted_rows[i][0]
                distance = curr_y - prev_y
                row_distances.append(distance)
            
            # 确定行间距的阈值（用于区分不同的表格）
            # 计算平均行间距
            if row_distances:
                avg_distance = sum(row_distances) / len(row_distances)
                # 阈值设为平均行间距的1.5倍
                distance_threshold = avg_distance * 1.5
            else:
                distance_threshold = 20  # 默认阈值
            
            # 第二步：将行分组为可能的表格区域
            table_regions = []
            current_region = [sorted_rows[0]]
            
            for i in range(1, len(sorted_rows)):
                distance = row_distances[i-1]
                
                # 如果行间距超过阈值，可能是不同表格的边界
                if distance > distance_threshold:
                    # 检查当前区域是否可能是表格
                    if len(current_region) >= 2:
                        table_regions.append(current_region)
                    current_region = [sorted_rows[i]]
                else:
                    current_region.append(sorted_rows[i])
            
            # 检查最后一个区域
            if len(current_region) >= 2:
                table_regions.append(current_region)
            
            # 如果没有找到明显的表格边界，将所有行作为一个区域
            if not table_regions and len(sorted_rows) >= 2:
                table_regions = [sorted_rows]
            
            # 第三步：对每个表格区域进行列聚类和表格构建
            for region_idx, region in enumerate(table_regions):
                if len(region) < 2:
                    continue
                
                # 分析该区域的行结构
                # 统计每行的单词数量
                row_word_counts = [len(words) for y, words in region]
                
                from collections import Counter
                count_counter = Counter(row_word_counts)
                
                # 取出现次数最多的单词数量作为参考
                most_common_count = count_counter.most_common(1)[0][0] if count_counter else 0
                
                # 如果每行的单词数量差异太大，可能不是表格
                if most_common_count < 2:
                    continue
                
                # 收集该区域所有单词的x坐标
                region_x0 = []
                for y, row_words in region:
                    for word in row_words:
                        region_x0.append(word['x0'])
                
                if not region_x0:
                    continue
                
                # 改进的列聚类方法
                # 方法1：分析每行的单词x坐标分布
                # 方法2：使用间隙检测（gap detection）
                
                # 首先，收集所有唯一的x坐标并排序
                unique_x0 = sorted(list(set(region_x0)))
                
                if len(unique_x0) < 2:
                    continue
                
                # 计算相邻x坐标之间的间隙
                x_gaps = []
                for i in range(1, len(unique_x0)):
                    gap = unique_x0[i] - unique_x0[i-1]
                    x_gaps.append(gap)
                
                # 确定列边界：间隙较大的地方
                # 计算平均间隙
                if x_gaps:
                    avg_gap = sum(x_gaps) / len(x_gaps)
                    # 阈值设为平均间隙的1.5倍
                    gap_threshold = avg_gap * 1.5
                else:
                    gap_threshold = 30  # 默认阈值
                
                # 使用间隙检测确定列边界
                # 列的中心位置
                column_centers = [unique_x0[0]]
                
                for i in range(1, len(unique_x0)):
                    gap = unique_x0[i] - unique_x0[i-1]
                    if gap > gap_threshold:
                        # 这是一个新的列
                        column_centers.append(unique_x0[i])
                
                # 如果没有检测到足够的列边界，使用聚类方法
                if len(column_centers) < 2:
                    # 简单的聚类：将距离较近的x坐标合并
                    clustered_x = []
                    current_cluster = [unique_x0[0]]
                    
                    for x in unique_x0[1:]:
                        if x - current_cluster[-1] < 25:  # 25个单位内认为是同一列
                            current_cluster.append(x)
                        else:
                            clustered_x.append(sum(current_cluster) / len(current_cluster))
                            current_cluster = [x]
                    
                    if current_cluster:
                        clustered_x.append(sum(current_cluster) / len(current_cluster))
                    
                    column_centers = clustered_x
                
                num_cols = len(column_centers)
                
                if num_cols < 2:
                    continue
                
                # 第四步：构建表格数据
                table_data = []
                
                for y, row_words in region:
                    # 按x坐标排序单词
                    row_words_sorted = sorted(row_words, key=lambda w: w['x0'])
                    
                    # 将单词分配到列
                    row = [""] * num_cols
                    
                    for word in row_words_sorted:
                        # 找到最接近的列
                        min_dist = float('inf')
                        col_idx = 0
                        
                        for i, col_x in enumerate(column_centers):
                            dist = abs(word['x0'] - col_x)
                            if dist < min_dist:
                                min_dist = dist
                                col_idx = i
                        
                        # 如果距离太大，可能不是表格的一部分
                        # 使用动态阈值：列间距的一半
                        if num_cols > 1:
                            col_spacing = column_centers[-1] - column_centers[0]
                            max_dist = col_spacing / (num_cols * 1.5)
                        else:
                            max_dist = 50
                        
                        if min_dist < max_dist or min_dist < 40:
                            if row[col_idx]:
                                row[col_idx] += " " + word['text']
                            else:
                                row[col_idx] = word['text']
                    
                    # 检查这一行是否有效（至少有2个非空单元格）
                    non_empty_count = sum(1 for cell in row if cell.strip())
                    if non_empty_count >= 2:
                        table_data.append(row)
                
                # 检查表格是否有效
                if len(table_data) >= 2:
                    # 进一步验证：检查列数是否一致
                    if table_data:
                        col_counts = [len(row) for row in table_data]
                        from collections import Counter
                        col_counter = Counter(col_counts)
                        most_common_cols = col_counter.most_common(1)[0][0] if col_counter else 0
                        
                        # 如果大多数行有相同的列数，认为是有效表格
                        if most_common_cols >= 2:
                            tables.append(table_data)
                
        except Exception as e:
            import traceback
            traceback.print_exc()
        
        return tables
    
    def _validate_and_clean_tables(self, page_tables: List[Dict]) -> List[Dict]:
        """
        校验和清理表格数据
        - 漏行校验
        - 缺数据的行删掉
        
        Args:
            page_tables: 表格数据列表
            
        Returns:
            清理后的表格数据列表
        """
        cleaned_tables = []
        
        for table in page_tables:
            data = table.get('data', [])
            if not data:
                continue
            
            # 确定表格的列数（使用第一行或出现次数最多的列数）
            if not data:
                continue
            
            # 统计各行列数
            col_counts = [len(row) for row in data]
            from collections import Counter
            count_counter = Counter(col_counts)
            
            # 取出现次数最多的列数作为标准列数
            if count_counter:
                standard_cols = count_counter.most_common(1)[0][0]
            else:
                standard_cols = len(data[0]) if data else 0
            
            if standard_cols < 1:
                continue
            
            # 清理每一行
            cleaned_data = []
            for row in data:
                # 检查行的有效性
                # 1. 列数与标准列数相差太大（超过2列）的行可能是错误的
                if abs(len(row) - standard_cols) > 2:
                    continue
                
                # 2. 缺数据的行删掉（超过一半的单元格为空）
                non_empty_count = sum(1 for cell in row if cell and cell.strip())
                total_cells = len(row)
                
                if total_cells > 0 and non_empty_count < total_cells * 0.3:
                    # 超过70%的单元格为空，删除这一行
                    continue
                
                # 3. 对齐列数（填充或截断）
                if len(row) < standard_cols:
                    # 填充空值
                    row = row + [""] * (standard_cols - len(row))
                elif len(row) > standard_cols:
                    # 截断
                    row = row[:standard_cols]
                
                cleaned_data.append(row)
            
            # 检查清理后的表格是否有效
            if len(cleaned_data) >= 1:
                table['data'] = cleaned_data
                table['num_rows'] = len(cleaned_data)
                table['num_cols'] = standard_cols
                cleaned_tables.append(table)
        
        return cleaned_tables
    
    def _merge_cross_page_tables_with_coordinates(self, page_tables: List[Dict]) -> List[Dict]:
        """
        使用坐标和行高连续判断合并跨页表格
        
        Args:
            page_tables: 按页面分组的表格数据
            
        Returns:
            合并后的表格列表
        """
        if not page_tables:
            return []
        
        # 按页面和表格索引排序
        page_tables.sort(key=lambda x: (x['page_num'], x['table_index']))
        
        merged_tables = []
        current_table = None
        
        for table in page_tables:
            if current_table is None:
                # 开始一个新表格
                current_table = {
                    'pages': [table['page_num'] + 1],
                    'data': table['data'].copy(),
                    'merged_info': table.get('merged_info', []).copy() if table.get('merged_info') else [],
                    'headers': self._extract_headers(table['data']),
                    'bboxes': [table.get('bbox')],
                    'num_cols': table.get('num_cols', 0),
                    'source': table.get('source', 'pdfplumber')
                }
            else:
                # 检查是否应该合并（使用坐标和行高连续判断）
                should_merge = self._should_merge_tables_with_coordinates(current_table, table)
                
                if should_merge:
                    # 合并表格
                    current_table['pages'].append(table['page_num'] + 1)
                    current_table['bboxes'].append(table.get('bbox'))
                    
                    # 跳过可能是重复标题的行
                    data_to_merge = self._skip_duplicate_headers(
                        current_table['data'], table['data']
                    )
                    current_table['data'].extend(data_to_merge)
                    
                    # 合并合并信息（merged_info）
                    if table.get('merged_info'):
                        # 跳过与数据相同数量的行
                        original_data_len = len(table['data'])
                        merged_data_len = len(data_to_merge)
                        if merged_data_len == original_data_len:
                            # 没有跳过任何行，直接合并
                            current_table['merged_info'].extend(table['merged_info'])
                        else:
                            # 跳过了一些行（可能是重复标题），只合并剩余的
                            # 计算跳过的行数
                            skipped_rows = original_data_len - merged_data_len
                            if skipped_rows > 0 and skipped_rows < len(table['merged_info']):
                                current_table['merged_info'].extend(table['merged_info'][skipped_rows:])
                            else:
                                # 如果不确定，直接合并所有
                                current_table['merged_info'].extend(table['merged_info'])
                else:
                    # 保存当前表格，开始新表格
                    merged_tables.append(current_table)
                    current_table = {
                        'pages': [table['page_num'] + 1],
                        'data': table['data'].copy(),
                        'merged_info': table.get('merged_info', []).copy() if table.get('merged_info') else [],
                        'headers': self._extract_headers(table['data']),
                        'bboxes': [table.get('bbox')],
                        'num_cols': table.get('num_cols', 0),
                        'source': table.get('source', 'pdfplumber')
                    }
        
        # 添加最后一个表格
        if current_table:
            merged_tables.append(current_table)
        
        return merged_tables
    
    def _should_merge_tables_with_coordinates(self, current_table: Dict, next_table: Dict) -> bool:
        """
        使用坐标和行高连续判断两个表格是否应该合并
        改进版：同一页面上的表格默认不合并，只合并跨页表格
        
        Args:
            current_table: 当前表格
            next_table: 下一个表格
            
        Returns:
            是否应该合并
        """
        # 关键改进：只有当两个表格在不同页面时，才考虑合并
        # 同一页面上的表格默认是不同的表格，不合并
        current_last_page = current_table['pages'][-1] if current_table.get('pages') else 0
        next_table_page = next_table.get('page_num', 0) + 1  # page_num是0-based，转换为1-based
        
        if next_table_page == current_last_page:
            # 同一页面上的表格，不合并
            return False
        
        # 检查页码是否连续
        if next_table_page != current_last_page + 1:
            # 页码不连续，不合并
            return False
        
        # 检查列数是否相同
        current_cols = current_table.get('num_cols', 0)
        next_cols = next_table.get('num_cols', 0)
        
        if current_cols != next_cols and current_cols > 0 and next_cols > 0:
            # 列数不同，可能不是同一个表格
            return False
        
        # 情况1：检查坐标对齐
        # 获取两个表格的边界框
        current_bboxes = current_table.get('bboxes', [])
        next_bbox = next_table.get('bbox')
        
        if current_bboxes and next_bbox:
            # 取当前表格最后一页的边界框
            last_current_bbox = current_bboxes[-1] if current_bboxes else None
            
            if last_current_bbox and next_bbox:
                # 检查x坐标范围是否相似（水平对齐）
                current_width = last_current_bbox.get('x1', 0) - last_current_bbox.get('x0', 0)
                next_width = next_bbox.get('x1', 0) - next_bbox.get('x0', 0)
                
                # 宽度差异小于30%
                width_similar = abs(current_width - next_width) < max(current_width, next_width) * 0.3
                
                # 检查x0和x1的对齐情况
                x0_diff = abs(last_current_bbox.get('x0', 0) - next_bbox.get('x0', 0))
                x1_diff = abs(last_current_bbox.get('x1', 0) - next_bbox.get('x1', 0))
                
                # 水平位置差异小于50个单位
                horizontal_aligned = x0_diff < 50 and x1_diff < 50
                
                if width_similar and horizontal_aligned:
                    # 坐标对齐，很可能是同一个跨页表格
                    return True
        
        # 情况2：检查下一个表格的第一行是否与当前表格的标题行相似（可能是重复标题）
        current_data = current_table.get('data', [])
        next_data = next_table.get('data', [])
        
        if len(current_data) > 0 and len(next_data) > 0:
            current_headers = current_table.get('headers', [])
            next_first_row = next_data[0]
            
            # 检查是否有相似的标题
            if current_headers and next_first_row:
                # 简单的相似度检查：超过一半的单元格内容相似
                similar_cells = 0
                min_len = min(len(current_headers), len(next_first_row))
                
                for i in range(min_len):
                    if current_headers[i] and next_first_row[i]:
                        # 检查是否包含相似的内容
                        if current_headers[i].lower() == next_first_row[i].lower():
                            similar_cells += 1
                
                if similar_cells >= min_len * 0.5:
                    # 很可能是跨页表格，需要合并
                    return True
        
        # 情况3：当前表格只有很少的行（可能只有标题行），而下一个表格有更多的行
        # 这种情况只在跨页时考虑
        current_rows = len(current_table.get('data', []))
        next_rows = len(next_table.get('data', []))
        
        if current_rows <= 2 and next_rows > current_rows:
            # 当前表格只有1-2行（可能是标题行），下一个表格有更多行
            # 且在不同页面，很可能是同一个跨页表格
            return True
        
        # 默认不合并，除非有明确的证据
        return False
    
    def _process_table_type(self, table: Dict) -> Dict:
        """
        处理表格类型，识别纵向表格并转换为键值对
        
        Args:
            table: 表格数据
            
        Returns:
            处理后的表格数据
        """
        data = table.get('data', [])
        if not data:
            table['table_type'] = 'empty'
            return table
        
        # 判断表格类型
        # 纵向表格特征：
        # 1. 列数较少（通常2列）
        # 2. 第一列看起来像键（属性名）
        # 3. 第二列看起来像值（属性值）
        
        num_rows = len(data)
        num_cols = max(len(row) for row in data) if data else 0
        
        # 检查是否为纵向表格
        is_vertical = False
        key_value_pairs = None
        
        if num_cols == 2 and num_rows >= 2:
            # 可能是纵向表格（键值对形式）
            # 检查第一列是否像键，第二列是否像值
            key_like_count = 0
            value_like_count = 0
            
            for row in data:
                if len(row) >= 2:
                    key_candidate = row[0]
                    value_candidate = row[1]
                    
                    # 键通常较短，值可能较长
                    # 键可能包含冒号或其他标识
                    if key_candidate:
                        # 检查键的特征
                        is_key_like = (
                            len(key_candidate) < 20 and  # 键通常较短
                            not self._is_likely_data_row([key_candidate])  # 键不像数据行
                        )
                        if is_key_like:
                            key_like_count += 1
                    
                    if value_candidate:
                        # 值可能是任何类型
                        value_like_count += 1
            
            # 如果大部分行都符合键值对特征
            if key_like_count >= num_rows * 0.5:
                is_vertical = True
                
                # 转换为键值对
                key_value_pairs = {}
                for row in data:
                    if len(row) >= 2:
                        key = row[0].strip()
                        value = row[1].strip()
                        if key:
                            # 移除键末尾的冒号
                            key = key.rstrip('：:')
                            key_value_pairs[key] = value
        
        # 设置表格类型
        if is_vertical and key_value_pairs:
            table['table_type'] = 'vertical'
            table['key_value_pairs'] = key_value_pairs
        else:
            table['table_type'] = 'standard'
            table['key_value_pairs'] = None
        
        return table
    
    def _clean_table(self, table: List[List]) -> List[List]:
        """
        清理表格数据，处理空值和不规则行
        
        Args:
            table: 原始表格数据
            
        Returns:
            清理后的表格数据
        """
        if not table:
            return []
        
        # 处理每一行
        cleaned = []
        for row in table:
            # 过滤掉完全为空的行
            cleaned_row = [cell.strip() if cell and cell.strip() else "" for cell in row]
            if any(cleaned_row):  # 至少有一个非空单元格
                cleaned.append(cleaned_row)
        
        return cleaned
    
    def _clean_table_with_merged_cells(self, table: List[List]) -> Tuple[List[List], List[List[Dict]]]:
        """
        清理表格数据，处理空值和合并单元格
        改进版：不将合并信息混在内容中，而是返回分离的结构
        
        Args:
            table: 原始表格数据
            
        Returns:
            Tuple[清理后的表格数据, 合并信息矩阵]
            合并信息矩阵：每个单元格包含 {'is_merged': bool, 'merge_from': None或(row,col), 'merge_to': None或(row,col)}
        """
        if not table:
            return [], []
        
        # 第一步：基本清理（处理空值）
        cleaned = []
        for row in table:
            cleaned_row = [cell.strip() if cell and cell.strip() else "" for cell in row]
            if any(cleaned_row):
                cleaned.append(cleaned_row)
        
        if not cleaned:
            return [], []
        
        # 第二步：确定标准列数
        col_counts = [len(row) for row in cleaned]
        from collections import Counter
        count_counter = Counter(col_counts)
        standard_cols = count_counter.most_common(1)[0][0] if count_counter else len(cleaned[0])
        
        # 如果列数太多，可能是pdfplumber过度分割了，直接返回清理后的数据
        # 合并单元格检测只适用于列数合理的情况
        if standard_cols > 10:
            # 列数太多，可能是过度分割，直接返回清理后的数据
            # 对齐列数后返回
            aligned = []
            for row in cleaned:
                if len(row) < standard_cols:
                    row = row + [""] * (standard_cols - len(row))
                elif len(row) > standard_cols:
                    row = row[:standard_cols]
                aligned.append(row)
            # 返回空的合并信息矩阵
            empty_merged_info = [[{"is_merged": False, "merge_from": None, "merge_to": None} for _ in range(standard_cols)] for _ in range(len(aligned))]
            return aligned, empty_merged_info
        
        # 第三步：对齐所有行的列数
        aligned = []
        for row in cleaned:
            if len(row) < standard_cols:
                row = row + [""] * (standard_cols - len(row))
            elif len(row) > standard_cols:
                row = row[:standard_cols]
            aligned.append(row)
        
        if not aligned:
            return [], []
        
        num_rows = len(aligned)
        num_cols = len(aligned[0]) if num_rows > 0 else 0
        
        # 第四步：分析表格结构，确定哪些空单元格可能是合并单元格
        # 保守策略：
        # 1. 首先分析每列的非空单元格比例
        # 2. 对于某列，如果大部分行都有值，只有少数行为空，则这些空行可能是垂直合并
        # 3. 对于某行，如果大部分列都有值，只有少数列为空，则这些空列可能是水平合并
        # 4. 只有当有明确证据时才标记为合并单元格
        
        # 分析每列的非空单元格数量
        col_non_empty_counts = [0] * num_cols
        for col_idx in range(num_cols):
            count = 0
            for row_idx in range(num_rows):
                if aligned[row_idx][col_idx]:
                    count += 1
            col_non_empty_counts[col_idx] = count
        
        # 分析每行的非空单元格数量
        row_non_empty_counts = [0] * num_rows
        for row_idx in range(num_rows):
            count = 0
            for col_idx in range(num_cols):
                if aligned[row_idx][col_idx]:
                    count += 1
            row_non_empty_counts[row_idx] = count
        
        # 创建一个矩阵来记录合并信息
        merged_info = [[{"is_merged": False, "merge_from": None, "merge_to": None} for _ in range(num_cols)] for _ in range(num_rows)]
        
        # 第五步：检测可能的合并单元格
        # 策略1：检测垂直合并（rowspan）
        # 条件：
        # - 某列的非空单元格比例较高（> 50%）
        # - 该列有连续的空单元格
        # - 这些空单元格对应的行，在其他列有值（说明不是空行）
        
        for col_idx in range(num_cols):
            # 检查该列的非空比例
            non_empty_ratio = col_non_empty_counts[col_idx] / num_rows if num_rows > 0 else 0
            
            # 只有当非空比例超过50%时，才考虑垂直合并
            if non_empty_ratio < 0.5:
                continue
            
            row_idx = 0
            while row_idx < num_rows:
                cell_value = aligned[row_idx][col_idx]
                if cell_value:
                    # 检查下方是否有连续的空单元格
                    rowspan = 1
                    next_row = row_idx + 1
                    
                    # 检查连续的空单元格，同时确保这些空行在其他列有值
                    while next_row < num_rows and aligned[next_row][col_idx] == "":
                        # 检查这一行在其他列是否有值
                        has_other_values = False
                        for other_col in range(num_cols):
                            if other_col != col_idx and aligned[next_row][other_col]:
                                has_other_values = True
                                break
                        
                        if has_other_values:
                            rowspan += 1
                            next_row += 1
                        else:
                            # 这一行在其他列也没有值，可能是空行，不考虑合并
                            break
                    
                    # 如果有连续的空单元格（至少1个），标记为垂直合并
                    if rowspan > 1:
                        merged_info[row_idx][col_idx]["is_merged"] = True
                        merged_info[row_idx][col_idx]["merge_to"] = {"row": next_row - 1, "col": col_idx}
                        
                        # 标记被合并的单元格
                        for i in range(row_idx + 1, next_row):
                            merged_info[i][col_idx]["is_merged"] = True
                            merged_info[i][col_idx]["merge_from"] = {"row": row_idx, "col": col_idx}
                    
                    row_idx = next_row
                else:
                    row_idx += 1
        
        # 策略2：检测水平合并（colspan）
        # 条件：
        # - 某行的非空单元格比例较高（> 50%）
        # - 该行有连续的空单元格
        # - 这些空单元格对应的列，在其他行有值（说明不是空列）
        
        for row_idx in range(num_rows):
            # 检查该行的非空比例
            non_empty_ratio = row_non_empty_counts[row_idx] / num_cols if num_cols > 0 else 0
            
            # 只有当非空比例超过50%时，才考虑水平合并
            if non_empty_ratio < 0.5:
                continue
            
            col_idx = 0
            while col_idx < num_cols:
                cell_value = aligned[row_idx][col_idx]
                if cell_value:
                    # 检查右侧是否有连续的空单元格
                    colspan = 1
                    next_col = col_idx + 1
                    
                    # 检查连续的空单元格，同时确保这些空列在其他行有值
                    while next_col < num_cols and aligned[row_idx][next_col] == "":
                        # 检查这一列在其他行是否有值
                        has_other_values = False
                        for other_row in range(num_rows):
                            if other_row != row_idx and aligned[other_row][next_col]:
                                has_other_values = True
                                break
                        
                        if has_other_values:
                            colspan += 1
                            next_col += 1
                        else:
                            # 这一列在其他行也没有值，可能是空列，不考虑合并
                            break
                    
                    # 如果有连续的空单元格（至少1个），标记为水平合并
                    if colspan > 1:
                        # 检查是否已经被标记为垂直合并
                        if not merged_info[row_idx][col_idx]["is_merged"]:
                            merged_info[row_idx][col_idx]["is_merged"] = True
                            merged_info[row_idx][col_idx]["merge_to"] = {"row": row_idx, "col": next_col - 1}
                        else:
                            # 已经被标记为垂直合并，更新merge_to
                            if merged_info[row_idx][col_idx]["merge_to"]:
                                merged_info[row_idx][col_idx]["merge_to"]["col"] = next_col - 1
                            else:
                                merged_info[row_idx][col_idx]["merge_to"] = {"row": row_idx, "col": next_col - 1}
                        
                        # 标记被合并的单元格
                        for i in range(col_idx + 1, next_col):
                            if not merged_info[row_idx][i]["is_merged"]:
                                merged_info[row_idx][i]["is_merged"] = True
                                merged_info[row_idx][i]["merge_from"] = {"row": row_idx, "col": col_idx}
                    
                    col_idx = next_col
                else:
                    col_idx += 1
        
        # 第六步：返回清理后的表格数据和合并信息矩阵
        # 注意：这里不修改原始单元格内容，只返回合并信息
        return aligned, merged_info
    
    def _is_likely_data_row(self, row: List) -> bool:
        """
        判断一行是否看起来像数据行（而不是标题行）
        
        Args:
            row: 表格行数据
            
        Returns:
            是否看起来像数据行
        """
        if not row:
            return False
        
        # 标题行通常具有以下特征：
        # 1. 所有单元格都是非空的
        # 2. 没有数值型数据
        # 3. 单元格内容较短
        
        # 数据行通常具有以下特征：
        # 1. 可能包含数值型数据
        # 2. 可能有部分空单元格
        # 3. 可能包含货币符号、日期等格式
        
        # 检查是否包含数值型数据
        has_numeric = False
        for cell in row:
            if cell:
                # 检查是否包含数字
                if any(char.isdigit() for char in cell):
                    has_numeric = True
                    break
        
        # 检查是否包含货币符号或日期格式
        has_currency = any('¥' in cell or '$' in cell or '€' in cell for cell in row if cell)
        has_date = any(('-' in cell and cell.count('-') >= 2) or ('/' in cell and cell.count('/') >= 2) for cell in row if cell)
        
        # 如果包含数值、货币或日期格式，很可能是数据行
        if has_numeric or has_currency or has_date:
            return True
        
        # 检查是否有部分空单元格（标题行通常没有空单元格）
        has_empty_cells = any(not cell or cell.strip() == '' for cell in row)
        if has_empty_cells:
            return True
        
        # 默认认为不是数据行（可能是标题行）
        return False
    
    def _extract_headers(self, table_data: List[List]) -> List[str]:
        """
        从表格数据中提取标题行
        
        Args:
            table_data: 表格数据
            
        Returns:
            标题行
        """
        if not table_data or len(table_data) == 0:
            return []
        
        # 假设第一行是标题
        return table_data[0].copy()
    
    def _skip_duplicate_headers(self, current_data: List[List], next_data: List[List]) -> List[List]:
        """
        跳过下一个表格中可能是重复标题的行
        
        Args:
            current_data: 当前表格数据
            next_data: 下一个表格数据
            
        Returns:
            过滤后的数据
        """
        if not current_data or not next_data:
            return next_data
        
        # 提取当前表格的标题行
        headers = self._extract_headers(current_data)
        
        if not headers:
            return next_data
        
        # 检查下一个表格的第一行是否是重复标题
        first_row = next_data[0]
        
        # 计算相似度
        similar_cells = 0
        min_len = min(len(headers), len(first_row))
        
        for i in range(min_len):
            if headers[i] and first_row[i]:
                if headers[i].lower() == first_row[i].lower():
                    similar_cells += 1
        
        # 如果相似度超过50%，认为是重复标题，跳过第一行
        if similar_cells >= min_len * 0.5 and min_len > 0:
            return next_data[1:]
        else:
            return next_data
    
    def save_as_txt(self, output_path: str, text: str):
        """
        保存为TXT格式
        
        Args:
            output_path: 输出文件路径
            text: 文本内容
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f"文本已保存到: {output_path}")
    
    def save_as_csv(self, output_path: str, tables: List[Dict[str, Any]]):
        """
        保存为CSV格式
        
        Args:
            output_path: 输出文件路径
            tables: 表格数据列表
        """
        # 对于CSV格式，我们将所有表格合并到一个文件中，用空行分隔
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            for i, table in enumerate(tables):
                if i > 0:
                    # 表格之间添加空行
                    writer.writerow([])
                    writer.writerow([f"--- Table {table['table_id']} (Pages: {', '.join(map(str, table['pages']))}, Type: {table['table_type']}, Source: {table['source']}) ---"])
                    writer.writerow([])
                
                # 如果是纵向表格，也输出键值对
                if table['table_type'] == 'vertical' and table.get('key_value_pairs'):
                    writer.writerow(["键", "值"])
                    for key, value in table['key_value_pairs'].items():
                        writer.writerow([key, value])
                    writer.writerow([])
                    writer.writerow(["原始表格:"])
                
                # 写入表格数据
                for row in table['data']:
                    writer.writerow(row)
                
                # 写入合并单元格信息（如果有）
                merged_info = table.get('merged_info', [])
                if merged_info:
                    # 收集所有合并单元格信息
                    merged_cells = []
                    for row_idx, row_info in enumerate(merged_info):
                        for col_idx, cell_info in enumerate(row_info):
                            if cell_info.get('is_merged') and cell_info.get('merge_to'):
                                # 这是合并单元格的起始单元格
                                from_row = row_idx + 1  # 转换为1-based
                                from_col = col_idx + 1
                                to_row = cell_info['merge_to']['row'] + 1
                                to_col = cell_info['merge_to']['col'] + 1
                                
                                # 获取单元格值
                                cell_value = ""
                                if table['data'] and row_idx < len(table['data']) and col_idx < len(table['data'][row_idx]):
                                    cell_value = table['data'][row_idx][col_idx]
                                
                                # 计算合并范围
                                colspan = to_col - from_col + 1
                                rowspan = to_row - from_row + 1
                                
                                if rowspan > 1 and colspan > 1:
                                    merge_type = f"合并{rowspan}行{colspan}列"
                                elif rowspan > 1:
                                    merge_type = f"合并{rowspan}行"
                                else:
                                    merge_type = f"合并{colspan}列"
                                
                                merged_cells.append({
                                    'cell': f"({from_row},{from_col})",
                                    'value': cell_value,
                                    'merge_type': merge_type,
                                    'range': f"({from_row},{from_col})-({to_row},{to_col})"
                                })
                    
                    if merged_cells:
                        writer.writerow([])
                        writer.writerow(["=== 合并单元格信息 ==="])
                        writer.writerow(["单元格位置", "值", "合并类型", "合并范围"])
                        for mc in merged_cells:
                            writer.writerow([mc['cell'], mc['value'], mc['merge_type'], mc['range']])
        
        print(f"表格已保存到: {output_path}")
    
    def save_as_json(self, output_path: str, data: Any, mode: str):
        """
        保存为JSON格式
        
        Args:
            output_path: 输出文件路径
            data: 数据内容
            mode: 提取模式（text/table）
        """
        json_data = {
            'source': self.pdf_path,
            'mode': mode,
            'data': data
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        
        print(f"数据已保存到: {output_path}")
    
    def close(self):
        """关闭PDF文件"""
        self.pdf.close()


def parse_arguments():
    """
    解析命令行参数
    
    Returns:
        解析后的参数对象
    """
    parser = argparse.ArgumentParser(
        description='PDF提取工具 - 从PDF报告或票据中提取文本和表格数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 提取文本，保存为TXT
  python pdf_extractor.py --input document.pdf --mode text --format txt --output document.txt
  
  # 提取表格，保存为CSV
  python pdf_extractor.py --input report.pdf --mode table --format csv --output report.csv
  
  # 提取表格，保存为JSON
  python pdf_extractor.py --input invoice.pdf --mode table --format json --output invoice.json
  
  # 禁用文本对齐模拟表格
  python pdf_extractor.py --input document.pdf --mode table --format csv --output output.csv --no-text-alignment
        '''
    )
    
    # 必需参数
    parser.add_argument('--input', '-i', required=True, help='输入PDF文件路径')
    parser.add_argument('--mode', '-m', required=True, choices=['text', 'table'], 
                        help='提取模式: text(文本模式) 或 table(表格模式)')
    parser.add_argument('--format', '-f', required=True, choices=['txt', 'csv', 'json'],
                        help='输出格式: txt, csv 或 json')
    parser.add_argument('--output', '-o', required=True, help='输出文件路径')
    
    # 可选参数
    parser.add_argument('--verbose', '-v', action='store_true', help='显示详细信息')
    parser.add_argument('--no-text-alignment', action='store_true', 
                        help='禁用文本对齐模拟表格（默认启用）')
    
    return parser.parse_args()


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()
    
    # 验证输入文件
    if not os.path.exists(args.input):
        print(f"错误: 输入文件不存在: {args.input}")
        return 1
    
    if not args.input.lower().endswith('.pdf'):
        print(f"警告: 输入文件可能不是PDF格式: {args.input}")
    
    # 验证输出目录
    output_dir = os.path.dirname(args.output)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"创建输出目录: {output_dir}")
    
    try:
        # 创建提取器
        extractor = PDFExtractor(args.input)
        
        print(f"处理PDF文件: {args.input}")
        print(f"页数: {extractor.num_pages}")
        print(f"提取模式: {args.mode}")
        print(f"输出格式: {args.format}")
        
        if args.mode == 'text':
            # 文本模式
            text = extractor.extract_text()
            
            if args.verbose:
                print(f"提取的文本长度: {len(text)} 字符")
            
            # 保存输出
            if args.format == 'txt':
                extractor.save_as_txt(args.output, text)
            elif args.format == 'json':
                extractor.save_as_json(args.output, text, 'text')
            else:
                print(f"警告: 文本模式不支持CSV格式，将使用TXT格式保存")
                txt_output = args.output.rsplit('.', 1)[0] + '.txt'
                extractor.save_as_txt(txt_output, text)
        
        else:  # table模式
            # 表格模式
            use_text_alignment = not args.no_text_alignment
            
            if args.verbose:
                print(f"文本对齐模拟表格: {'启用' if use_text_alignment else '禁用'}")
            
            tables = extractor.extract_tables(use_text_alignment=use_text_alignment)
            
            if args.verbose:
                print(f"提取的表格数量: {len(tables)}")
                for i, table in enumerate(tables):
                    print(f"\n  表格 {i+1}: {len(table['data'])} 行, 类型: {table['table_type']}, 页数: {table['pages']}, 来源: {table['source']}")
                    
                    # 打印样本行（前3行和后3行）
                    data = table['data']
                    if data:
                        print(f"    样本行:")
                        # 打印前3行
                        sample_rows = min(3, len(data))
                        for j in range(sample_rows):
                            print(f"      行 {j+1}: {data[j]}")
                        
                        # 如果行数超过6行，打印省略号和最后3行
                        if len(data) > 6:
                            print(f"      ... (省略 {len(data) - 6} 行)")
                            for j in range(max(0, len(data) - 3), len(data)):
                                print(f"      行 {j+1}: {data[j]}")
                        elif len(data) > 3:
                            # 打印剩余的行
                            for j in range(3, len(data)):
                                print(f"      行 {j+1}: {data[j]}")
                    
                    # 打印纵向表格的键值对
                    if table['table_type'] == 'vertical' and table.get('key_value_pairs'):
                        print(f"    键值对数量: {len(table['key_value_pairs'])}")
                        print(f"    键值对样本:")
                        kv_pairs = list(table['key_value_pairs'].items())
                        sample_kv = min(5, len(kv_pairs))
                        for j in range(sample_kv):
                            key, value = kv_pairs[j]
                            # 截断长值以便显示
                            if len(str(value)) > 50:
                                value = str(value)[:50] + "..."
                            print(f"      {key}: {value}")
                    
                    # 打印合并单元格信息
                    merged_info = table.get('merged_info', [])
                    if merged_info:
                        # 收集合并单元格
                        merged_cells = []
                        for row_idx, row_info in enumerate(merged_info):
                            for col_idx, cell_info in enumerate(row_info):
                                if cell_info.get('is_merged') and cell_info.get('merge_to'):
                                    from_row = row_idx + 1
                                    from_col = col_idx + 1
                                    to_row = cell_info['merge_to']['row'] + 1
                                    to_col = cell_info['merge_to']['col'] + 1
                                    
                                    # 获取单元格值
                                    cell_value = ""
                                    if data and row_idx < len(data) and col_idx < len(data[row_idx]):
                                        cell_value = data[row_idx][col_idx]
                                    
                                    colspan = to_col - from_col + 1
                                    rowspan = to_row - from_row + 1
                                    
                                    if rowspan > 1 and colspan > 1:
                                        merge_type = f"合并{rowspan}行{colspan}列"
                                    elif rowspan > 1:
                                        merge_type = f"合并{rowspan}行"
                                    else:
                                        merge_type = f"合并{colspan}列"
                                    
                                    merged_cells.append({
                                        'pos': f"({from_row},{from_col})-({to_row},{to_col})",
                                        'value': cell_value,
                                        'type': merge_type
                                    })
                        
                        if merged_cells:
                            print(f"    合并单元格数量: {len(merged_cells)}")
                            print(f"    合并单元格信息:")
                            for mc in merged_cells:
                                # 截断长值以便显示
                                value = mc['value']
                                if len(str(value)) > 30:
                                    value = str(value)[:30] + "..."
                                print(f"      {mc['pos']}: '{value}' - {mc['type']}")
            
            # 保存输出
            if args.format == 'csv':
                extractor.save_as_csv(args.output, tables)
            elif args.format == 'json':
                extractor.save_as_json(args.output, tables, 'table')
            else:
                print(f"警告: 表格模式不支持TXT格式，将使用CSV格式保存")
                csv_output = args.output.rsplit('.', 1)[0] + '.csv'
                extractor.save_as_csv(csv_output, tables)
        
        # 关闭提取器
        extractor.close()
        
        print("\n处理完成!")
        return 0
    
    except Exception as e:
        print(f"处理过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())
