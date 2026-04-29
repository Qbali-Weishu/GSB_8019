# PDF提取工具

一个功能强大的PDF提取工具，用于从PDF报告或票据中提取文本和表格数据，支持多种输出格式和智能表格识别。

## 功能特点

### 1. 双模式提取
- **文本模式**：按阅读顺序提取PDF中的所有文本内容
- **表格模式**：自动检测表格区域，提取结构化的表格数据

### 2. 智能表格处理
- 自动检测PDF中的表格区域
- 支持跨页表格合并（包括没有重复标题行的情况）
- 智能识别标题行和数据行
- 处理多种表格结构（横向表格、纵向表格、复杂表格等）

### 3. 多种输出格式
- **TXT格式**：适合文本模式，保存纯文本内容
- **CSV格式**：适合表格模式，保存逗号分隔的表格数据，可直接导入Excel
- **JSON格式**：适合两种模式，保存结构化数据，便于程序处理

### 4. 命令行友好
- 简洁的命令行参数
- 支持详细模式，显示提取过程信息
- 自动创建输出目录

## 安装说明

### 系统要求
- Python 3.7+
- pip或pip3包管理器

### 安装步骤

1. 克隆或下载项目到本地
2. 安装依赖库：

```bash
pip3 install -r requirements.txt
```

或

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本命令格式

```bash
python3 pdf_extractor.py --input <PDF文件路径> --mode <提取模式> --format <输出格式> --output <输出文件路径> [--verbose]
```

### 命令行参数说明

| 参数 | 简写 | 必需 | 说明 |
|------|------|------|------|
| `--input` | `-i` | 是 | 输入PDF文件路径 |
| `--mode` | `-m` | 是 | 提取模式：`text`（文本模式）或 `table`（表格模式） |
| `--format` | `-f` | 是 | 输出格式：`txt`、`csv` 或 `json` |
| `--output` | `-o` | 是 | 输出文件路径 |
| `--verbose` | `-v` | 否 | 显示详细信息（推荐使用） |

### 使用示例

#### 示例1：提取文本，保存为TXT格式

```bash
python3 pdf_extractor.py --input document.pdf --mode text --format txt --output document.txt --verbose
```

#### 示例2：提取表格，保存为CSV格式

```bash
python3 pdf_extractor.py --input report.pdf --mode table --format csv --output report.csv --verbose
```

#### 示例3：提取表格，保存为JSON格式

```bash
python3 pdf_extractor.py --input invoice.pdf --mode table --format json --output invoice.json --verbose
```

#### 示例4：提取文本，保存为JSON格式

```bash
python3 pdf_extractor.py --input article.pdf --mode text --format json --output article.json --verbose
```

## 输出格式说明

### TXT格式（文本模式）
- 按页面分隔文本，每页开头标注 `--- Page X ---`
- 保持文本的阅读顺序
- 适合阅读和进一步的文本分析

### CSV格式（表格模式）
- 多个表格之间用空行分隔
- 每个表格前标注 `--- Table X (Pages: Y) ---`
- 可直接导入Excel或其他表格软件
- 保持表格的行列结构

### JSON格式（两种模式）
- 包含源文件信息、提取模式和提取的数据
- 文本模式：数据为字符串
- 表格模式：数据为数组，每个元素包含表格ID、页码范围和表格数据

## 测试说明

项目包含测试PDF生成脚本和测试用的PDF文件，用于验证提取功能的正确性。

### 生成测试PDF

运行以下命令生成测试PDF文件：

```bash
python3 generate_test_pdfs.py
```

这将在 `test_pdfs/` 目录下生成4个测试PDF文件：

1. **test_pdf_1_sales_report.pdf**：包含简单表格和文本段落的单页PDF
2. **test_pdf_2_employees.pdf**：包含长表格的PDF（可能跨页）
3. **test_pdf_3_various_tables.pdf**：包含多种不同排布表格的PDF
4. **test_pdf_4_complex_tables.pdf**：包含复杂表格（合并单元格）的PDF

### 测试示例

测试表格提取功能（CSV格式）：

```bash
python3 pdf_extractor.py --input test_pdfs/test_pdf_1_sales_report.pdf --mode table --format csv --output test_pdfs/test_pdf_1_output.csv --verbose
```

测试跨页表格合并功能：

