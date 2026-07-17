from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = ROOT / "notebook" / "ingredient_prioritization.ipynb"


nb = nbf.v4.new_notebook()
nb["metadata"]["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}

cells = []

cells.append(nbf.v4.new_markdown_cell("""# 公开证据驱动的抗衰活性物候选优先级分析

## 摘要

- 本项目对15种明确INCI候选原料建立50条可追溯证据记录，并使用五维透明评分进行研发前期初筛。
- 候选覆盖经典活性物、抗氧化剂、屏障成分、肽类和递送依赖型成分；排名用于确定下一轮验证优先级，不用于宣称“最佳原料”。
- 另引入1472个公开护肤产品的成分表，将其拆分为产品—成分长表，用于名称标准化、去重、筛选、关联和候选原料出现频次分析。
- 评分用于缩小后续验证范围，不代表临床结论，也不能替代配方稳定性、安全性和人体功效评价。
"""))

cells.append(nbf.v4.new_markdown_cell("""## 背景与方法

目标：在公开证据范围内，识别值得优先进入后续配方与功效验证的抗衰活性物，同时保留每项判断的来源和局限。

### 关键假设

- 评分是与证据编号绑定的人工判断，不是行业标准或机器学习预测。
- 不同配方、浓度、人群、部位、周期和终点不视为直接等价。
- 公开产品数据集只用于成分名称处理和出现频次分析，不进入功效及安全评分。
- 产品成分表不能证明添加浓度、销量、功效或安全性。
"""))

cells.append(nbf.v4.new_markdown_cell("## 数据\n\n### 1. 读取科学证据、评分表、决策表和公开产品数据"))

cells.append(nbf.v4.new_code_cell("""from pathlib import Path
import re

import pandas as pd
import matplotlib.pyplot as plt

project_root = Path.cwd()
if project_root.name == 'notebook':
    project_root = project_root.parent

data_dir = project_root / 'data'
charts_dir = project_root / 'charts'
charts_dir.mkdir(exist_ok=True)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

evidence = pd.read_csv(data_dir / 'evidence.csv')
assessment = pd.read_csv(data_dir / 'ingredient_assessment.csv')
decisions = pd.read_csv(data_dir / 'candidate_decisions.csv')
products_raw = pd.read_csv(data_dir / 'cosmetics_public.csv')

print(f'科学证据记录：{len(evidence)}')
print(f'候选原料：{len(assessment)}')
print(f'公开产品记录：{len(products_raw)}')
"""))

cells.append(nbf.v4.new_markdown_cell("### 2. 校验科学证据与评分输入"))

cells.append(nbf.v4.new_code_cell("""required_evidence_columns = {
    'evidence_id', 'ingredient_name', 'source_type', 'key_finding',
    'limitations', 'identifier', 'source_url', 'verified'
}
required_assessment_columns = {
    'ingredient_name', 'inci_name', 'human_evidence_score',
    'safety_score', 'stability_score',
    'formulation_feasibility_score', 'data_completeness_score',
    'score_rationale', 'supporting_evidence_ids'
}

assert required_evidence_columns.issubset(evidence.columns)
assert required_assessment_columns.issubset(assessment.columns)
assert not evidence['evidence_id'].duplicated().any(), 'Duplicate evidence_id found'
assert not assessment['ingredient_name'].duplicated().any(), 'Duplicate candidate found'
assert evidence['source_url'].notna().all(), 'Missing source URL found'
assert evidence['identifier'].notna().all(), 'Missing source identifier found'

score_columns = [
    'human_evidence_score', 'safety_score', 'stability_score',
    'formulation_feasibility_score', 'data_completeness_score'
]
for column in score_columns:
    assert assessment[column].between(1, 5).all(), f'{column} must be between 1 and 5'

known_ids = set(evidence['evidence_id'])
referenced_ids = set(
    assessment['supporting_evidence_ids']
    .str.split('|', regex=False).explode().str.strip()
)
unknown_ids = referenced_ids - known_ids
assert not unknown_ids, f'Unknown evidence IDs: {unknown_ids}'

evidence_counts = (
    evidence[evidence['ingredient_name'] != '多原料']
    .groupby('ingredient_name')
    .agg(
        evidence_records=('evidence_id', 'count'),
        verified_records=('verified', lambda s: s.astype(str).str.lower().eq('yes').sum()),
        human_records=('human_evidence', lambda s: s.astype(str).str.lower().eq('yes').sum())
    )
    .reset_index()
)

quality_summary = pd.DataFrame({
    'check': ['evidence_rows', 'candidate_rows', 'duplicate_evidence_ids',
              'missing_source_urls', 'unknown_supporting_ids', 'out_of_range_scores'],
    'value': [len(evidence), len(assessment),
              int(evidence['evidence_id'].duplicated().sum()),
              int(evidence['source_url'].isna().sum()),
              len(unknown_ids),
              int((~assessment[score_columns].apply(lambda s: s.between(1, 5))).sum().sum())]
})
quality_summary
"""))

cells.append(nbf.v4.new_markdown_cell("### 3. 清洗并拆分 1,472 条公开产品成分表"))

cells.append(nbf.v4.new_code_cell("""products = products_raw.copy()
products.columns = (
    products.columns.str.strip().str.lower()
    .str.replace(r'[^a-z0-9]+', '_', regex=True).str.strip('_')
)
products['price'] = pd.to_numeric(products['price'], errors='coerce')
products['rank'] = pd.to_numeric(products['rank'], errors='coerce')
products = products.drop_duplicates().reset_index(drop=True)
products.insert(0, 'product_id', range(1, len(products) + 1))

ingredient_long = (
    products[['product_id', 'brand', 'name', 'label', 'ingredients']]
    .assign(ingredient_raw=lambda x: x['ingredients'].str.split(','))
    .explode('ingredient_raw')
)
ingredient_long['ingredient_raw'] = ingredient_long['ingredient_raw'].astype(str).str.strip()
ingredient_long['ingredient_normalized'] = (
    ingredient_long['ingredient_raw'].str.upper()
    .str.replace(r'\\s+', ' ', regex=True)
    .str.replace(r'[.;]+$', '', regex=True)
    .str.strip()
)
ingredient_long = ingredient_long[ingredient_long['ingredient_normalized'].ne('')]
ingredient_long = ingredient_long.drop_duplicates(
    subset=['product_id', 'ingredient_normalized']
).reset_index(drop=True)

public_quality = pd.DataFrame({
    'metric': ['raw_products', 'clean_products', 'long_ingredient_rows',
               'unique_normalized_ingredients', 'missing_price', 'missing_rank'],
    'value': [len(products_raw), len(products), len(ingredient_long),
              ingredient_long['ingredient_normalized'].nunique(),
              products['price'].isna().sum(), products['rank'].isna().sum()]
})
public_quality
"""))

cells.append(nbf.v4.new_markdown_cell("### 4. 匹配候选原料别名，不将产品出现频次视为功效"))

cells.append(nbf.v4.new_code_cell("""candidate_aliases = {
    '视黄醇': ['RETINOL'],
    '烟酰胺': ['NIACINAMIDE'],
    '抗坏血酸': ['ASCORBIC ACID', 'L-ASCORBIC ACID'],
    '辅酶Q10': ['UBIQUINONE', 'COENZYME Q10', 'COQ10'],
    '白藜芦醇': ['RESVERATROL', 'TRANS-RESVERATROL'],
    '透明质酸钠': ['SODIUM HYALURONATE'],
    '补骨脂酚': ['BAKUCHIOL'],
    '神经酰胺NP': ['CERAMIDE NP', 'CERAMIDE 3'],
    '生育酚': ['TOCOPHEROL'],
    '阿魏酸': ['FERULIC ACID'],
    '积雪草苷': ['MADECASSOSIDE'],
    '依克多因': ['ECTOIN'],
    '棕榈酰五肽-4': ['PALMITOYL PENTAPEPTIDE-4'],
    '乙酰基六肽-8': ['ACETYL HEXAPEPTIDE-8', 'ACETYL HEXAPEPTIDE-8 AMIDE'],
    '腺苷': ['ADENOSINE'],
}

alias_rows = [
    {'ingredient_name': ingredient, 'ingredient_normalized': alias}
    for ingredient, aliases in candidate_aliases.items()
    for alias in aliases
]
alias_table = pd.DataFrame(alias_rows)

candidate_matches = ingredient_long.merge(
    alias_table, on='ingredient_normalized', how='inner'
)
candidate_occurrence = (
    candidate_matches.groupby('ingredient_name')['product_id'].nunique()
    .reindex(assessment['ingredient_name'], fill_value=0)
    .rename('matched_products').reset_index()
)
candidate_occurrence['product_share_pct'] = (
    candidate_occurrence['matched_products'] / len(products) * 100
).round(2)
candidate_occurrence = candidate_occurrence.merge(
    assessment[['ingredient_name', 'inci_name']], on='ingredient_name', how='left'
)
candidate_occurrence.sort_values('matched_products', ascending=False)
"""))

cells.append(nbf.v4.new_markdown_cell("## 结果\n\n### 5. 计算基线评分与敏感性排名"))

cells.append(nbf.v4.new_code_cell("""weights = {
    'human_evidence_score': 0.30,
    'safety_score': 0.25,
    'stability_score': 0.20,
    'formulation_feasibility_score': 0.15,
    'data_completeness_score': 0.10,
}
stability_focused_weights = {
    'human_evidence_score': 0.25,
    'safety_score': 0.20,
    'stability_score': 0.30,
    'formulation_feasibility_score': 0.15,
    'data_completeness_score': 0.10,
}
assert abs(sum(weights.values()) - 1.0) < 1e-9
assert abs(sum(stability_focused_weights.values()) - 1.0) < 1e-9

assessment['total_score'] = sum(
    assessment[column] * weight for column, weight in weights.items()
).round(2)
assessment['stability_focused_score'] = sum(
    assessment[column] * weight for column, weight in stability_focused_weights.items()
).round(2)

ranking = (
    assessment.merge(evidence_counts, on='ingredient_name', how='left')
    .merge(candidate_occurrence[['ingredient_name', 'matched_products', 'product_share_pct']],
           on='ingredient_name', how='left')
    .merge(decisions, on='ingredient_name', how='left')
    .sort_values(['total_score', 'human_evidence_score'], ascending=False)
    .reset_index(drop=True)
)
ranking.insert(0, 'rank', range(1, len(ranking) + 1))
ranking['stability_focused_rank'] = (
    ranking['stability_focused_score'].rank(ascending=False, method='min').astype(int)
)
ranking['rank_change'] = ranking['rank'] - ranking['stability_focused_rank']

ranking[[
    'rank', 'ingredient_name', 'inci_name', 'total_score',
    'stability_focused_score', 'stability_focused_rank', 'rank_change',
    'evidence_records', 'human_records', 'matched_products', 'decision_tier'
]]
"""))

cells.append(nbf.v4.new_markdown_cell("### 6. 可视化结果"))

cells.append(nbf.v4.new_code_cell("""plot_data = ranking.sort_values('total_score')
colors = ['#A8B89A'] * len(plot_data)
for i in range(max(0, len(plot_data) - 3), len(plot_data)):
    colors[i] = '#4F6F52'

fig, ax = plt.subplots(figsize=(9, 8))
ax.barh(plot_data['ingredient_name'], plot_data['total_score'], color=colors,
        edgecolor='#33413A', linewidth=0.5)
ax.set_xlim(0, 5)
ax.set_xlabel('综合初筛分（1—5）')
ax.set_ylabel('候选原料')
ax.set_title('候选原料综合评分排名')
for index, value in enumerate(plot_data['total_score']):
    ax.text(value + 0.04, index, f'{value:.2f}', va='center')
ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout()
fig.savefig(charts_dir / 'candidate_ranking.png', dpi=220, bbox_inches='tight')
plt.show()
"""))

cells.append(nbf.v4.new_code_cell("""score_labels = {
    'human_evidence_score': '人体证据',
    'safety_score': '安全性',
    'stability_score': '稳定性',
    'formulation_feasibility_score': '配方可行性',
    'data_completeness_score': '数据完整性',
}
heatmap_data = ranking.set_index('ingredient_name')[list(score_labels)].rename(columns=score_labels)

fig, ax = plt.subplots(figsize=(9.5, 8))
image = ax.imshow(heatmap_data.values, cmap='YlGnBu', vmin=1, vmax=5, aspect='auto')
ax.set_xticks(range(len(heatmap_data.columns)), heatmap_data.columns)
ax.set_yticks(range(len(heatmap_data.index)), heatmap_data.index)
ax.set_title('候选原料五维评分矩阵')
for i in range(heatmap_data.shape[0]):
    for j in range(heatmap_data.shape[1]):
        value = heatmap_data.iloc[i, j]
        ax.text(j, i, f'{value:.0f}', ha='center', va='center',
                color='white' if value >= 4 else '#222222')
fig.colorbar(image, ax=ax, label='评分（1—5）')
fig.tight_layout()
fig.savefig(charts_dir / 'score_profile_heatmap.png', dpi=220, bbox_inches='tight')
plt.show()
"""))

cells.append(nbf.v4.new_code_cell("""coverage = ranking.sort_values('evidence_records')
fig, ax = plt.subplots(figsize=(9, 8))
ax.barh(coverage['ingredient_name'], coverage['evidence_records'],
        color='#D7DFD0', edgecolor='#657565', label='全部证据')
ax.barh(coverage['ingredient_name'], coverage['human_records'],
        color='#D49A2A', edgecolor='#8A641E', label='人体证据')
ax.set_xlabel('证据记录数')
ax.set_ylabel('候选原料')
ax.set_title('候选原料证据覆盖情况')
ax.legend(frameon=False)
ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout()
fig.savefig(charts_dir / 'evidence_coverage.png', dpi=220, bbox_inches='tight')
plt.show()
"""))

cells.append(nbf.v4.new_code_cell("""occurrence_plot = candidate_occurrence.sort_values('matched_products')
occurrence_labels = occurrence_plot['ingredient_name'].str.replace('-', '‑', regex=False)
fig, ax = plt.subplots(figsize=(9, 8))
ax.barh(occurrence_labels, occurrence_plot['matched_products'],
        color='#6F8FAF', edgecolor='#40566D')
ax.set_xlabel('匹配到的唯一产品数（n=1,472）')
ax.set_ylabel('候选原料')
ax.set_title('公开产品数据中的候选原料出现频次')
for index, value in enumerate(occurrence_plot['matched_products']):
    ax.text(value + max(0.2, occurrence_plot['matched_products'].max() * 0.01),
            index, str(int(value)), va='center')
ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout()
fig.savefig(charts_dir / 'public_dataset_occurrence.png', dpi=220, bbox_inches='tight')
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("### 7. 保存可复用结果"))

cells.append(nbf.v4.new_code_cell("""products.to_csv(data_dir / 'cleaned_products.csv', index=False, encoding='utf-8-sig')
ingredient_long.to_csv(data_dir / 'product_ingredients_long.csv', index=False, encoding='utf-8-sig')
candidate_occurrence.to_csv(data_dir / 'candidate_occurrence.csv', index=False, encoding='utf-8-sig')
ranking.to_csv(data_dir / 'candidate_ranking.csv', index=False, encoding='utf-8-sig')
quality_summary.to_csv(data_dir / 'data_quality_summary.csv', index=False, encoding='utf-8-sig')
evidence[['evidence_id', 'ingredient_name', 'source_type', 'identifier', 'source_url']].to_csv(
    data_dir / 'source_index.csv', index=False, encoding='utf-8-sig'
)

print('已保存：清洗后产品表、产品—成分长表、候选出现频次、候选排名、质量检查和来源索引。')
"""))

cells.append(nbf.v4.new_markdown_cell("""## 总结

1. **第一梯队是验证优先级，不是“最佳原料”。** 烟酰胺、依克多因和腺苷均为4.00分；三者分别更偏多功效平衡、水合弹性和皱纹产品证据，需要用不同终点验证。
2. **公开产品出现频次不能当成功效证据。** 透明质酸钠、生育酚和烟酰胺出现较多，只显示名称清洗与市场数据匹配结果，不能证明添加浓度、销量或效果。
3. **制剂是多个候选的共同瓶颈。** 视黄醇、抗坏血酸、生育酚、阿魏酸、积雪草苷和白藜芦醇存在稳定性、溶解度、渗透或载体依赖问题。
4. **高分不消除证据局限。** 依克多因的人体抗皱终点仍需加强；腺苷研究包含企业参与；肽类的普通涂抹递送与独立复现仍是关键缺口。

### 下一步建议

- 优先对烟酰胺、依克多因、腺苷、透明质酸钠和补骨脂酚开展浓度、剂型或分子量对照验证。
- 对视黄醇、抗坏血酸、生育酚、阿魏酸、积雪草苷和白藜芦醇先完成制剂与稳定性验证。
- 对棕榈酰五肽-4和乙酰基六肽-8补充独立复现和普通涂抹递送对照。

### 局限

公开研究的浓度、配方、人群、部位和终点并不完全可比；五维评分包含人工判断；产品数据集存在选择偏差且不提供原料浓度。该结果仅用于研发前期候选排序。
"""))

nb["cells"] = cells
nbf.write(nb, NOTEBOOK_PATH)
print(f"Notebook written: {NOTEBOOK_PATH}")
