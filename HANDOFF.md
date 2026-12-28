# 当前交接

**015 完成，等待研究者与 ChatGPT 独立复核。** 014 已验收。保留 009 至 014 判定。组合 J 得 316/343 与 26/44，落在理论区间。R-U 修对原 14 个错值中的 10 个，净增均来自餐馆。G-U 救回两个原漏填，新增 21 次误填。四个短语方法均未达到综合覆盖要求。停止在本批调规则，H1 暂停，不开展下一轮。

从 014 交流复核点 33779776a5d5a42c7f8afad3d5166cbeae30a7d5 起核查 main 和[交流索引](对话记录/INDEX.md)。研究与交流提交分别核验。固定快照后依次阅读 [015 摘要](reports/015/TASK.md)、[来源](reports/015/SOURCE.md)、[冻结](reports/015/lock.json)、[代码与复算](tools/015/README.md)、[清单](reports/015/FILES.csv)、[字典](reports/015/DATA.md)、[主表](reports/015/summary.csv)、[配对](reports/015/H0.csv)、[修复](reports/015/repairs.csv)、[上界](reports/015/oracle.csv)、[核查](reports/015/checks.json)、[资源](reports/015/RESOURCES.md)、[异常](reports/015/ERRATA.md)，最后读[报告](reports/015/REPORT.md)。

## 以下为 014 交接时的历史快照

**014 已完成，等待研究者与 ChatGPT 独立复核。** 013 已验收，009 至 013 原判保留。旧题不再调阈值，H1 暂停。343 段主组上，较早 USER 使别名法净增 36 段、分折监督近邻净增 31 段。原 H0 的 44 对上分别净增 11、10 对。系统历史主比较净减 8 段和 1 对。四项简单覆盖均未达线。未读取保留池内容，无新增神经前向。不启动后续任务。

从 013 交流复核点 382be491dc7db696b2d40627c643d5e2be27600b 起核对 main 与[交流索引](对话记录/INDEX.md)。分别按研究路径和交流路径核查提交。固定快照后依次看 [014 摘要](reports/014/TASK.md)、[来源](reports/014/SOURCE.md)、[冻结](reports/014/lock.json)、[代码与复算](tools/014/README.md)、[清单](reports/014/FILES.csv)、[字典](reports/014/DATA.md)、[全体](reports/014/summary.csv)、[困难对](reports/014/H0.csv)、[恢复与误填](reports/014/recovery.csv)、[核查](reports/014/checks.json)、[异常](reports/014/ERRATA.md)、[资源](reports/014/RESOURCES.md)，最后看[报告](reports/014/REPORT.md)。

## 以下为 013 交接时的历史快照

**013 完成，等待研究者和 ChatGPT 独立复核。** 012 已验收。保留分字段漂移发现，停止在旧 120 题继续优化规则，暂缓以 F 为主方法。013 未改旧预测。F 与 V.LV 严格全对 106、113，具体默认等效下均为 113。训练探索池 2,261 段，另留 547 段本轮未评分。H0 达到材料讨论门槛，H1 没有纯文本配对。未运行模型，无下一轮授权。

从 012 交流复核点 74fba64f545269769439e917e2fb5612c0f2f566 起核对 main、[最新交流](对话记录/INDEX.md)和研究提交。固定研究快照，先看 [013 说明](reports/013/TASK.md)、[来源与隔离](reports/013/SOURCE.md)、[冻结](reports/013/lock.json)、[代码](tools/013/README.md)、[清单](reports/013/FILES.csv)、[字典](reports/013/DATA.md)、[主表](reports/013/summary.csv)、[配对](reports/013/paired.csv)、[独赢迁移](reports/013/transition.csv)、[下界](reports/013/bounds.csv)、[材料支持](reports/013/support.csv)、[核验](reports/013/checks.json)、[资源](reports/013/RESOURCES.md)、[异常](reports/013/ERRATA.md)，最后读[报告](reports/013/REPORT.md)。

## 以下为 012 交接时的历史快照

