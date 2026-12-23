# 带执行反馈的小仓库修复系统

[可上传的中文note](docs/note.md) · [真实实验汇总](evidence/summary.json)

Python 3.10+，仅使用标准库。无需安装第三方依赖。

## 离线验证

```sh
python -m unittest discover -s tests -v
python src/verify_evidence.py
```

## DeepSeek实测

在本机环境设置 `DEEPSEEK_API_KEY`，可选 `DEEPSEEK_MODEL`（默认deepseek-flash）。

```sh
python src/runner.py
# 或使用本地私有env文件
python src/runner.py --env-file /path/to/private.env
```

重跑会覆盖对应实验输出并产生API用量；保存的历史结果在evidence目录。密钥及.env不进入版本控制。API别名和生成存在变化，重跑不保证逐字一致。测试和原始记录、完整成本口径及实验局限见note。

本项目数据为教学自拟，所有已报告模型结果来自真实API响应；Codex辅助实现与整理。
