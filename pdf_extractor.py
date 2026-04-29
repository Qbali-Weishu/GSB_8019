#!/usr/bin/env python3
"""
PDF提取工具 - 从PDF报告或票据中提取文本和表格数据
支持命令行参数指定PDF文件路径、输出格式和提取模式
"""

import argparse
import csv
import json
import os
from typing import List, Dict, Any, Optional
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
    
    def extract_tables(self) -> List[Dict[str, Any]]:
        """
        提取PDF中的表格，自动检测表格区域并处理跨页表格
        
        Returns:
            表格数据列表，每个表格包含页范围、标题和数据
        """
        all_tables = []
        page_tables = []
        
        # 第一步：提取所有页面的表格
        for page_num, page in enumerate(self.pages):
            # 使用pdfplumber的extract_tables方法提取表格
            tables = page.extract_tables()
            if tables:
                for table_idx, table in enumerate(tables):
                    if table and len(table) > 0:
                        # 清理表格数据
                        cleaned_table = self._clean_table(table)
                        if cleaned_table:
                            page_tables.append({
                                'page_num': page_num,
                                'table_index': table_idx,
                                'data': cleaned_table,
                                'num_rows': len(cleaned_table),
                                'num_cols': max(len(row) for row in cleaned_table) if cleaned_table else 0
                            })
        
        # 第二步：合并跨页表格
        merged_tables = self._merge_cross_page_tables(page_tables)
        
        # 第三步：整理表格数据
        for i, table in enumerate(merged_tables):
            all_tables.append({
                'table_id': i + 1,
                'pages': table.get('pages', []),
                'data': table.get('data', []),
                'headers': table.get('headers', [])
            })
        
        return all_tables
    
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
    
    def _merge_cross_page_tables(self, page_tables: List[Dict]) -> List[Dict]:
        """
        合并跨页表格
        
        Args:
            page_tables: 按页面分组的表格数据
            
        Returns:
            合并后的表格列表
        """
        if not page_tables:
            return []
        
        # 按页面排序
        page_tables.sort(key=lambda x: (x['page_num'], x['table_index']))
        
        merged_tables = []
        current_table = None
        
        for table in page_tables:
            if current_table is None:
                # 开始一个新表格
                current_table = {
                    'pages': [table['page_num'] + 1],
                    'data': table['data'].copy(),
                    'headers': self._extract_headers(table['data'])
                }
            else:
                # 检查是否应该合并
                should_merge = self._should_merge_tables(current_table, table)
                
                if should_merge:
                    # 合并表格
                    current_table['pages'].append(table['page_num'] + 1)
                    # 跳过可能是重复标题的行
                    data_to_merge = self._skip_duplicate_headers(
                        current_table['data'], table['data']
                    )
                    current_table['data'].extend(data_to_merge)
                else:
                    # 保存当前表格，开始新表格
                    merged_tables.append(current_table)
                    current_table = {
                        'pages': [table['page_num'] + 1],
                        'data': table['data'].copy(),
                        'headers': self._extract_headers(table['data'])
                    }
        
        # 添加最后一个表格
        if current_table:
            merged_tables.append(current_table)
        
        return merged_tables
    
    def _should_merge_tables(self, current_table: Dict, next_table: Dict) -> bool:
        """
        判断两个表格是否应该合并（跨页表格）
        
        Args:
            current_table: 当前表格
            next_table: 下一个表格
            
        Returns:
            是否应该合并
        """
        # 检查页码是否连续
        if next_table['page_num'] != current_table['pages'][-1]:
            return False
        
        # 检查列数是否相同
        current_cols = max(len(row) for row in current_table['data']) if current_table['data'] else 0
        next_cols = next_table['num_cols']
        
        if current_cols != next_cols and current_cols > 0 and next_cols > 0:
            # 列数不同，可能不是同一个表格
            return False
        
        # 情况1：当前表格只有很少的行（可能只有标题行），而下一个表格有更多的行
        # 这种情况下，很可能是同一个表格被分成了两部分
        current_rows = len(current_table['data'])
        next_rows = len(next_table['data'])
        
        if current_rows <= 2 and next_rows > current_rows:
            # 当前表格只有1-2行（可能是标题行），下一个表格有更多行
            # 很可能是同一个表格被分成了两部分，应该合并
            return True
        
        # 情况2：检查下一个表格的第一行是否与当前表格的标题行相似（可能是重复标题）
        if len(current_table['data']) > 0 and len(next_table['data']) > 0:
            current_headers = current_table.get('headers', [])
            next_first_row = next_table['data'][0]
            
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
        
        # 情况3：两个表格的结构相似，且下一个表格的第一行看起来不像标题行
        # 这种情况下，也可能是跨页表格
        if self._is_likely_data_row(next_table['data'][0] if next_table['data'] else []):
            # 下一个表格的第一行看起来像数据行，不是标题行
            # 且列数相同、页码连续，很可能是跨页表格
            return True
        
        # 默认不合并，除非有明确的证据
        return False
    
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
                    writer.writerow([f"--- Table {table['table_id']} (Pages: {', '.join(map(str, table['pages']))}) ---"])
                    writer.writerow([])
                
                # 写入表格数据
                for row in table['data']:
                    writer.writerow(row)
        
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
            tables = extractor.extract_tables()
            
            if args.verbose:
                print(f"提取的表格数量: {len(tables)}")
                for i, table in enumerate(tables):
                    print(f"  表格 {i+1}: {len(table['data'])} 行, 页数: {table['pages']}")
            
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