**012 离线探索已完成，等待研究者和 ChatGPT 独立复核。** 011 已验收，原版主筛查通过、字段专属和 v5 保持未通过的历史判断不变。012 发现同值分数排序随字段而异，航班 A 为 0.579 → 0.547，航班及目标酒店 B 在 v5 仍超过 0.99。分字段偏移 106/120，共享偏移 68/120，直接匹配候选值 113/120。前者通过探索筛查，收益集中且简单对照仍有竞争力。新增前向与费用均为零。没有下一轮授权。

从 011 交流复核点 6e824b88d35c50474a6f47c3a1778c8fde164d20 起核查 main 与[交流索引](对话记录/INDEX.md)，按路径区分研究提交与交流提交。固定同一研究快照，先看 [012 授权概述](reports/012/TASK.md)、[证据](reports/012/SOURCE.md)、[锁](reports/012/lock.json)、[代码与复算](tools/012/README.md)、[文件清单](reports/012/FILES.csv)、[字典](reports/012/DATA.md)、[主表](reports/012/summary.csv)、[排序](reports/012/ranking.csv)、[配对](reports/012/paired.csv)、[检查](reports/012/checks.json)、[资源](reports/012/RESOURCES.md)和[澄清](reports/012/ERRATA.md)，最后看[报告](reports/012/REPORT.md)。

## 以下为 011 交接时的历史快照

**011 已完成，等待研究者与 ChatGPT 独立科研复核。** 010 已验收，历史结论保留。011 在 SGD dev 两个目标服务的原版 BA 上，统一提高 B 保留门槛从 76/120 提至 105/120，非空 35/44 至 38/44，观察到误删 0/26。主筛查暂时通过，字段专属阈值与 v5 方向保持均未通过。AB 及另一新服务出现误删。实例已删除并核验。没有下一轮授权。

从 010 复核快照 68bce445c02904f9527fa69e7f3d8d54422701a5 核查[交流索引](对话记录/INDEX.md)和 main 新增提交，按路径分开确认交流与研究提交。固定同一研究快照，依次看 [011 公开任务](reports/011/TASK.md)、[来源与隔离](reports/011/SOURCE.md)、[冻结](reports/011/lock.json)、[代码与复算](tools/011/README.md)、[文件清单](reports/011/FILES.csv)、[字典](reports/011/DATA.md)、[主表](reports/011/summary.csv)、[配对](reports/011/paired.csv)、[B 风险](reports/011/risk.csv)、[核验](reports/011/checks.json)、[资源与异常](reports/011/RESOURCES.md)，最后阅读[报告](reports/011/REPORT.md)。

## 以下为 010 交接时的历史快照

**010 已完成，等待研究者与 ChatGPT 独立复核。** 009 已验收，主检验未通过，机制筛查通过。维持暂停固定阈值稳定迁移及停止固定前键直接改后键主方法的决定。010 仅做历史事后复核。AB 同序逐字段校准从 103 提至 113，仍低于 L4 的 116 与 BA 同序的 129。007 总分上升而非空下降。固定 g 两方向均未达到跨领域线，原 F 的 BA 敏感性通过。逐题中心未过观察线。无新增模型前向。未授权 011。

从 009 交流快照 3bccf57041d5714f3819f5d53d8fd2043787e6f8 起核对 main 和[交流索引](对话记录/INDEX.md)。研究与交流按各自路径查提交，分别以远端回读为准。固定同一快照，依次检查 [010 摘要](reports/010/TASK.md)、[来源](reports/010/SOURCE.md)、[冻结](reports/010/lock.json)、[代码与核验命令](tools/010/README.md)、[文件清单](reports/010/FILES.csv)、[字典](reports/010/DATA.md)、[交叉矩阵](reports/010/matrix.csv)、[前文效应](reports/010/effect.csv)、[资源与异常](reports/010/RESOURCES.md)，最后读[报告](reports/010/REPORT.md)。

## 以下为 009 交接时的历史快照

**009 已完成，等待研究者与 ChatGPT 独立复核。** 008 已验收。保留历史判定。009 主检验未通过，按原判据暂停当前迁移主张。新对话中 BA.g 全对 124/140，较 L4.BA 多 7 题，但只有两个领域净增，删除酒店后净差为 0。去掉预先指定两服务后净差 +2。旧题逐字段校准答对 129/140。首键干预使无状态后键过滤后多填净增 41/238，达到独立机制筛查线。专用实例已停止和删除。没有进入 010。

