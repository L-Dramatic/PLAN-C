# 007 复算与隔离

仓库根目录运行以下三个公开入口，保留断言，使用标准库。

```text
python -ISB tools/007/test_rules.py
python -ISB tools/007/verify_public.py
python -ISB tools/007/crosscheck.py
```

第二条仅需 007 交付文件。输出对照 [public_audit.json](../../reports/007/public_audit.json)，核对摘要、分母、分层求和、配对、删除、频数端点、AUC 和三项投入判据。第一、第三条还使用同快照的 005、006 标准库实现与锁。第三条按服务四格做整数卷积，验证原边际分布、边界翻转及成本关系。它是交付核验补充，不参与预测。

## 实验实现

1. fit.py 接受旧 005 根目录、旧 006 根目录、词表文件和本轮受保护目录。只读旧题。select_new.py 在拟合锁定后接受本轮目录和 005 根目录。沿用原单服务资格检查和状态投影。完整旧字段频率和新题源位置仅私有保留。
2. 运行目录由当前 run.py、boundary.py 和 005 锁定的 core.py、protocol.py、backend.py、watch.py、weights.py、setup_cpu.py、bootstrap.py、linux312.json 组成，代码置于 src。仅另提供 input、schema、template、config、clock 及覆盖这些输入和代码的 lock 六份 JSON。模板沿用 005，配置见锁。Linux Python 3.12、CPU FP32、eager、eval、种子 20261227、无思考、无采样。watch.py 看护单进程。历史时钟已失效，不可用旧启动命令发起实验。
3. run.py 只解码 IA、IB、N-BA 与两个边界单键。先核对 XGrammar 与 Trie，再剔除跨界候选。另按完整合法串和字节切片独立枚举。仅完全相同提示与历史重用原分数，重新应用条件掩码。首个服务样本五条路径均做全因果禁缓存核验。阈值处理和答案不在远端。
4. predict.py 与额外核验 audit_paths.py 在本机按只读白名单运行，参数为本轮受保护目录、词表和私有预测文件。前者生成，后者重建逐字节可行候选及分差。输入锁覆盖无标签运行文件及旧拟合文件。回传清单、所有预测、成本、有效性与代码核验后冻结，最后由 evaluate.py 接受本轮目录评分。金标只在选择器和评分端使用。另在评分端进行置换检查。
5. 公开文件不提供题目、逐题标签或预测、源位置、原始分数、轨迹、私有映射、任务原件、机器与账户配置。frequency.csv 在交付时去除服务字段映射，field_auc.csv 在领域内匿名排列，不能跨表按行号关联。仅凭公开包不能复原拟合切点所需的每个旧分数、逐题等价关系、模型历史或原始抽样索引。

[数据字典](../../reports/007/DATA.md) · [结果](../../reports/007/REPORT.md) · [资源](../../reports/007/RESOURCES.md)
