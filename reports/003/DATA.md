# 003 数据字典

UTF-8 CSV，首行为表头。三张表的共同键为 strategy、group。J1 与 J2 均独立从 B 开始。all 含 161 题 62 族，rest 剔除最大族后含 66 题 61 族。n、families 为计划题数及族数，本轮全部有效。各布局、各策略及两种范围之间有配对或包含关系，不能相加扩大样本。0 是实查为零，NA 是不适用。未决显式计数，不代零或保持。浮点列以可往返十进制输出。

## 离散核验

- [summary.csv](summary.csv) 每策略每范围一行。original_changed 是原紧凑 B 与 C 不同，restored、original_B、third、changed_unknown 分别指回到 C、仍为原 B、其他工具、未决。original_same 是原先相同，maintained、new、same_unknown 分别指保持、改选、未决。cross_known、cross_changed、cross_unknown 为同一干预在两格式之间可判定、确定改选和身份未决的题数。cross_lo、cross_hi 按每题可达集是否互斥、是否存在不同工具对，分别加总。这里的跨布局范围是题数界。
- [coverage.csv](coverage.csv) 增加 layout，每个策略、范围、布局一行。direct 表示直接到工具唯一，certificate_only 为缺分且仅由充分条件确认，unknown 为仍未决。matches_C、differs_C 与同布局 C 比较。leaf_cert、count_cert 是 r 小于 k(g) 和 r 小于 2 的负 m 次幂的通过数，可重叠。两者均要求大于 1e-10 的严格间隔。
- trigger 计规范树上有删边的题。locations、removed 分别为受限的完整规范历史数、删边数，均先逐题计再加总。visited 数贪心走过的受限历史，diverted 数其中相对于 B 改变局部下一步的次数。hit_questions、changed_local_winner 为对应的去重题数。complete 表示追踪至完整短串终点，missing 是仍有多个工具时缺少分数的题数，off_tree 是身份重放停止时已离开规范树的题数。

## 连续量

[metrics.csv](metrics.csv) 每策略、范围、布局、metric 一行。total 是逐题和，mean 为 total/n。family_sum 是逐族先取题均后的和，family_mean 为 family_sum/families。maximum 只为 r 给出。带空格为 space，紧凑为 compact，跨格式为 cross。

- r 是干预后首出质量，r_B 是同一布局原 B 的首出质量。到达每个规范前缀的质量乘重新归一化后的边概率，分别累加到规范叶 k 或首次离树的出口。每个单工具出口直接结算，residual 为剩余多工具出口总质量。只追踪首次离树的历史，不给后续分配假想概率。
- 同布局 tv_lo、tv_hi 为 TV(J,C) 数值界。任意工具子集的已结算质量，加完全包含的多工具出口质量为下端，加有交集的多工具出口质量为上端。分别减去子集的 C 概率，遍历含空集在内的全部子集取最大值。上端还以 r 封顶。由于逐工具 k 不超过 C 且总和为 1−r，TV(J,C) 不超过 r。
- cross 下 C_tv 是 C 的精确跨格式 TV。令 u 为两布局 r 之和。tv_lo、tv_hi 为逐题将 C_tv−u 和 C_tv+u 截到 [0,1] 后的结果。lower_clip 是 max(0,u−C_tv)，upper_clip 是 max(0,C_tv+u−1)。公开版按这些修正项核对先逐题截断再聚合的结果。不可对组均值直接截断。数值界不表达抽样不确定性。

## 检查与披露

[checks.json](checks.json) 记录历史摘要数、核查范围、首出预测、守恒误差和复算差。history 是逐题去重的非终止规范历史数，allowed_scores 是在这些历史上逐一核实的 B 合法边分数个数。paths_replayed、paths_consistent 和 active_checkpoints、parents 按题与布局计。verified_prior 内层依次为四列相同、仅紧凑 B 不同，外层依次为 all、rest。position_groups 是首处分歧字节区间的不同模式数。chains 按题计通过必经链前提的次数。conditional_thresholds 的次序为紧凑最大值、紧凑题均、全体跨布局题均上界。wall 与 cpu 以秒计。source_lock_sha256 指向本地原锁，source 中的 lock_sha256 指公开锁。模型摘要取自既有协议和两套锁，不需读权重。

不发布题级表、位置和可连接键。仅列全体与去最大族的规定合计。两个切面的历史分母和差异总数已经公开，本轮恢复及保持均覆盖整组，未再按族、层或工具数交叉拆分。公开复算只能重建聚合运算、阈值与统一证书，无法凭此恢复或独立验证单条打分历史。