[009 摘要](reports/009/TASK.md) · [008 勘误](reports/009/ERRATA.md) · [来源](reports/009/SOURCE.md) · [冻结与修复](reports/009/lock.json) · [公开复算](tools/009/README.md) · [主表](reports/009/summary.csv) · [配对](reports/009/paired.csv) · [机制](reports/009/mechanism.csv) · [数据字典](reports/009/DATA.md) · [资源与异常](reports/009/RESOURCES.md) · [检查](reports/009/checks.json) · [清单](reports/009/FILES.csv) · [报告](reports/009/REPORT.md)

从 008 复核点 be15fd846ecb5b209e807ba32b35254811ba98ca 核对[交流索引](对话记录/INDEX.md)和新增提交。固定同一 main 快照，先审代码、锁、结构化数据与失败记录，再看报告。研究提交查 reports/009，交流回执查独立索引。后续工作等待明确授权。

## 008 历史快照

**008 离线探索已完成，等待研究者与 ChatGPT 独立复核。** 007 已验收。复用其 224 段对话，原单字段阈值用于联合 N-BA 后对 197 题，比 L4.N 多 16 题，比 I.g 少 2 题。剔除酒店仍比 L4.N 多 7 题。三项投入条件通过。两种旧题校准与两种强制边界平移均未通过各自全部条件。新增模型前向为零。保留历史判断，未启动 009。

[008 摘要](reports/008/TASK.md) · [证据顺序](reports/008/SOURCE.md) · [冻结](reports/008/lock.json) · [代码与复算](tools/008/README.md) · [字典](reports/008/DATA.md) · [主表](reports/008/summary.csv) · [配对](reports/008/paired.csv) · [边界](reports/008/decisions.csv) · [检查](reports/008/checks.json) · [资源](reports/008/RESOURCES.md) · [清单](reports/008/FILES.csv) · [报告](reports/008/REPORT.md)

从 007 复核点 f12b42edca4aefe69093ffc7a6a63b92dbe2d4ce 开始核对[交流索引](对话记录/INDEX.md)，固定同一 main 快照，先复核代码和数据，再看报告。研究提交以 reports/008 的提交为准，交流提交单独查索引与回执。未经新授权停在 008。

## 007 历史快照

**007 已完成，等待研究者与 ChatGPT 独立复核。** 006 已复核，动态选序主方法路线正式结束。保留 003 的停止和 005 的原始筛查判断。007 只使用同一数据来源与七个原服务的新对话。旧阈值在原分词条件下答对 199/224，比两条词面过滤分别多 14、18 题，达到迁移投入线。强制分词边界后所有非空候选均被原阈值删除，非空目标 0/70，触发敏感性警报。专用实例回收已核验，未启动 008。

[007 摘要](reports/007/TASK.md) · [冻结与修复](reports/007/lock.json) · [复算入口](tools/007/README.md) · [数据字典](reports/007/DATA.md) · [主表](reports/007/summary.csv) · [配对](reports/007/paired.csv) · [边界变化](reports/007/changes.csv) · [保留翻转](reports/007/flips.csv) · [资源](reports/007/RESOURCES.md) · [报告](reports/007/REPORT.md)

固定 main 快照，从 006 复核点 68c3d1603b4893152e2c83dcf510dde3fbe02e59 开始查[交流索引](对话记录/INDEX.md)。中断交流提交 0358981fa2667a4da167e3520d2175d728fca3ec。用 git log -1 --format=%H -- reports/007/REPORT.md 查研究提交。先核对旧题拟合、抽样隔离、精度与修复，再看新题配对、字段错误、共同重采样、分词边界和报告。本轮续接交流单独查回执。

## 006 历史快照

**006 本机离线复核完成，等待研究者和 ChatGPT 独立复核。** 005 已验收，保留 P 通过、Q 未通过及 003 历史停止决定。本轮没有新增模型前向。L4 下 N-BA 和 I 过滤均对 83/112，逐题覆盖 P* 的 82 题。非空 P 的 G 为 5，去公交为 0。主层分差在 5 个服务字段、3 个有效领域上等权 AUC 为 296/297，但全部 79 处分差均与普通前两名分差相等。仅为已见样本追查，尚未授权新实验。未启动 007。

