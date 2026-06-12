"""
PDF 导出服务
使用 reportlab 生成正式建议书风格的 PDF 文件
"""
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm, cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Frame, PageTemplate, BaseDocTemplate
)


# 注册中文字体（reportlab 内置 CID 字体，支持中文）
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))

# 页面尺寸
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 2.5 * cm


def _create_styles() -> dict[str, ParagraphStyle]:
    """创建 PDF 样式"""
    styles = {}

    # 标题样式 - 正式公文标题
    styles["title"] = ParagraphStyle(
        "Title",
        fontName="STSong-Light",
        fontSize=22,
        leading=30,
        alignment=TA_CENTER,
        spaceAfter=6 * mm,
        textColor=colors.HexColor("#1a1a2e"),
    )

    # 副标题
    styles["subtitle"] = ParagraphStyle(
        "Subtitle",
        fontName="STSong-Light",
        fontSize=11,
        leading=16,
        alignment=TA_CENTER,
        spaceAfter=10 * mm,
        textColor=colors.HexColor("#666666"),
    )

    # 章节标题
    styles["section_heading"] = ParagraphStyle(
        "SectionHeading",
        fontName="STSong-Light",
        fontSize=14,
        leading=22,
        spaceBefore=8 * mm,
        spaceAfter=4 * mm,
        textColor=colors.HexColor("#16213e"),
        borderWidth=0,
        borderPadding=0,
    )

    # 正文
    styles["body"] = ParagraphStyle(
        "Body",
        fontName="STSong-Light",
        fontSize=11,
        leading=20,
        alignment=TA_JUSTIFY,
        spaceAfter=3 * mm,
        textColor=colors.HexColor("#333333"),
    )

    # 元信息（标签、分类等）
    styles["meta"] = ParagraphStyle(
        "Meta",
        fontName="STSong-Light",
        fontSize=10,
        leading=16,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#555555"),
    )

    # 页脚
    styles["footer"] = ParagraphStyle(
        "Footer",
        fontName="STSong-Light",
        fontSize=8,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#999999"),
    )

    return styles


def _add_page_decorations(canvas, doc):
    """页面装饰：页眉页脚"""
    canvas.saveState()

    # 页眉红线
    canvas.setStrokeColor(colors.HexColor("#c0392b"))
    canvas.setLineWidth(1.5)
    canvas.line(MARGIN, PAGE_HEIGHT - MARGIN + 5 * mm, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - MARGIN + 5 * mm)

    # 页眉文字
    canvas.setFont("STSong-Light", 8)
    canvas.setFillColor(colors.HexColor("#999999"))
    canvas.drawString(MARGIN, PAGE_HEIGHT - MARGIN + 8 * mm, "诉求建议书")
    canvas.drawRightString(
        PAGE_WIDTH - MARGIN, PAGE_HEIGHT - MARGIN + 8 * mm,
        "抱怨诉求表达平台"
    )

    # 页脚线
    canvas.setStrokeColor(colors.HexColor("#dddddd"))
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, MARGIN - 5 * mm, PAGE_WIDTH - MARGIN, MARGIN - 5 * mm)

    # 页码
    canvas.setFont("STSong-Light", 8)
    canvas.setFillColor(colors.HexColor("#999999"))
    canvas.drawCentredString(
        PAGE_WIDTH / 2, MARGIN - 10 * mm,
        f"第 {doc.page} 页"
    )

    canvas.restoreState()


def _section_divider() -> HRFlowable:
    """章节分隔线"""
    return HRFlowable(
        width="100%",
        thickness=0.5,
        color=colors.HexColor("#e0e0e0"),
        spaceBefore=2 * mm,
        spaceAfter=2 * mm,
    )


