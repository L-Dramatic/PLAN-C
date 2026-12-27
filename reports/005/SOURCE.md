# 数据来源与使用范围

Abhinav Rastogi、Xiaoxue Zang、Srinivas Sunkara、Raghav Gupta、Pranav Khaitan，[Towards Scalable Multi-domain Conversational Agents: The Schema-Guided Dialogue Dataset](https://arxiv.org/abs/1909.05855)，AAAI 2020。使用 [Google SGD 固定提交](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78/train)，仅限 README、LICENSE.txt、训练 schema 和训练文件 001 至 127。[原许可](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/LICENSE.txt)为 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。公开层不转载对话。数据相关派生统计按同一许可提供，改动包括下述筛选、投影、归一化与汇总。上游作者未参与或背书本研究。

按每段对话中第一次非空系统调用定位样本，仅使用其紧前用户轮及之前的原始可见内容。目标来自用户状态的两个可选分类字段，并与调用参数核对。只有默认值补入导致的额外键可以保留，评分按状态省略，另做排除敏感性。缺失状态无法证明用户从未提及。完整轮次、标注和默认标志留本机。

每服务按可见内容规范摘要升序最多取 16 条，禁止按目标重选。把三个酒店服务归在同一领域。跨服务的选择约束、字段定义与入口见 [选择程序](../../tools/005/select_data.py)。本批使用公开训练数据，存在模型可能见过语料、状态标注不完整、领域规模有限等限制。
