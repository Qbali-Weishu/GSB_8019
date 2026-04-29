#!/usr/bin/env python3
"""
生成测试用的PDF文件，包含文本段落和不同排布的多页表格
用于测试PDF提取工具的功能
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# 注册中文字体
def register_chinese_font():
    """注册中文字体"""
    # 尝试注册系统中可用的中文字体
    font_paths = [
        "/System/Library/Fonts/PingFang.ttc",  # macOS 苹方字体
        "/System/Library/Fonts/STHeiti Light.ttc",  # macOS 黑体
        "/System/Library/Fonts/华文宋体.ttc",  # macOS 华文宋体
    ]
    
    font_name = "PingFangSC"
    font_registered = False
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont(font_name, font_path))
                print(f"已注册中文字体: {font_name} ({font_path})")
                font_registered = True
                break
            except Exception as e:
                print(f"注册字体失败: {font_path}, 错误: {e}")
                continue
    
    if not font_registered:
        print("警告: 未找到可用的中文字体，将使用默认字体（可能无法正确显示中文）")
    
    return font_name if font_registered else "Helvetica"

# 注册中文字体
CHINESE_FONT = register_chinese_font()


def get_chinese_styles():
    """获取支持中文的样式"""
    styles = getSampleStyleSheet()
    
    # 修改现有样式的字体
    for style_name in styles.byName:
        style = styles[style_name]
        if hasattr(style, 'fontName'):
            style.fontName = CHINESE_FONT
    
    # 创建自定义样式
    title_style = ParagraphStyle(
        'ChineseTitle',
        parent=styles['Title'],
        fontName=CHINESE_FONT,
        fontSize=18,
        spaceAfter=12
    )
    
    body_style = ParagraphStyle(
        'ChineseBody',
        parent=styles['BodyText'],
        fontName=CHINESE_FONT,
        fontSize=10,
        leading=14
    )
    
    heading2_style = ParagraphStyle(
        'ChineseHeading2',
        parent=styles['Heading2'],
        fontName=CHINESE_FONT,
        fontSize=12,
        spaceAfter=6
    )
    
    return {
        'Title': title_style,
        'BodyText': body_style,
        'Heading2': heading2_style
    }


def generate_test_pdf_1(output_path):
    """
    生成测试PDF 1：包含简单表格和文本段落，单页
    表格排布：标准的行列表格
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = get_chinese_styles()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 1: 销售数据报告", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，用于测试PDF提取工具的功能。", styles['BodyText']))
    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph("本报告包含2023年第四季度的销售数据，按产品类别和月份进行分类。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 创建表格数据
    table_data = [
        ["产品类别", "10月销售额", "11月销售额", "12月销售额", "季度总计"],
        ["电子产品", "¥125,000", "¥145,000", "¥168,000", "¥438,000"],
        ["服装鞋帽", "¥89,000", "¥95,000", "¥112,000", "¥296,000"],
        ["家居用品", "¥65,000", "¥72,000", "¥85,000", "¥222,000"],
        ["食品饮料", "¥45,000", "¥48,000", "¥52,000", "¥145,000"],
        ["总计", "¥324,000", "¥360,000", "¥417,000", "¥1,101,000"]
    ]
    
    # 创建表格
    table = Table(table_data)
    
    # 设置表格样式
    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
    ])
    
    table.setStyle(table_style)
    story.append(table)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加更多文本
    story.append(Paragraph("从销售数据可以看出，电子产品在第四季度表现最佳，总销售额达到¥438,000。", styles['BodyText']))
    story.append(Paragraph("12月份的整体销售额最高，达到¥417,000，比10月份增长了28.7%。", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 1: {output_path}")


def generate_test_pdf_2(output_path):
    """
    生成测试PDF 2：包含跨页表格和文本段落
    表格排布：跨页的长表格
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = get_chinese_styles()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 2: 员工信息表", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，包含跨页的员工信息表格，用于测试PDF提取工具的跨页表格合并功能。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 创建跨页表格数据
    table_data = [
        ["员工ID", "姓名", "部门", "职位", "入职日期", "薪资"],
        ["EMP001", "张三", "技术部", "高级工程师", "2020-01-15", "¥25,000"],
        ["EMP002", "李四", "市场部", "市场经理", "2019-03-20", "¥22,000"],
        ["EMP003", "王五", "财务部", "财务主管", "2018-06-10", "¥28,000"],
        ["EMP004", "赵六", "人事部", "HR经理", "2021-02-14", "¥20,000"],
        ["EMP005", "钱七", "技术部", "软件工程师", "2022-07-01", "¥18,000"],
        ["EMP006", "孙八", "市场部", "市场专员", "2023-01-05", "¥15,000"],
        ["EMP007", "周九", "技术部", "测试工程师", "2021-11-20", "¥17,000"],
        ["EMP008", "吴十", "财务部", "会计", "2020-09-15", "¥16,000"],
        ["EMP009", "郑十一", "人事部", "招聘专员", "2022-03-08", "¥14,000"],
        ["EMP010", "王十二", "技术部", "架构师", "2017-05-22", "¥35,000"],
        ["EMP011", "李十三", "市场部", "品牌经理", "2019-08-30", "¥23,000"],
        ["EMP012", "张十四", "财务部", "财务经理", "2016-12-10", "¥30,000"],
        ["EMP013", "赵十五", "人事部", "HR总监", "2015-04-18", "¥32,000"],
        ["EMP014", "钱十六", "技术部", "前端工程师", "2021-06-15", "¥19,000"],
        ["EMP015", "孙十七", "市场部", "产品经理", "2020-02-20", "¥26,000"],
        ["EMP016", "周十八", "技术部", "后端工程师", "2019-10-10", "¥24,000"],
        ["EMP017", "吴十九", "财务部", "出纳", "2022-01-05", "¥12,000"],
        ["EMP018", "郑二十", "人事部", "培训专员", "2021-08-12", "¥13,000"],
        ["EMP019", "王二十一", "技术部", "运维工程师", "2020-11-25", "¥17,500"],
        ["EMP020", "李二十二", "市场部", "销售代表", "2023-03-15", "¥14,500"],
    ]
    
    # 创建表格
    table = Table(table_data)
    
    # 设置表格样式
    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TOPPADDING', (0, 1), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
    ])
    
    table.setStyle(table_style)
    story.append(table)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加更多文本
    story.append(Paragraph("注：此员工信息表为测试数据，所有信息均为虚构。", styles['BodyText']))
    story.append(Paragraph("表格设计为跨页显示，用于测试PDF提取工具的跨页表格合并功能。", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 2: {output_path}")


def generate_test_pdf_3(output_path):
    """
    生成测试PDF 3：包含多个不同排布的表格
    表格排布：横向表格、纵向表格、嵌套表格等
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = get_chinese_styles()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 3: 多种表格排布示例", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，包含多种不同排布的表格，用于测试PDF提取工具对不同表格结构的处理能力。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 表格1：简单的横向表格（产品规格）
    story.append(Paragraph("表格1: 产品规格表", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table1_data = [
        ["产品型号", "屏幕尺寸", "处理器", "内存", "存储", "价格"],
        ["Model A", "13.3英寸", "Intel i5", "8GB", "256GB SSD", "¥5,999"],
        ["Model B", "14.0英寸", "Intel i7", "16GB", "512GB SSD", "¥8,999"],
        ["Model C", "15.6英寸", "AMD Ryzen 7", "16GB", "1TB SSD", "¥7,999"],
        ["Model D", "16.0英寸", "Apple M2", "16GB", "512GB SSD", "¥12,999"],
    ]
    
    table1 = Table(table1_data)
    table1_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TOPPADDING', (0, 1), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
    ])
    table1.setStyle(table1_style)
    story.append(table1)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格2：纵向表格（公司信息）
    story.append(Paragraph("表格2: 公司基本信息", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table2_data = [
        ["公司名称", "创新科技有限公司"],
        ["成立日期", "2015年3月15日"],
        ["公司地址", "北京市海淀区中关村大街1号"],
        ["联系电话", "010-12345678"],
        ["电子邮箱", "contact@innovtech.com"],
        ["公司网站", "www.innovtech.com"],
        ["所属行业", "互联网/科技"],
        ["员工人数", "约500人"],
    ]
    
    table2 = Table(table2_data)
    table2_style = TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgreen),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (1, 0), (1, -1), CHINESE_FONT),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ])
    table2.setStyle(table2_style)
    story.append(table2)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格3：对比表格
    story.append(Paragraph("表格3: 季度业绩对比", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table3_data = [
        ["指标", "Q1", "Q2", "Q3", "Q4", "同比增长"],
        ["营收", "¥2.5M", "¥3.2M", "¥3.8M", "¥4.5M", "+80%"],
        ["利润", "¥0.5M", "¥0.7M", "¥0.9M", "¥1.2M", "+140%"],
        ["客户数", "1,200", "1,800", "2,500", "3,200", "+167%"],
        ["员工数", "280", "350", "420", "500", "+79%"],
    ]
    
    table3 = Table(table3_data)
    table3_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lavender),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TOPPADDING', (0, 1), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
    ])
    table3.setStyle(table3_style)
    story.append(table3)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加总结文本
    story.append(Paragraph("以上三个表格展示了不同的表格排布方式：", styles['BodyText']))
    story.append(Paragraph("1. 表格1是标准的横向表格，用于展示产品规格信息", styles['BodyText']))
    story.append(Paragraph("2. 表格2是纵向表格，用于展示公司基本信息", styles['BodyText']))
    story.append(Paragraph("3. 表格3是对比表格，用于展示季度业绩对比数据", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 3: {output_path}")


def generate_test_pdf_4(output_path):
    """
    生成测试PDF 4：包含复杂表格（合并单元格等）
    表格排布：带有合并单元格的复杂表格
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = get_chinese_styles()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 4: 复杂表格示例", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，包含带有合并单元格的复杂表格，用于测试PDF提取工具对复杂表格结构的处理能力。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 表格1：带有合并单元格的销售分析表
    story.append(Paragraph("表格1: 销售分析表", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    # 复杂表格数据（使用TableStyle中的SPAN来实现合并单元格）
    table1_data = [
        ["区域", "产品类别", "Q1", "Q2", "Q3", "Q4", "年度总计"],
        ["", "电子产品", "¥120,000", "¥135,000", "¥150,000", "¥165,000", "¥570,000"],
        ["华北区", "服装鞋帽", "¥80,000", "¥90,000", "¥100,000", "¥110,000", "¥380,000"],
        ["", "家居用品", "¥50,000", "¥55,000", "¥60,000", "¥65,000", "¥230,000"],
        ["", "小计", "¥250,000", "¥280,000", "¥310,000", "¥340,000", "¥1,180,000"],
        ["", "电子产品", "¥100,000", "¥115,000", "¥130,000", "¥145,000", "¥490,000"],
        ["华东区", "服装鞋帽", "¥90,000", "¥100,000", "¥110,000", "¥120,000", "¥420,000"],
        ["", "家居用品", "¥60,000", "¥65,000", "¥70,000", "¥75,000", "¥270,000"],
        ["", "小计", "¥250,000", "¥280,000", "¥310,000", "¥340,000", "¥1,180,000"],
        ["", "电子产品", "¥80,000", "¥90,000", "¥100,000", "¥110,000", "¥380,000"],
        ["华南区", "服装鞋帽", "¥70,000", "¥80,000", "¥90,000", "¥100,000", "¥340,000"],
        ["", "家居用品", "¥40,000", "¥45,000", "¥50,000", "¥55,000", "¥190,000"],
        ["", "小计", "¥190,000", "¥215,000", "¥240,000", "¥265,000", "¥910,000"],
        ["总计", "", "¥690,000", "¥775,000", "¥860,000", "¥945,000", "¥3,270,000"],
    ]
    
    table1 = Table(table1_data)
    table1_style = TableStyle([
        # 合并单元格
        ('SPAN', (0, 1), (0, 3)),  # 华北区
        ('SPAN', (0, 5), (0, 7)),  # 华东区
        ('SPAN', (0, 9), (0, 11)), # 华南区
        ('SPAN', (0, 13), (1, 13)), # 总计
        
        # 样式设置
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        
        # 小计行样式
        ('BACKGROUND', (0, 4), (-1, 4), colors.lightgrey),
        ('BACKGROUND', (0, 8), (-1, 8), colors.lightgrey),
        ('BACKGROUND', (0, 12), (-1, 12), colors.lightgrey),
        ('BACKGROUND', (0, 13), (-1, 13), colors.grey),
        ('TEXTCOLOR', (0, 13), (-1, 13), colors.white),
        ('FONTNAME', (0, 4), (-1, 4), CHINESE_FONT),
        ('FONTNAME', (0, 8), (-1, 8), CHINESE_FONT),
        ('FONTNAME', (0, 12), (-1, 12), CHINESE_FONT),
        ('FONTNAME', (0, 13), (-1, 13), CHINESE_FONT),
        
        # 网格线
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        
        # 字体设置
        ('FONTNAME', (0, 1), (-1, 12), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, 13), 9),
        ('TOPPADDING', (0, 1), (-1, 13), 4),
        ('BOTTOMPADDING', (0, 1), (-1, 13), 4),
    ])
    table1.setStyle(table1_style)
    story.append(table1)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格2：带有合并单元格的项目计划表
    story.append(Paragraph("表格2: 项目计划表", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table2_data = [
        ["项目阶段", "任务编号", "任务名称", "负责人", "开始日期", "结束日期", "状态"],
        ["", "T001", "需求分析", "张三", "2023-01-01", "2023-01-15", "已完成"],
        ["规划阶段", "T002", "技术选型", "李四", "2023-01-10", "2023-01-20", "已完成"],
        ["", "T003", "项目计划", "王五", "2023-01-15", "2023-01-25", "已完成"],
        ["", "T004", "系统设计", "赵六", "2023-01-26", "2023-02-15", "已完成"],
        ["设计阶段", "T005", "数据库设计", "钱七", "2023-02-01", "2023-02-20", "已完成"],
        ["", "T006", "接口设计", "孙八", "2023-02-10", "2023-02-28", "已完成"],
        ["", "T007", "前端开发", "周九", "2023-03-01", "2023-04-15", "进行中"],
        ["开发阶段", "T008", "后端开发", "吴十", "2023-03-01", "2023-04-20", "进行中"],
        ["", "T009", "数据库开发", "郑十一", "2023-03-10", "2023-04-10", "进行中"],
        ["", "T010", "单元测试", "王十二", "2023-04-16", "2023-04-30", "未开始"],
        ["测试阶段", "T011", "集成测试", "李十三", "2023-05-01", "2023-05-15", "未开始"],
        ["", "T012", "系统测试", "张十四", "2023-05-16", "2023-05-31", "未开始"],
    ]
    
    table2 = Table(table2_data)
    table2_style = TableStyle([
        # 合并单元格
        ('SPAN', (0, 1), (0, 3)),  # 规划阶段
        ('SPAN', (0, 4), (0, 6)),  # 设计阶段
        ('SPAN', (0, 7), (0, 9)),  # 开发阶段
        ('SPAN', (0, 10), (0, 12)), # 测试阶段
        
        # 样式设置
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        
        # 阶段背景色
        ('BACKGROUND', (0, 1), (0, 3), colors.lightblue),
        ('BACKGROUND', (0, 4), (0, 6), colors.lightgreen),
        ('BACKGROUND', (0, 7), (0, 9), colors.lightyellow),
        ('BACKGROUND', (0, 10), (0, 12), colors.lavender),
        
        # 网格线
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        
        # 字体设置
        ('FONTNAME', (0, 1), (-1, 12), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, 12), 8),
        ('TOPPADDING', (0, 1), (-1, 12), 3),
        ('BOTTOMPADDING', (0, 1), (-1, 12), 3),
    ])
    table2.setStyle(table2_style)
    story.append(table2)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加说明文本
    story.append(Paragraph("以上两个表格包含了合并单元格的复杂结构：", styles['BodyText']))
    story.append(Paragraph("1. 表格1是销售分析表，使用了行合并来展示不同区域的销售数据", styles['BodyText']))
    story.append(Paragraph("2. 表格2是项目计划表，使用了行合并来展示不同阶段的任务", styles['BodyText']))
    story.append(Paragraph("这些表格用于测试PDF提取工具对复杂表格结构的识别和提取能力。", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 4: {output_path}")


def generate_test_pdf_5(output_path):
    """
    生成测试PDF 5：包含无边框表格（用于测试文本对齐模拟表格功能）
    表格排布：没有网格线的表格，仅通过文本对齐呈现
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 5: 无边框表格示例", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，包含无边框表格，用于测试PDF提取工具的文本对齐模拟表格功能。", styles['BodyText']))
    story.append(Paragraph("表格没有网格线，仅通过文本对齐呈现，需要使用文本位置来识别表格结构。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 表格1：无边框的产品价格表
    story.append(Paragraph("表格1: 产品价格表（无边框）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    # 创建无边框表格数据
    table1_data = [
        ["产品名称", "单价", "库存数量", "状态"],
        ["笔记本电脑", "¥5,999", "150", "有货"],
        ["无线耳机", "¥899", "300", "有货"],
        ["机械键盘", "¥459", "80", "缺货"],
        ["游戏鼠标", "¥299", "200", "有货"],
        ["显示器", "¥1,999", "50", "有货"],
    ]
    
    # 创建无边框表格
    table1 = Table(table1_data)
    
    # 设置无边框表格样式
    table1_style = TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        # 没有网格线，仅通过文本对齐呈现
    ])
    
    table1.setStyle(table1_style)
    story.append(table1)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格2：无边框的销售数据
    story.append(Paragraph("表格2: 月度销售数据（无边框）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table2_data = [
        ["月份", "销售额", "利润", "增长率"],
        ["1月", "¥120,000", "¥25,000", "5.2%"],
        ["2月", "¥135,000", "¥28,000", "12.5%"],
        ["3月", "¥150,000", "¥32,000", "11.1%"],
        ["4月", "¥142,000", "¥30,000", "-5.3%"],
        ["5月", "¥160,000", "¥35,000", "12.7%"],
        ["6月", "¥175,000", "¥38,000", "9.4%"],
    ]
    
    table2 = Table(table2_data)
    
    table2_style = TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
    ])
    
    table2.setStyle(table2_style)
    story.append(table2)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加说明文本
    story.append(Paragraph("以上两个表格都是无边框表格，没有网格线，仅通过文本对齐呈现。", styles['BodyText']))
    story.append(Paragraph("这种表格需要使用文本对齐模拟表格功能来识别和提取。", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 5: {output_path}")


def generate_test_pdf_6(output_path):
    """
    生成测试PDF 6：包含带斜线表头的表格
    表格排布：带有斜线表头的复杂表格
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 6: 带斜线表头表格示例", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，包含带斜线表头的表格，用于测试PDF提取工具对复杂表头的处理能力。", styles['BodyText']))
    story.append(Paragraph("斜线表头通常用于表示两个维度的交叉数据。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 表格1：带斜线表头的销售分析表
    story.append(Paragraph("表格1: 销售分析表（带斜线表头）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    # 创建带斜线表头的表格数据
    # 由于reportlab不直接支持斜线表头，我们使用文本模拟
    table1_data = [
        ["", "Q1", "Q2", "Q3", "Q4"],
        ["产品A", "¥120,000", "¥135,000", "¥150,000", "¥165,000"],
        ["产品B", "¥95,000", "¥105,000", "¥115,000", "¥125,000"],
        ["产品C", "¥80,000", "¥90,000", "¥100,000", "¥110,000"],
        ["合计", "¥295,000", "¥330,000", "¥365,000", "¥400,000"],
    ]
    
    # 创建表格
    table1 = Table(table1_data)
    
    # 设置表格样式
    table1_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        # 合计行样式
        ('BACKGROUND', (0, 4), (-1, 4), colors.lightgrey),
        ('FONTNAME', (0, 4), (-1, 4), CHINESE_FONT),
    ])
    
    table1.setStyle(table1_style)
    story.append(table1)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格2：带斜线表头的人员配置表
    story.append(Paragraph("表格2: 人员配置表（带斜线表头）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table2_data = [
        ["", "技术部", "市场部", "财务部", "人事部"],
        ["高级职位", "5人", "3人", "2人", "2人"],
        ["中级职位", "10人", "8人", "5人", "4人"],
        ["初级职位", "15人", "12人", "8人", "6人"],
        ["合计", "30人", "23人", "15人", "12人"],
    ]
    
    table2 = Table(table2_data)
    
    table2_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgreen),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        # 合计行样式
        ('BACKGROUND', (0, 4), (-1, 4), colors.lightgrey),
        ('FONTNAME', (0, 4), (-1, 4), CHINESE_FONT),
    ])
    
    table2.setStyle(table2_style)
    story.append(table2)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加说明文本
    story.append(Paragraph("以上两个表格都带有斜线表头的概念，第一个单元格为空，表示两个维度的交叉。", styles['BodyText']))
    story.append(Paragraph("这种表格结构在实际业务中很常见，用于展示交叉分析数据。", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 6: {output_path}")


def generate_test_pdf_7(output_path):
    """
    生成测试PDF 7：包含混合表格（部分有边框，部分无边框）
    表格排布：混合样式的表格
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # 添加标题
    story.append(Paragraph("测试PDF 7: 混合表格示例", styles['Title']))
    story.append(Spacer(1, 0.2*inch))
    
    # 添加文本段落
    story.append(Paragraph("这是一个测试PDF文件，包含混合样式的表格，部分有边框，部分无边框。", styles['BodyText']))
    story.append(Paragraph("用于测试PDF提取工具在复杂环境下的表格识别和提取能力。", styles['BodyText']))
    story.append(Spacer(1, 0.2*inch))
    
    # 表格1：有边框的主表
    story.append(Paragraph("表格1: 订单明细表（有边框）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table1_data = [
        ["订单号", "客户名称", "产品", "数量", "金额", "状态"],
        ["ORD001", "张三", "笔记本电脑", "2", "¥11,998", "已发货"],
        ["ORD002", "李四", "无线耳机", "5", "¥4,495", "已收货"],
        ["ORD003", "王五", "机械键盘", "1", "¥459", "处理中"],
        ["ORD004", "赵六", "显示器", "3", "¥5,997", "已发货"],
    ]
    
    table1 = Table(table1_data)
    
    table1_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
    ])
    
    table1.setStyle(table1_style)
    story.append(table1)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格2：无边框的汇总信息
    story.append(Paragraph("表格2: 订单汇总信息（无边框）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table2_data = [
        ["总订单数", "4"],
        ["总金额", "¥22,949"],
        ["已发货订单", "2"],
        ["处理中订单", "1"],
        ["已收货订单", "1"],
        ["平均订单金额", "¥5,737"],
    ]
    
    table2 = Table(table2_data)
    
    table2_style = TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ])
    
    table2.setStyle(table2_style)
    story.append(table2)
    story.append(Spacer(1, 0.3*inch))
    
    # 表格3：混合边框的统计数据
    story.append(Paragraph("表格3: 月度订单统计（混合边框）", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    table3_data = [
        ["月份", "订单数", "金额"],
        ["1月", "15", "¥85,000"],
        ["2月", "18", "¥102,000"],
        ["3月", "22", "¥125,000"],
        ["4月", "20", "¥115,000"],
        ["合计", "75", "¥427,000"],
    ]
    
    table3 = Table(table3_data)
    
    table3_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lavender),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), CHINESE_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        # 只有标题行和数据行有边框
        ('LINEABOVE', (0, 0), (-1, 0), 1, colors.black),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.black),
        ('LINEBELOW', (0, 4), (-1, 4), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), CHINESE_FONT),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
        # 合计行样式
        ('BACKGROUND', (0, 4), (-1, 4), colors.lightgrey),
        ('FONTNAME', (0, 4), (-1, 4), CHINESE_FONT),
    ])
    
    table3.setStyle(table3_style)
    story.append(table3)
    story.append(Spacer(1, 0.2*inch))
    
    # 添加说明文本
    story.append(Paragraph("以上三个表格展示了不同的边框样式：", styles['BodyText']))
    story.append(Paragraph("1. 表格1：完整边框，所有单元格都有网格线", styles['BodyText']))
    story.append(Paragraph("2. 表格2：无边框，仅通过文本对齐呈现", styles['BodyText']))
    story.append(Paragraph("3. 表格3：混合边框，只有标题行和合计行有横线", styles['BodyText']))
    story.append(Paragraph("这些不同样式的表格用于测试PDF提取工具在复杂环境下的表格识别能力。", styles['BodyText']))
    
    # 生成PDF
    doc.build(story)
    print(f"已生成测试PDF 7: {output_path}")


def main():
    """主函数"""
    # 创建测试PDF目录
    test_dir = os.path.join(os.path.dirname(__file__), 'test_pdfs')
    if not os.path.exists(test_dir):
        os.makedirs(test_dir)
        print(f"创建测试PDF目录: {test_dir}")
    
    # 生成测试PDF文件
    generate_test_pdf_1(os.path.join(test_dir, 'test_pdf_1_sales_report.pdf'))
    generate_test_pdf_2(os.path.join(test_dir, 'test_pdf_2_employees.pdf'))
    generate_test_pdf_3(os.path.join(test_dir, 'test_pdf_3_various_tables.pdf'))
    generate_test_pdf_4(os.path.join(test_dir, 'test_pdf_4_complex_tables.pdf'))
    generate_test_pdf_5(os.path.join(test_dir, 'test_pdf_5_no_border_tables.pdf'))
    generate_test_pdf_6(os.path.join(test_dir, 'test_pdf_6_diagonal_header_tables.pdf'))
    generate_test_pdf_7(os.path.join(test_dir, 'test_pdf_7_mixed_tables.pdf'))
    
    print("\n所有测试PDF文件已生成完成！")
    print(f"文件位置: {test_dir}")


if __name__ == '__main__':
    main()