def generate_proposal_pdf(
    title: str,
    complaint_content: str,
    suggestion_content: str,
    category: str,
    city: str,
    emotion_tag: str,
    ai_suggestion: Optional[str] = None,
    author_name: str = "匿名用户",
    created_at: Optional[datetime] = None,
) -> str:
    """
    生成正式建议书 PDF

    Args:
        title: 文档标题
        complaint_content: 问题描述
        suggestion_content: 改进建议
        category: 分类
        city: 城市
        emotion_tag: 情绪标签
        ai_suggestion: AI 分析结果（可选）
        author_name: 作者名称
        created_at: 创建时间

    Returns:
        生成的 PDF 文件路径
    """
    styles = _create_styles()
    generated_at = created_at or datetime.utcnow()

    # 创建临时文件
    temp_dir = tempfile.gettempdir()
    filename = f"proposal_{generated_at.strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(temp_dir, filename)

    # 构建 PDF 文档
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN + 8 * mm,
        bottomMargin=MARGIN + 5 * mm,
        title=title,
        author=author_name,
    )

    story = []

    # ==================== 标题区 ====================
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(title, styles["title"]))

    # 副标题信息
    subtitle_text = f"分类：{category}　｜　城市：{city}　｜　情绪：{emotion_tag}"
    story.append(Paragraph(subtitle_text, styles["subtitle"]))

    story.append(_section_divider())

    # ==================== 基本信息表格 ====================
    info_data = [
        [Paragraph("<b>文档编号</b>", styles["meta"]),
         Paragraph(generated_at.strftime("PSY-%Y%m%d%H%M%S"), styles["meta"]),
         Paragraph("<b>生成时间</b>", styles["meta"]),
         Paragraph(generated_at.strftime("%Y年%m月%d日 %H:%M"), styles["meta"])],
        [Paragraph("<b>提交人</b>", styles["meta"]),
         Paragraph(author_name, styles["meta"]),
         Paragraph("<b>所在城市</b>", styles["meta"]),
         Paragraph(city, styles["meta"])],
        [Paragraph("<b>诉求分类</b>", styles["meta"]),
         Paragraph(category, styles["meta"]),
         Paragraph("<b>情绪标签</b>", styles["meta"]),
         Paragraph(emotion_tag, styles["meta"])],
    ]

    info_table = Table(info_data, colWidths=[60, 130, 60, 130])
    info_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#555555")),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f8f9fa")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f8f9fa")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(info_table)

    # ==================== 问题描述 ====================
    story.append(_section_divider())
    story.append(Paragraph("一、问题描述", styles["section_heading"]))

    # 分段处理，保留换行
    for paragraph in complaint_content.split("\n"):
        paragraph = paragraph.strip()
        if paragraph:
            story.append(Paragraph(paragraph, styles["body"]))

    # ==================== 问题影响 ====================
    story.append(_section_divider())
    story.append(Paragraph("二、问题影响", styles["section_heading"]))

    impact_text = (
        f"本诉求涉及「{category}」领域，来自「{city}」地区。"
        f"诉求人当前情绪状态为「{emotion_tag}」，"
        f"反映出该问题对当事人的生活或工作已造成一定程度的困扰。"
        f"该类问题具有一定的普遍性和代表性，值得相关部门关注并采取改进措施。"
    )
    story.append(Paragraph(impact_text, styles["body"]))

    # ==================== 改进建议 ====================
    story.append(_section_divider())
    story.append(Paragraph("三、改进建议", styles["section_heading"]))

    for paragraph in suggestion_content.split("\n"):
        paragraph = paragraph.strip()
        if paragraph:
            story.append(Paragraph(paragraph, styles["body"]))

    # ==================== AI 分析结果 ====================
    if ai_suggestion:
        story.append(_section_divider())
        story.append(Paragraph("四、AI 分析结果", styles["section_heading"]))

        # 尝试解析结构化 AI 建议
        ai_text = ai_suggestion

        # 处理可能的 JSON 格式
        try:
            import json
            ai_data = json.loads(ai_suggestion)
            if isinstance(ai_data, dict):
                parts = []
                if ai_data.get("summary"):
                    parts.append(f"<b>问题概述：</b>{ai_data['summary']}")
                if ai_data.get("root_cause"):
                    parts.append(f"<b>根本原因：</b>{ai_data['root_cause']}")
                if ai_data.get("short_term_suggestions"):
                    suggestions = "；".join(ai_data["short_term_suggestions"])
                    parts.append(f"<b>短期建议：</b>{suggestions}")
                if ai_data.get("long_term_suggestions"):
                    suggestions = "；".join(ai_data["long_term_suggestions"])
                    parts.append(f"<b>长期建议：</b>{suggestions}")
                if parts:
                    ai_text = "<br/><br/>".join(parts)
        except (json.JSONDecodeError, TypeError):
            # 非 JSON 格式，直接使用原文
            pass

        for paragraph in ai_text.split("\n"):
            paragraph = paragraph.strip()
            if paragraph:
                story.append(Paragraph(paragraph, styles["body"]))

    # ==================== 声明 ====================
    story.append(_section_divider())
    story.append(Spacer(1, 5 * mm))

    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        fontName="STSong-Light",
        fontSize=9,
        leading=14,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#888888"),
    )
    story.append(Paragraph(
        "声明：本建议书由「抱怨诉求表达平台」自动生成，AI 分析结果仅供参考，"
        "不构成任何形式的法律或行政建议。如有疑问，请联系相关职能部门。",
        disclaimer_style
    ))

    story.append(Spacer(1, 8 * mm))

    # 落款
    sign_style = ParagraphStyle(
        "Sign",
        fontName="STSong-Light",
        fontSize=10,
        leading=16,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#555555"),
    )
    story.append(Paragraph(f"生成单位：抱怨诉求表达平台", sign_style))
    story.append(Paragraph(f"生成时间：{generated_at.strftime('%Y年%m月%d日 %H:%M:%S')} UTC", sign_style))

    # 构建 PDF
    doc.build(story, onFirstPage=_add_page_decorations, onLaterPages=_add_page_decorations)

    return filepath
