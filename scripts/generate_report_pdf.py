from pathlib import Path
import csv

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, KeepTogether
)


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "抗衰原料候选分析报告.pdf"
FONT = Path(r"C:\Windows\Fonts\simhei.ttf")
pdfmetrics.registerFont(TTFont("CN", str(FONT)))

PAGE_W, PAGE_H = A4
TEXT = colors.HexColor("#111111")
MUTED = TEXT
TABLE_HEADER = colors.HexColor("#E5E5E5")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CNTitle", fontName="CN", fontSize=22, leading=30,
                          textColor=TEXT, alignment=TA_CENTER, spaceAfter=12))
styles.add(ParagraphStyle(name="CNSub", fontName="CN", fontSize=10.5, leading=16,
                          textColor=MUTED, alignment=TA_CENTER, spaceAfter=18))
styles.add(ParagraphStyle(name="CNH1", fontName="CN", fontSize=15, leading=22,
                          textColor=TEXT, spaceBefore=8, spaceAfter=8))
styles.add(ParagraphStyle(name="CNH2", fontName="CN", fontSize=11.5, leading=17,
                          textColor=TEXT, spaceBefore=6, spaceAfter=5))
styles.add(ParagraphStyle(name="CNBody", fontName="CN", fontSize=9.4, leading=15,
                          textColor=TEXT, spaceAfter=6))
styles.add(ParagraphStyle(name="CNSmall", fontName="CN", fontSize=7.8, leading=11.5,
                          textColor=MUTED))
styles.add(ParagraphStyle(name="CNCallout", fontName="CN", fontSize=10.2, leading=16,
                          textColor=TEXT, spaceAfter=10))


def P(text, style="CNBody"):
    return Paragraph(text, styles[style])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("CN", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "公开证据驱动的抗衰活性物候选优先级分析")
    canvas.drawRightString(PAGE_W - 18 * mm, 10 * mm, f"{doc.page}")
    canvas.restoreState()


with (ROOT / "data" / "candidate_ranking.csv").open(encoding="utf-8-sig") as f:
    ranking = list(csv.DictReader(f))

top_rows = [[P("排名", "CNSmall"), P("候选", "CNSmall"), P("综合分", "CNSmall"), P("决策", "CNSmall")]]
for row in ranking[:8]:
    top_rows.append([
        P(row["rank"], "CNSmall"), P(row["ingredient_name"], "CNSmall"),
        P(row["total_score"], "CNSmall"), P(row["decision_tier"], "CNSmall")
    ])

story = []
story += [Spacer(1, 20 * mm), P("公开证据驱动的抗衰活性物候选优先级分析", "CNTitle"),
          P("15种明确INCI候选｜50条可追溯证据｜1,472个公开护肤产品", "CNSub")]
story += [P("执行摘要", "CNH1"),
          P("本项目模拟化妆品研发前期的“资料检索—证据核验—数据标准化—候选排序—实验建议”流程。使用AI加速检索与字段初提取，由人工负责来源选择、研究设计判断、评分规则和结论边界；使用Python、Pandas完成市场成分表的清洗、拆分、去重、精确INCI映射和统计。", "CNCallout"),
          P("核心结论：烟酰胺、依克多因和腺苷进入第一梯队，但三者不能互换。视黄醇等高证据原料仍可能因稳定性、耐受性或递送问题降低研发优先级。评分只用于确定下一步验证顺序，不代表临床结论。"),
          Image(str(ROOT / "charts" / "candidate_ranking.png"), width=165*mm, height=147*mm)]

story += [PageBreak(), P("1. 数据与方法", "CNH1"),
          P("科学证据层", "CNH2"),
          P("建立一条来源一行的证据表，保留INCI、研究设计、样本量、制剂范围、结果、局限、PMID/DOI或官方链接。不同浓度、剂型、人群、部位、周期和终点不直接视为等价。"),
          P("市场数据层", "CNH2"),
          P("将1,472个公开产品的逗号分隔成分字符串拆分为产品—成分长表，统一大小写、空格和标点，按产品与标准化成分去重，再与明确INCI同义名表连接。出现次数不进入功效评分。"),
          P("透明评分", "CNH2"),
          P("人体证据30% + 安全性25% + 稳定性20% + 配方可行性15% + 数据完整度10%。每个分数绑定证据ID、理由和不确定性，并使用稳定性优先权重做敏感性分析。"),
          P("质量检查", "CNH2"),
          P("50条证据、15个候选；重复证据ID=0，缺失来源链接=0，未知证据引用=0，越界评分=0。"),
          Image(str(ROOT / "charts" / "score_profile_heatmap.png"), width=165*mm, height=139*mm)]