[006 摘要](reports/006/TASK.md) · [锁](reports/006/lock.json) · [实现与复算](tools/006/README.md) · [数据字典](reports/006/DATA.md) · [主表](reports/006/summary.csv) · [配对](reports/006/pairs.csv) · [字段胜负](reports/006/fields.csv) · [领域核验](reports/006/auc.csv) · [资源和异常](reports/006/RESOURCES.md) · [报告](reports/006/REPORT.md)

先固定 main 最新快照，核对 005 复核点 be8fc98fed9f79deb136972ee466202d205b07d9 后的[交流](对话记录/INDEX.md)与授权。用 git log -1 --format=%H -- reports/006/REPORT.md 定位研究提交。先查代码、掩码、真键隔离、可比分母和简易参照，再查报告。交流按独立回执核对，不能用研究提交代替交流回执。

## 005 历史快照

**005 已执行并交付，等待研究者和 ChatGPT 独立科研复核。** 004 已验收，模板捷径限制其外推，003 历史 STOP 保留。单服务 SGD 训练集 112 题、7 个服务、5 个领域，1,568 条直接解码，7,392 个离线集合结果。完整对象 P 组 G=15、W=5，Q 组 G=−75、W=0。只有保留固定意图键的 P 组达到资源线。两组显示序错误的同前缀并集可达数均为零。没有启动 006。

[005 任务摘要](reports/005/TASK.md) · [来源锁](reports/005/lock.json) · [取样漏斗](reports/005/funnel.csv) · [实现与复算](tools/005/README.md) · [字典](reports/005/DATA.md) · [主表](reports/005/summary.csv) · [分组判据](reports/005/diagnostics.csv) · [报告](reports/005/REPORT.md)

从 004 复核点 208a97a26f16b17763d8ff686bfbba036b28da99 到 3b09437173f5bb6a8ea16359f5d747c084806b5e 仅更新中断及恢复交流。研究提交用 git log -1 --format=%H -- reports/005/REPORT.md 定位。本回合另查[交流索引](对话记录/INDEX.md)。先核对抽样与准入、提示隔离、[配对](reports/005/pairs.csv)、[静态集合](reports/005/static.csv)、[覆盖计数](reports/005/coverage.csv)和[资源](reports/005/RESOURCES.md)，再查判据和报告。优先审查固定意图键和空目标基率的影响。

## 004 历史快照


**004 已完成，等待研究者和 ChatGPT 独立复核。** 003 已复核通过，原干预支线结束。004 使用 112 个合成请求，完成 784 条直接解码及 7,056 个离线集合预测。完整对象与键集合分别得到 O=112、F=60、H=52。U 正确 32，显示顺序 53，投票 60，枚举词序 19。仅为合成诊断，未启动 005。

[004 授权摘要](reports/004/TASK.md) · [来源锁](reports/004/lock.json) · [代码与复算](tools/004/README.md) · [数据字典](reports/004/DATA.md) · [联合模式](reports/004/patterns.csv) · [主表](reports/004/summary.csv) · [检查](reports/004/checks.json) · [报告](reports/004/REPORT.md)

通过 git log -1 --format=%H -- reports/004/REPORT.md 确定研究提交。复核起点 26cf23026e53f7fdb3b68d4a14e4011810b9df7a。此前中断与问答的脱敏交流已核验至 50220f49e17046b861bfbccc03ab87b24008c57d。本回合结束后另查[交流索引](对话记录/INDEX.md)。优先独立核验两种正确性、并集排序、去重诊断与解释限制，最后读报告。

## 003 历史快照


**003 离线反事实核查已完成。** J1 单边和 J2 外壳限制均使原 7 次改选全部回到规范分词的贪心工具，新增改选和未决均为 0。条件预测通过。原 002 名称内部多工具首出假说 STOP 保持不变。等待研究者与 ChatGPT 复核，未授权 004。

[003 报告](reports/003/REPORT.md) · [任务摘要](reports/003/TASK.md) · [来源锁](reports/003/lock.json) · [数据字典](reports/003/DATA.md) · [公开复算](tools/003/README.md)

