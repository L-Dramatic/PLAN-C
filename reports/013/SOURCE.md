# 来源、版本与许可

训练缓存取自 Abhinav Rastogi、Xiaoxue Zang、Srinivas Sunkara、Raghav Gupta、Pranav Khaitan 的 Schema-Guided Dialogue 数据集，论文 [Towards Scalable Multi-domain Conversational Agents](https://arxiv.org/abs/1909.05855)，AAAI 2020。沿用 [005 署名与许可](../005/SOURCE.md)、[来源清单](../005/sources.csv)、[固定版本](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78/train)与[原许可](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/LICENSE.txt)。数据派生统计按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 发布。改动含去重、字段规范化、枚举文本匹配、假设评分、确定性配对和汇总。上游未参与或背书。未转载原始对话。

## 已有材料

- [011 复核点](https://github.com/L-Dramatic/PLAN-C/commit/6e824b88d35c50474a6f47c3a1778c8fde164d20)、[012 研究](https://github.com/L-Dramatic/PLAN-C/commit/560fb62bfd3c7f48047054fd18635317c6b3a795)、[012 交流](https://github.com/L-Dramatic/PLAN-C/commit/74fba64f545269769439e917e2fb5612c0f2f566)连续相邻。交流增量仅记录与索引。49 项文件逐一对 Git 字节，7 个冻结、3 个后加程序分开核验。[012 合成测试与公开复算](../../tools/012/README.md)通过，输出字节相符。
- 011 已封存的可见前缀、角色、原 schema 与 v5 schema、原状态答案和补默认标志。核验[011 来源](../011/sources.csv)、sample、终端、封存和映射摘要。012 正逆预测、默认表、锁、封存、决策和累计表形成一致链。只取原有决定。O 仍按旧定义从原始候选删去状态外字段。未重算任何偏移或门槛。
- 005 既存 README、LICENSE、train/schema.json、训练对话文件 001 至 127，共 130 件。核 SHA-256、长度与 Git blob 后流式逐文件解析。未新增读取 dev 对话，未读取官方 test。用于历史排除的 005、007、009 可见输入与来源位置分别为 112、224、140 段，核对 010 inventory 的精确和折叠键。再加入 011 的 191 段。三种可见摘要各有 667 个。未用历史错误挑选。
- [011 摘要规则](../../tools/011/select011.py)按服务、意图、含说话者的完整前缀计算紧凑 UTF-8 JSON 摘要。另计算话语 casefold 并合并空白后的同类摘要和去服务意图后的前缀摘要。新池以最后一种跨服务去重，保留文件号、段位置最早者。固定字符串 PLAN-C-013| 后接纯文本摘要十六进制串，SHA-256 整数模 5 余 0 的对话全字段留出。
- 控制层必须看原始文件，包括服务、系统调用、前一用户轮的活动意图和必要状态。留出及重复判断先于目标值投影。探索集逐字段沿用 [009 投影](../../tools/009/sample009.py)，仅有效位置入字段统计。完整对象要求该方法所有可选分类字段均有效。状态缺项与调用补默认分开记录。
- 两个独立词面进程按随机不透明键正序与逆序遍历。除代码导入与预开输出，各自仅可读同一脱敏输入文件一次，仅含键、调用前 USER 和枚举数组。打开文件审计钩子拒绝越权，不声称系统级隔离。无 SYSTEM、意图、动作、默认值、旧候选、状态或来源索引输入。两次输出规范排序后字节完全一致。随后评分进程读取封存、状态和旧预测。动作与 SYSTEM 仅作评分后注释。
- 本轮为有标签的资格审计。模板去重先取各范围各类端点对话，保留最早摘要及该段全部合格字段。合格端点按各自定义判定，未要求所在组已找到另一方。私有逐题和分组配对明细留存，公开不提供样本和模板键。
