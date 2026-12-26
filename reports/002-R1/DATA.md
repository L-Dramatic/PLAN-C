# 数据和复核边界

CSV 为 UTF-8，首行是字段名。layout、budget 分别为格式和最多展开数。space 为主格式，compact 为敏感性。相同题的五行不能视为五次独立观测。161 题共 62 族，最大族 95 题。rest 含其余 61 族的 66 题。NA 表示缺失或不适用，JSON 中为 null。计数 0 是实查为零，缺失不补零。浮点用可往返十进制，判定不使用报告舍入值。

## 配对、控制与判定

- [pairs](pairs.csv) 为每题每档一行。随机 sample 跨格式和预算复用，随机 family 连接[族表](families.csv)。state 为 valid、failed 或 missing。族表每档每族一行，n、scored 为计划及已通过验证的题数，cohort 为 giant 或 rest。
- [bounds](bounds.csv) 每行是去最大族后一个有效观测的 T 下界 lo、上界 hi。block 在同档内连同族，独立随机化，不连回 sample 或 family。档内 block 的大小多重集与族表有效题数匹配。未完成档仅含已有值。
- [summary](summary.csv) 每档一行。planned 等于 scored、failed 和 missing 之和。对每个 block 先取 T 两端点均值，再在 61 族等权均值得 G_lo、G_hi。K_lo、K_hi 统计族内最大端点跨过 0.02 的族数。容差 1e-10 内视为不确定，确定计数要求严格大于阈值加容差，可能计数要求不小于阈值减容差。G 下界严格大于 0.005 加容差且 K 下界至少 5 为 review；G 上界严格小于 0.005 减容差或 K 上界小于 5 为 stop；否则 unresolved。decision 为逐档诊断，最终只取最高完整有效主档。无效控制或不足全体时不作正反分流。sensitivity 不参与判读。
- [events](events.csv) 为每档每组 CS、CB、SB 三种贪心对比的联合频数 n。identical 为路径相同，reroute 为路径不同但工具相同，switch 为工具切换。[formats](formats.csv) 各共同预算按 comparison 对应的两格式事件交叉计题，行键为预算、比较、space 与 compact 事件。仅计同时有效的题，无记录的组合在有分母时为 0。
- [strata](strata.csv) 每档每分层按题汇总。shared、added、none 是 001 结构分层，n2、n3、n4 是候选数分层。每套分层各计一次，跨层族数不可加。n 为有效题数，families 为不同族数。CS、CB、SB 为切换数，其余为端点或质量之和，均值除以 n。小于 5 个有效值的分层不输出。

## 数值与成本

[statistics](statistics.csv) 为每档、每个 cohort、每个 metric 的题级边际。all 包含 giant 和 rest。n 为非缺失数，total 为和，p0 至 p100 按排序后 (n−1)p 线性插值。少于 5 条不提供分布。每列边际不能跨指标逐行配对。[scans](scans.csv) 为同组每个区间指标在四个 cut 下的确定 low、可能 high 题数，规则同 K 的容差，但单位为题。

- epsilon 为 B 首次离开 C 的概率，multi 为其中仍可达多个工具的部分，M 只含名称内部的多工具部分。unresolved 为 B 尚未结算质量。F 将出口质量按可达工具中的 C 比例分配，U 均分，H 仅把 M 改用实际后续分配。D、E、N 分别是 B 对 C、B 对 F、H 对 F 的总变差距离。各子集下界为已结算量加完全包含的前沿质量，上界加相交前沿质量。对参照分布作差后取所有子集最大值，再按 epsilon、multi、M 分别截上界。T 每端取 D、E、N 同端最小值。lo、hi 后缀区分两端。
- SC 为 S 与 C 的精确距离。BU、BS、Bsum、Bmean 是 B 对 U、S、全名对数总分、平均对数分的距离。后两者从共同规范前缀之后至逗号，按原模型全词表分母求对数再对工具 softmax。gap_C、gap_S、gap_B 是贪心沿途最小非平凡前两名 logit 差。top_change 为 B 边际赢家与后缀所指基线不同的指示，仅 B 下界严格超过所有其他工具上界时计。边际同分按原生顺序，贪心同分按较小 ID。
- [cost](cost.csv) 每档合计，n 为有效题数。wall、cpu 为题级评分墙钟秒及 CPU 秒，不含准备、写盘、停机或排队。forward、uncached 为本档常规及无缓存前向数，prefixes 为含继承缓存的唯一评分历史数。steps 是截至本档的展开总数，carried 为继承且展开数不变的题数。mask 为实查历史数，checks 为无缓存核对数，near 为存在近并列的历史数，max_error 为最大概率绝对差。各档历史与累计展开不能当作独立或增量工作量。
- [结构](structures.json) 为 Linux 本轮实测的模板、格式、前缀、掩码和边界计数，沿用[原字段定义](../002/DATA.md)。[数学控制](controls.json) 为合成算例，不能混入实测。运行锁和文件清单分别见 [lock](lock.json) 和 [FILES](FILES.csv)。

## 能复核到哪里

公开材料能按组重算分母、贪心切换、阈值计数、G、K 及判读。样本和族键只用于状态配对。高精度 T 与事件、分层、成本分表隔离，防止通过罕见组合关联到原题。公开材料无法把 T 连到具体切换或追踪同题跨档数值，也无法直接复原完整概率向量、工具身份或词元轨迹。重新查验原始语法接受过程、模型前向、题级上下界和重建私有断点仍需受保护的本地材料。
