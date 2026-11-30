# 报纸版面补刊史料检索

地方档案馆编目员用它按日期、版次和事件找勘误前后原刊证据。标题索引、附件版次、补刊勘误图和原文定位。内置单据为确定性模拟数据，包含常规单据、边界单据和零结果单据。

```sh
docker compose up --build -d
docker compose exec -T app python -m proofline.cli replay normal
docker compose exec -T app python -m proofline.cli inspect headline_postings --case edge
docker compose exec -T app python -m proofline.cli replay filing
docker compose exec -T app pytest -q
```

工作台位于 `http://127.0.0.1:18254/`。可切换案例、改写查询、查看阶段证据及下载候选。 `http://127.0.0.1:18254/docs` 可查看离线接口索引，`/openapi.json` 提供完整接口描述。

- `GET /api/replay/normal` 回放默认单据。`edge` 和 `empty` 分别用于验证异常和零结果，`filing` 覆盖缺号归卷、同地多事件冲突、晚到关系与失效重算。
- `GET /api/module/<模块目录名>` 返回模块证据。通过 `case_key` 指定样例。
- `POST /api/run` 接受与 `sample_data/cases.json` 任一单据同形的 JSON。勘误关系可选 `status`（`active`/`void`）与 `effective_at` 字段。
- `GET /api/export/normal.csv` 导出候选，`.json` 下载全链路证据，`.jsonl` 导出逐项决策。

[业务规格](docs/SPEC.md) · [模块与回归清单](docs/DEPTH.md)
