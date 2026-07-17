# 数据字典

## evidence.csv：来源级证据表

| 字段 | 含义 |
|---|---|
| evidence_id | 唯一证据编号 |
| ingredient_name | 候选原料中文名 |
| inci_name | 标准INCI名称 |
| source_type | 人体研究、综述、安全评估或制剂研究等 |
| study_design | 研究或评估设计 |
| human_evidence | 是否属于人体功效证据 |
| formulation_scope | 被测试的浓度、制剂或原料范围 |
| sample_size | 研究样本量；非人体研究可为空 |
| publication_year | 发表或评估年份 |
| key_finding | 在原研究范围内可支持的核心结论 |
| limitations | 研究局限与禁止外推的边界 |
| identifier | PMID、PMCID、DOI或官方报告编号 |
| source_url | 可追溯来源链接 |
| accessed_date | 本项目核验日期 |
| verified | 是否已人工打开来源核验 |

## ingredient_assessment.csv：原料级评估表

| 字段 | 含义 |
|---|---|
| ingredient_name / inci_name | 候选原料标识 |
| human_evidence_score | 人体功效证据1—5分 |
| safety_score | 安全性1—5分 |
| stability_score | 稳定性1—5分 |
| formulation_feasibility_score | 配方可行性1—5分 |
| data_completeness_score | 数据完整性1—5分 |
| score_rationale | 评分理由及主要边界 |
| supporting_evidence_ids | 与evidence.csv关联的证据编号 |
| assessment_status | 当前审核状态 |

## cosmetics_public.csv：公开产品级数据

原始字段包括Label、Brand、Name、Price、Rank、Ingredients及五类肤质适用标记。Notebook会标准化为小写蛇形字段名，并增加`product_id`。

## product_ingredients_long.csv：产品—成分长表

| 字段 | 含义 |
|---|---|
| product_id | 产品唯一编号 |
| brand / name / label | 品牌、产品名和品类 |
| ingredient_raw | 原始成分字符串 |
| ingredient_normalized | 大小写、空格和末尾标点统一后的名称 |

## candidate_occurrence.csv：候选原料公开产品出现情况

| 字段 | 含义 |
|---|---|
| ingredient_name / inci_name | 候选原料 |
| matched_products | 匹配到的唯一产品数 |
| product_share_pct | 占1472个产品的比例 |

该表只表示数据集中的出现频次，不进入科学证据评分。
