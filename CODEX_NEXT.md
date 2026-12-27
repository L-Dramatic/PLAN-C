# 004 等待独立复核

**004 已完成，等待研究者和 ChatGPT 独立复核。** 003 已复核通过，原干预支线结束。004 使用 112 个合成请求，完成 784 条直接解码及 7,056 个离线集合预测。完整对象与键集合分别得到 O=112、F=60、H=52。U 正确 32，显示顺序 53，投票 60，枚举词序 19。仅为合成诊断，未启动 005。

[004 授权摘要](reports/004/TASK.md) · [来源锁](reports/004/lock.json) · [代码与复算](tools/004/README.md) · [数据字典](reports/004/DATA.md) · [联合模式](reports/004/patterns.csv) · [主表](reports/004/summary.csv) · [检查](reports/004/checks.json) · [报告](reports/004/REPORT.md)

## 003 历史快照


**003 离线反事实核查已完成。** J1 单边和 J2 外壳限制均使原 7 次改选全部回到规范分词的贪心工具，新增改选和未决均为 0。条件预测通过。原 002 名称内部多工具首出假说 STOP 保持不变。等待研究者与 ChatGPT 复核，未授权 004。

[003 报告](reports/003/REPORT.md) · [任务摘要](reports/003/TASK.md) · [来源锁](reports/003/lock.json) · [数据字典](reports/003/DATA.md) · [公开复算](tools/003/README.md)

## 002-R1A 历史快照

**002-R1A 离线补充核查完成。** 规范分词跨布局改选 0/161，全部合法普通分词改选 7/161。7 题均为仅后者改选。两组首处分歧都在外壳。原 002-R1 名称内部多工具首出假说维持 STOP。等待研究者与 ChatGPT 复核，无 003 授权。

[002-R1A 报告](reports/002-R1A/REPORT.md) · [授权摘要](reports/002-R1A/TASK.md) · [来源锁](reports/002-R1A/lock.json) · [数据字典](reports/002-R1A/DATA.md) · [复核入口](tools/002-R1A/README.md)

## 002-R1 历史快照

[002-R1 报告](reports/002-R1/REPORT.md) · [匿名表与字典](reports/002-R1/DATA.md) · [资源与中断](reports/002-R1/RESOURCES.md) · [独立复算](tools/002-R1/README.md)

冻结规则输出 stop。下一步由研究者与 ChatGPT 复核。无自动续跑，无 003 授权。

## 002 原始状态快照

[任务摘要](reports/002/TASK.md) · [执行报告](reports/002/REPORT.md) · [资源与缺口](reports/002/RESOURCES.md) · [公开复算](tools/002/README.md)

真实模型评分 0/161。已核验固定权重、开发路径、合成数学和 XGrammar。内存守卫在加载前退出，未取得行为指标。不要把结构覆盖率当成翻转率。未安排续跑。复核后由研究者决定是否在物理内存充足时另行派工接续 002。未授权 003。

[上一轮报告](reports/001/REPORT.md) · [历史任务](reports/pre001/TASK.md) · [初始化](reports/000/TASK.md)