```bash
python3 pdf_extractor.py --input test_pdfs/test_pdf_3_various_tables.pdf --mode table --format csv --output test_pdfs/test_pdf_3_output.csv --verbose
```

测试复杂表格提取功能：

```bash
python3 pdf_extractor.py --input test_pdfs/test_pdf_4_complex_tables.pdf --mode table --format csv --output test_pdfs/test_pdf_4_output.csv --verbose
```

## 技术实现

### 核心库
- **pdfplumber**：用于PDF文本和表格提取，提供强大的表格检测功能
- **pandas**：用于数据处理和导出
- **reportlab**：用于生成测试PDF文件（可选，仅用于测试）

### 跨页表格合并算法
1. 检查页码是否连续
2. 检查列数是否相同
3. 智能判断是否应该合并：
   - 当前表格只有很少的行（可能只有标题行），而下一个表格有更多的行
   - 下一个表格的第一行与当前表格的标题行相似（重复标题）
   - 下一个表格的第一行看起来像数据行（而不是标题行）
4. 跳过重复的标题行
5. 合并表格数据

### 数据行识别算法
通过以下特征判断一行是否为数据行：
- 包含数值型数据
- 包含货币符号（¥、$、€等）
- 包含日期格式（YYYY-MM-DD、MM/DD/YYYY等）
- 包含部分空单元格

## 注意事项

### 关于中文字体
- 生成测试PDF时，脚本会自动尝试注册系统中的中文字体
- 在macOS上，优先使用苹方字体（PingFang）或黑体（STHeiti）
- 如果系统中没有中文字体，生成的PDF可能无法正确显示中文

### 关于表格提取
- 表格提取依赖于PDF中的表格结构和线条
- 对于扫描件或图片格式的PDF，表格提取效果可能不佳
- 对于合并单元格的表格，提取后合并的单元格可能显示为空
- 跨页表格合并功能对于大多数情况有效，但复杂布局可能需要手动调整

### 关于输出文件
- CSV文件使用UTF-8编码，确保中文正确显示
- 建议使用Microsoft Excel或LibreOffice Calc打开CSV文件
- 在Excel中打开CSV文件时，可能需要选择UTF-8编码

## 项目结构

```
GSB_8019/
├── pdf_extractor.py          # 主程序，PDF提取工具
├── generate_test_pdfs.py     # 测试PDF生成脚本
├── requirements.txt           # 依赖库列表
├── README.md                  # 项目说明文档
└── test_pdfs/                 # 测试文件目录
    ├── test_pdf_1_sales_report.pdf      # 测试PDF 1
    ├── test_pdf_2_employees.pdf         # 测试PDF 2
    ├── test_pdf_3_various_tables.pdf    # 测试PDF 3
    ├── test_pdf_4_complex_tables.pdf    # 测试PDF 4
    └── *.csv/*.txt                       # 测试输出文件
```

## 常见问题

### Q1: 为什么提取的中文显示为乱码？
A: 这可能是因为：
- PDF文件本身的字体问题
- 提取工具的编码问题
- 确保使用最新版本的pdfplumber库

### Q2: 为什么表格没有被正确识别？
A: 表格识别依赖于PDF中的表格结构：
- 确保PDF中的表格有明确的线条或边框
- 对于没有线条的表格，识别效果可能不佳
- 尝试调整pdfplumber的表格检测参数

### Q3: 跨页表格没有被正确合并怎么办？
A: 跨页表格合并依赖于以下条件：
- 页码连续
- 列数相同
- 标题行相似或下一页第一行为数据行
- 对于复杂情况，可能需要手动调整合并逻辑

### Q4: 如何提高表格提取的准确性？
A: 建议：
- 使用高质量的PDF文件（非扫描件）
- 确保表格有明确的结构
- 对于复杂表格，可能需要使用专业的PDF处理软件
- 考虑使用OCR技术处理扫描件PDF

## 许可证

本项目仅供学习和研究使用。

## 贡献

欢迎提交问题报告和改进建议。

## 更新日志

### v1.0.0 (2026-04-29)
- 初始版本发布
- 实现文本提取功能
- 实现表格提取功能
- 支持跨页表格合并
- 支持多种输出格式（TXT/CSV/JSON）
- 提供命令行接口
- 提供测试PDF生成脚本
- 完善文档说明