2026-12-27 北京时间。用 `git log -1 --format=%H -- reports/003/REPORT.md` 固定本轮研究提交。已核验交流快照 301688c28bc814719ce88ce255a0a89dd88d5025。先读任务摘要和来源锁，检查代码、[分母](reports/003/summary.csv)、[触发](reports/003/coverage.csv)、[数值界](reports/003/metrics.csv)、[核验](reports/003/checks.json)与[异常](reports/003/RESOURCES.md)，独立复算后再读报告。本轮使用同一批已保存的分数，仅回放至工具身份唯一。交流记录另查[索引](对话记录/INDEX.md)。

## 002-R1A 历史快照

**002-R1A 离线补充核查完成。** 规范分词跨布局改选 0/161，全部合法普通分词改选 7/161。7 题均为仅后者改选。两组首处分歧都在外壳。原 002-R1 名称内部多工具首出假说维持 STOP。等待研究者与 ChatGPT 复核，无 003 授权。

[002-R1A 报告](reports/002-R1A/REPORT.md) · [授权摘要](reports/002-R1A/TASK.md) · [来源锁](reports/002-R1A/lock.json) · [数据字典](reports/002-R1A/DATA.md) · [复核入口](tools/002-R1A/README.md)

2026-12-27 北京时间。研究基线 1f10d539a2a264fd4acada670922b897e1de4714，交流复核点 56f08dd1537f3159f1ce94b7b9ec8403c767d513。研究者确认 ChatGPT 已独立复核 002-R1。按 `git log -1 --format=%H -- reports/002-R1A/REPORT.md` 固定本轮研究提交，再核对交流索引和变动。先检查同题关系表、首处分歧、边际交集、质量和 TV 界，最后阅读说明。805 个原断点全部复核，无新增推理。

## 002-R1 历史快照

2026-12-27 北京时间。**002-R1 五档完成，主格式触发停止判据。** 主格式 C/B 贪心切换 0/161，紧凑格式 7/161。仅限同一短名称语言上的无标签行为。两核临时实例已回传、停机和删除。四次进程中断均有同锁恢复记录，信号来源未确定。

[002-R1 报告](reports/002-R1/REPORT.md) · [匿名表与字典](reports/002-R1/DATA.md) · [资源与中断](reports/002-R1/RESOURCES.md) · [独立复算](tools/002-R1/README.md)

用 `git log -1 --format=%H -- reports/002-R1/REPORT.md` 固定本轮研究提交。先查[授权摘要](reports/002-R1/TASK.md)、[原协议](reports/002/protocol.json)、[执行锁](reports/002-R1/lock.json)、[检查](reports/002-R1/checks.json)、[匿名输入](reports/002-R1/bounds.csv)和[清单](reports/002-R1/FILES.csv)，独立复算后再看报告。最高完整主档为 space 32。等待研究者和 ChatGPT 复核，未进入 003。

[交流索引](对话记录/INDEX.md)独立维护。此前中断交流提交 af39c13d91e15619b174ae6c7ecbeebc83b07ef0，仅变更记录和索引。当前回合以结束后实际回执为准。

## 002 历史交接快照

