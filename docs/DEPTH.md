# 报纸版面补刊史料检索深度登记

- 领域：AI/ML - 搜索与推荐
- 规模：小型
- 使用者与场景：地方档案馆编目员按日期、版次和事件找勘误前后原刊证据。

## 功能模块

| 模块 | 使用者动作 | 入口 | 核心文件 | 测试 |
|---|---|---|---|---|
| M1 版面检索意图 | 解析刊期、馆藏地名和事件范围 | `GET /api/module/issue_request` | `src/proofline/issue_request/question.py` `src/proofline/issue_request/service.py` `src/proofline/issue_request/contracts.py` | `tests/test_issue_request.py` |
| M2 版次目录快照 | 按入档时点冻结版次，分开主证据和补刊图候选 | `GET /api/module/imprint_archive` | `src/proofline/imprint_archive/snapshot.py` `src/proofline/imprint_archive/service.py` `src/proofline/imprint_archive/contracts.py` | `tests/test_imprint_archive.py` |
| M3 标题及实体现代检索 | 融合历史词表、标题和确切事件码召回 | `GET /api/module/headline_postings` | `src/proofline/headline_postings/retrieval.py` `src/proofline/headline_postings/service.py` `src/proofline/headline_postings/contracts.py` | `tests/test_headline_postings.py` |
| M4 勘误与补刊追链 | 检查勘误关系的类型、时点和方向并展开来源 | `GET /api/module/errata_links` | `src/proofline/errata_links/thread.py` `src/proofline/errata_links/service.py` `src/proofline/errata_links/contracts.py` | `tests/test_errata_links.py` |
| M5 版面结果分流 | 按直接证据和链路衰减分数排序，同版面选代表 | `GET /api/module/edition_ranking` | `src/proofline/edition_ranking/rank.py` `src/proofline/edition_ranking/service.py` `src/proofline/edition_ranking/contracts.py` | `tests/test_edition_ranking.py` |
| M6 馆藏回读证据 | 输出原文范围、目录定位、版次和补刊关联 | `GET /api/module/archive_citations` | `src/proofline/archive_citations/folio.py` `src/proofline/archive_citations/service.py` `src/proofline/archive_citations/contracts.py` | `tests/test_archive_citations.py` |
| M7 事件归卷建议 | 按事件号与勘误链给出归卷、留待核和失效改卷建议 | `GET /api/module/dossier_filing` | `src/proofline/dossier_filing/dossier.py` `src/proofline/dossier_filing/service.py` `src/proofline/dossier_filing/contracts.py` | `tests/test_dossier_filing.py` `tests/test_dossier_pipeline.py` |

## 陷阱登记

| TRAP | 现象 | 朴素实现会怎样 | 本项目处理 | 处理位置 | 测试 |
|---|---|---|---|---|---|
| TRAP-42 | 馆藏修订发生在检索截止以后 | 修订替换已知目录复现失败 | 按入档截止 AS OF 冻结每个原版修订 | `src/proofline/imprint_archive/snapshot.py` | `tests/test_imprint_archive.py::test_future_catalogue_entry_cannot_alter_snapshot` |
| TRAP-50 | 标题相关性数值盖过事件精确召回 | 词频放大使确切事件消失 | 按独立排名做倒数融合 | `src/proofline/headline_postings/retrieval.py` | `tests/test_headline_postings.py::test_scale_difference_does_not_change_fusion` |
| TRAP-20 | 附录互相引用 | 遍历不结束且证据反复累积 | BFS 为访问过的版面维护集合 | `src/proofline/errata_links/thread.py` | `tests/test_errata_links.py::test_cycles_never_repeat_seed_or_descendant` |
| TRAP-45 | 全角片段、连字或 Emoji 与原文偏移 | 归一化位置直接套用会截断原版 | 维护字符归一展开到原始索引，所有引文回切核对 | `src/proofline/archive_citations/folio.py` | `tests/test_archive_citations.py::test_fullwidth_and_ligatures_map_to_original_article_span` |
| TRAP-31 | 旧刊漏登事件号，同地两件事的勘误链同指一篇缺号稿 | 直接并入任一卷会把两件事串在一起 | 反向 BFS 汇总各事件链权重，比值不足 1.5 倍留待核，不同事件号原刊永不并卷 | `src/proofline/dossier_filing/dossier.py` | `tests/test_dossier_filing.py::test_equal_weight_competing_events_stay_pending_for_manual_review` |
| TRAP-37 | 晚到或截止后生效的关系记录 | 用后见之明改写原时点归卷 | 关系登记晚于 `as_at` 或生效时点在截止后一律排除并审计 | `src/proofline/dossier_filing/service.py` | `tests/test_dossier_pipeline.py::test_late_relations_never_participate_in_point_in_time_filing` |
| TRAP-39 | 勘误关系被宣告失效 | 旧归卷结论原样保留 | 以失效前后两套图重算，输出改卷移动；无替代证据的稿件移出原卷留待核 | `src/proofline/dossier_filing/dossier.py` | `tests/test_dossier_filing.py::test_voided_relation_triggers_recalculation_and_moves_issue_out_of_volume` |