table = Table(top_rows, colWidths=[16*mm, 42*mm, 25*mm, 43*mm], repeatRows=1)
table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), TABLE_HEADER), ("TEXTCOLOR", (0,0), (-1,0), TEXT),
    ("FONTNAME", (0,0), (-1,-1), "CN"), ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#AEB9B1")),
    ("BACKGROUND", (0,1), (-1,-1), colors.white), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
    ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5),
]))

story += [PageBreak(), P("2. 关键发现与决策", "CNH1"), table, Spacer(1, 6*mm),
          P("第一梯队的含义", "CNH2"),
          P("烟酰胺更偏多功效平衡；依克多因的人体研究支持水合、表面结构和弹性，但长期面部抗皱终点需加强；腺苷具有随机安慰剂对照产品证据，但需关注企业参与和剂型外推。"),
          P("共同研发瓶颈", "CNH2"),
          P("视黄醇、抗坏血酸、生育酚、阿魏酸、积雪草苷和白藜芦醇的主要问题不是“有没有机制”，而是具体成品能否在目标浓度、pH、包装和载体下稳定、可递送且耐受。"),
          P("肽类", "CNH2"),
          P("棕榈酰五肽-4具有直接双盲载体对照证据，但独立复现有限；乙酰基六肽-8的正向研究更依赖微针等递送系统，因此普通涂抹配方必须保留递送系统对照。"),
          Image(str(ROOT / "charts" / "public_dataset_occurrence.png"), width=165*mm, height=147*mm),
          P("注：出现频次只反映该公开样本中的精确INCI匹配，不代表浓度、销量、功效或安全性。", "CNSmall")]

decision_rows = [
    [P("决策层", "CNSmall"), P("候选", "CNSmall"), P("下一步", "CNSmall")],
    [P("优先验证", "CNSmall"), P("烟酰胺、依克多因、腺苷、透明质酸钠、补骨脂酚、棕榈酰五肽-4", "CNSmall"), P("浓度、剂型、分子量或人群对照", "CNSmall")],
    [P("条件验证", "CNSmall"), P("视黄醇、辅酶Q10、乙酰基六肽-8", "CNSmall"), P("同步解决耐受、载体或递送问题", "CNSmall")],
    [P("制剂优先", "CNSmall"), P("抗坏血酸、生育酚、阿魏酸", "CNSmall"), P("pH、光热、氧、溶剂与包材", "CNSmall")],
    [P("补证据/递送", "CNSmall"), P("积雪草苷、白藜芦醇", "CNSmall"), P("单体人体证据与递送体系", "CNSmall")],
]
dt = Table(decision_rows, colWidths=[27*mm, 84*mm, 55*mm], repeatRows=1)
dt.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), TABLE_HEADER), ("TEXTCOLOR", (0,0), (-1,0), TEXT),
    ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#AEB9B1")),
    ("VALIGN", (0,0), (-1,-1), "TOP"), ("FONTNAME", (0,0), (-1,-1), "CN"),
    ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6),
]))

story += [PageBreak(), P("3. 推荐验证路径", "CNH1"), dt, Spacer(1, 7*mm),
          P("阶段一｜配方与稳定性", "CNH2"),
          P("设置浓度、剂型、分子量、载体、pH、避光与包装条件；在4℃、25℃、40℃及光照条件下记录活性含量、pH、黏度、外观、冻融和包材相容性。"),
          P("阶段二｜体外功效与安全", "CNH2"),
          P("预先固定主要终点，设置载体、阳性和浓度梯度对照，评估细胞活力、胶原/MMP、抗氧化、炎症或屏障相关指标。"),
          P("阶段三｜人体功效", "CNH2"),
          P("采用随机、双盲、载体对照；适合时使用左右半脸设计。预先定义皱纹深度等主要终点，并完整记录红斑、刺痛、脱屑、瘙痒和退出原因。样本量依据预期效应和功效计算。"),
          P("AI与实验联动", "CNH2"),
          P("将真实实验结果按原料、浓度、载体、批次和终点回填，与公开证据评分连接。对“初筛高/实验低”检查配方、终点和数据质量；对“初筛低/实验高”检查新证据和权重偏差；不覆盖旧版本。", "CNCallout"),
          P("主要局限", "CNH1"),
          P("不同研究不可直接等价；复方证据无法分离单体贡献；企业参与、小样本和发表偏倚影响外推；评分权重是透明假设而非行业标准；公开产品数据不含真实浓度和销量。"),
          P("代表性来源", "CNH1"),
          P("Pal-KTTKS：PMID 18492182；腺苷：PMID 18489289；依克多因：PMID 17519560；阿魏酸稳定性：PMID 22152493；积雪草苷递送：PMID 27486319；乙酰基六肽-8微针贴：PMID 33911590；生育酚CIR：PMID 30235959；腺苷CIR：DOI 10.1177/10915818231221790。", "CNSmall")]

doc = SimpleDocTemplate(str(OUT), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                        topMargin=16*mm, bottomMargin=16*mm, title="抗衰原料候选分析报告")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(f"PDF written: {OUT}")