2026-12-22。**002 结构核验完成，真实评分受阻，主判未决。** 研究者已确认 001 通过 ChatGPT 独立复核。基线为 [05ce2f5e380e92d6642dd94ba8e6893abd38c7cf](https://github.com/L-Dramatic/PLAN-C/commit/05ce2f5e380e92d6642dd94ba8e6893abd38c7cf)。用 `git log -1 --diff-filter=A --format=%H -- reports/002/REPORT.md` 定位 002 研究提交。

1. 对照[授权摘要](reports/002/TASK.md)、[冻结协议](reports/002/protocol.json)、[执行锁](reports/002/lock.json)、[清单](reports/002/manifest.json)和[资源证据](reports/002/RESOURCES.md)。
2. 按[字段说明](reports/002/DATA.md)查[配对](reports/002/pairs.csv)、[族](reports/002/families.csv)、[分层汇总](reports/002/summary.csv)、[首出关系](reports/002/supplement/eligible.csv)、[后端](reports/002/supplement/masks.csv)及[合成量](reports/002/controls.json)。运行[公开复算](tools/002/README.md)，最后读[报告](reports/002/REPORT.md)。
3. 核验为 161 题、62 族，106,933 次位图对照。权重摘要一致，但三次物理内存检查未通过。实测评分 0 题，G、K 与翻转均缺失。等待研究者和 ChatGPT 处理。无后续自动运行或 003 授权。
4. [交流索引](对话记录/INDEX.md)独立维护。交接检查时前四回合为本地私密，本回合仍在进行，无交流提交可报告。监听未修改。

## 001 历史交接快照



2026-12-22 北京时间。**001 CPU 结构筛选已完成，v2 交付已有结果。证据不足，等待研究者与 ChatGPT 独立复核。** 未启动 002。

- 基线为 [d3aa7834ba792634aa80773838e352049f1b148a](https://github.com/L-Dramatic/PLAN-C/commit/d3aa7834ba792634aa80773838e352049f1b148a)。以 `git log -1 --diff-filter=A --format=%H -- reports/001/REPORT.md` 固定本次研究提交。交接只从开发缓存导出并独立核对公开表，未重跑历史程序。
- 先查[任务摘要](reports/001/TASK.md)、[协议](reports/001/protocol.json)、[来源与版本](reports/001/manifest.json)、[文件清单](reports/001/FILES.csv)和[原始代码](tools/001/README.md)。再按[数据字典](reports/001/DATA.md)检查[逐题](reports/001/structure.csv)、[工具族](reports/001/families.csv)、[分支](reports/001/supplement/forks.csv)、[主表](reports/001/summary.csv)、[原检查](reports/001/checks.json)和[交接复算](reports/001/supplement/README.md)。最后查[文献](reports/001/PRIOR_ART.md)和[报告](reports/001/REPORT.md)。
- 原主指标 161 题 / 62 族，全部可归约，剔除后 0 / 0。独立等价分词口径 52 / 27，仅过数量门槛。请复核多替代路径同时可用这一前提、最大族集中、严格条件下的变化、与近邻的区分，以及结构证据能否外推。字节和完整子树核查需私有输入。未测正确率和真实计算成本。
- [交流索引](对话记录/INDEX.md)独立维护。交接检查时此前三次为本地私密，本次仍在进行，无交流 SHA。原监听未变更。仅本批脱敏成果获单独授权，不授予新实验权限。

## 前序交接快照

研究者确认 pre001 已经 ChatGPT 复核通过。以下为当时的原状态记录，保留历史上下文。


2026-12-22 09:15 北京时间。**pre001 已交接，001 未启动，等研究者复核。**

- [任务摘要](reports/pre001/TASK.md) · [冻结协议](reports/pre001/protocol.json) · [清单](reports/pre001/manifest.json) · [代码与命令](tools/pre001/README.md)
- [联合频数](reports/pre001/pair_counts.csv) · [主表](reports/pre001/summary.csv) · [三层核对](reports/pre001/three_layers.json) · [核验](reports/pre001/checks.json) · [报告](reports/pre001/REPORT.md)
- 最后实际执行为 pre001 的一次免费本地 CPU 存档复算。四组各 210 对。旧 OOD 合规层救回 1、损害 1，新 OOD 合规层无翻转，合规层净增均为 0。两批总净增分别为 7 和 1。仅改名没有救回。局限和反例见报告，尚待 ChatGPT 独立复核。
- 起始 SHA 为 `5cd7c87b4ae5cb70f6f32357ffcf822530df596d`。研究提交可用 `git log -1 --diff-filter=A --format=%H -- reports/pre001/REPORT.md` 获取。无模型实验提交。公开证据不含逐题原文，核对评分须另取固定输入。
- [交流索引](对话记录/INDEX.md)与研究交付分开。开工时 000 交流仅在本机保留，未产生交流 SHA，本回合尚未结束。既有归档未改动。
- 仅本轮脱敏材料获准发布。没有启动原 001 或后续研究的授权。等待研究者与 ChatGPT 复核，不自动推进。

## 000 工程记录

[报告](reports/000/REPORT.md) · [工程检查](reports/000/checks.json) · [根提交](https://github.com/L-Dramatic/PLAN-C/commit/1afe4e19c858bffb52ec4a6d2805f8955b379560)。已建立独立仓库、长期规则和登录监听。
