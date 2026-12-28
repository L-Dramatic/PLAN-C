# 数据与证据链

Abhinav Rastogi、Xiaoxue Zang、Srinivas Sunkara、Raghav Gupta、Pranav Khaitan，[Towards Scalable Multi-domain Conversational Agents: The Schema-Guided Dialogue Dataset](https://arxiv.org/abs/1909.05855)，AAAI 2020。使用 [Google SGD 固定提交](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78/train)，仅限 README、LICENSE.txt、训练 schema 和训练文件 001 至 127。[原许可](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/LICENSE.txt)为 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。公开层不转载对话。数据相关派生统计按同一许可提供，改动包括下述筛选、投影、归一化与汇总。上游作者未参与或背书本研究。

上述为 005 的上游来源范围。014 只读 013 的本地训练探索归档，未重新遍历语料，未打开保留池内容、标签或词面。保留池仅核键清单及数量以排重。未使用新开发集或官方测试集。改动为单字段投影、视图构建、分折分类、配对对照与汇总。

## 快照与核查

以 012 交流 74fba64f545269769439e917e2fb5612c0f2f566、013 研究 67d0027af98d665fd57a1a0c374ed685156d58ed、013 交流 382be491dc7db696b2d40627c643d5e2be27600b 为核验点。核历史增量、[013 清单](../013/FILES.csv) 43 项、十个冻结程序和一个后加导出程序，合成测试通过，公开复算对上原回执。原件与关键摘要见 [历史锁](lock.json) 的 history。

013 的 USER 与 SYSTEM 分存。按数量和交替关系还原首次调用前前缀，再对含说话人的大小写及空白规范序列重算摘要。343 段全部匹配。旧配对文件没有可用的原始独立摘要，本轮记录现场摘要，同时以旧算法从探索材料重建去布尔和纯文本原序列、组与端点，逐项比对。z_totals 仅用于历史一致性，H1 未进入本轮评测。

## 隔离范围

控制层负责取样、分折、路由和映射。预测使用随机不透明键，键不参与相似度或分折。规则只见本视图 USER 与枚举。每个监督子进程仅读一个任务输入，包含训练标签，测试侧无标签。结构对照只看路由与有无较早轮。对端同折，配对、模板和答案不进入预测特征。正逆序完成后才对新预测计分。前置的旧值、身份与分母核对使用历史状态。

Python 审计在模块导入和预开输出、日志后限制文件打开，合成越权读取三次被拒。该检查覆盖预测阶段的 Python 访问，不能代替操作系统隔离，也不约束必须持有标签的控制和评分进程。公开摘要可核一致性，不能据此证明私有语料真实性、无标注误差或跨服务泛化。
