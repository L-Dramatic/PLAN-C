# 数据来源与隔离

Abhinav Rastogi、Xiaoxue Zang、Srinivas Sunkara、Raghav Gupta、Pranav Khaitan，[Towards Scalable Multi-domain Conversational Agents: The Schema-Guided Dialogue Dataset](https://arxiv.org/abs/1909.05855)，AAAI 2020。使用 [Google SGD 固定提交](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78/train)，仅限 README、LICENSE.txt、训练 schema 和训练文件 001 至 127。[原许可](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/LICENSE.txt)为 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。公开层不转载对话。数据相关派生统计按同一许可提供，改动包括下述筛选、投影、归一化与汇总。上游作者未参与或背书本研究。

本轮继承以上来源与许可，仅使用 014 受保护副本中的已选训练探索材料。未重新打开原始 SGD、其他训练样本、开发集、官方测试或 547 段留出池文件。改动为按旧折投影、短语计数、分折预测、删除对照与汇总。未发布出现过的词串、可逆键、逐题标注或训练词表。

## 前置验证

013 交流 382be491dc7db696b2d40627c643d5e2be27600b，014 研究 c55d700014e364e75b966420d7aba6ea65e68802，014 交流 33779776a5d5a42c7f8afad3d5166cbeae30a7d5。直系增量仅交流与索引。见 [014 清单](../014/FILES.csv)、[锁](lock.json) 的 history 与 [核查实现](../../tools/015/audit15.py)。43 项清单、9 个冻结脚本和 3 个修复或交付脚本均匹配，旧公开测试、复算与回执一致。核旧封存时只对非必要输出做字节摘要。forward 与 reverse 是任务清单。014 修复后的规则通过位置参数绑定合法枚举，未重启旧私有流水线。

源记录的规范前缀、全用户模板、字段路由和配对序列摘要一致。正负端均不复用。253 个单段和 45 个双段组件均未跨折，测试量依次为 75、74、59、68、67。各服务分母与原状态见 summary.csv 严格 E 行，tn、explicit、other 对应应空、显式默认和非默认。没有重抽、删缺类样本或使用其他折的折外预测做训练特征。

## 访问边界

旧材料核对阶段能见历史答案，本轮在看过 014 聚合后设计。控制层按视图和折建立最小文件，只有训练侧带严格标签。子进程见路由、枚举、当前视图用户轮及不透明键，按路由分开拟合，键不作特征。系统轮只在控制层核旧身份。组合由控制层按段取旧结果，不给训练器任何旧预测、端点或折号。逆序只改变记录遍历，不改变轮序。测试折标签只用于历史核对和封存后计分，未用于选词或定阈值。

子进程导入模块并预开输出与日志后，用 Python 审计钩子拒绝许可文件之外的打开操作。每个进程先探测拒绝，再读唯一输入。该措施不覆盖导入前、控制层和评分层，也不是操作系统沙箱。访问记录及学习结果只公开整批摘要。
