# 数据字典与核验范围

所有 CSV 为 UTF-8。有效题仅计一次。all 是 161 题、62 族，rest 去掉最大族 95 题后为 66 题、61 族。group 指这两个切面，不能相加。planned、valid、families 分别为计划题、有效题、独立族。0 是实查为零，NA 为不适用，withheld 为隐去的关联。没有用缺失补零。除回查外只比较预算 8。双精度十进制按往返精度保存，报告仅做显示舍入。

## 离散配对

- [relations](relations.csv) 每范围每关系一行。四列的全称是 space-C、space-B、compact-C、compact-B。space 两列相同，记为 X，compact-C、compact-B 分别为 Y、Z。a 表示三者全同，b 表示 Y=Z 且均不同于 X，c 表示 X=Y 且不同于 Z，d 表示 X=Z 且不同于 Y，e 表示三者互异。count 为题数，rate 为 count/valid。represented_families 在每类内部去重。为避免用已公开的族规模和互补格推断稀少事件来自哪些族，非空类族数仅留在本机，整体族分母照常公开。
- [summary](summary.csv) 每范围一行。四个带 vs 的字段按列名指示的两个贪心工具身份直接计差异题数。规范分词跨布局为 b+d+e，全部合法分词跨布局为 b+c+e，紧凑格式内部为 c+d+e。D_above 是紧凑 D 下界严格大于 0.05 的题数，D_and_switch 为其中紧凑 C/B 贪心改选的题数。0.05 只用于描述性核对。
- [marginal](marginal.csv) 全体紧凑格式按贪心改选与否一行。n 为行分母，changed 和 unchanged 只计已认证的 B 边际赢家与 C 的差异或一致。uncertified 单列。C 边际按原生顺序破同分，B 必须有一个下界严格超过所有其他上界。各臂贪心取允许集内最大保存分数，同分取较小词元编号。
- [first_difference](first_difference.csv) 全体紧凑格式按 reroute（路径变化、工具相同）及 switch（工具不同）分行。n 为该事件题数。shell、boundary、name、tail 按首个不同 B 边的完整字节跨度相对所有可达名称区间分类，分别表示名称前、跨界、名称内、名称后。illegal_under_C 为该 B 边不在当前 C 允许集的题数。multiple_after 表示出口后工具身份未唯一。c_unique、b_unique 按各自首次可达集为单元素时刻计数，before 指读入分歧边前已唯一，at 指读入该边后首次唯一，later 指更后才唯一。布局之间不按词元位置直接对齐。

## 连续量与区间

[exit_mass](exit_mass.csv) 按范围、布局和 metric 分行。[tv](tv.csv) 按范围和 metric 分行。total 为逐题和，mean 为 total/valid。sum_family_means 是每族先在族内按题取平均后再加总，family_mean 为该和除以 families。minimum 仅报告 outside 的最小值。用相同权重分别聚合端点，没有对未决项补全。

首出指从整棵规范路径树首次离开的边。区域后缀 single 或 multi 表示该边之后可达一个或多个工具。epsilon 为全部出口质量，multi 为所有多工具出口质量，M 只计 name_multi。outside 等于 multi−M，以外壳、跨界、尾部的多工具质量直接求和后核对差值。首出表不是贪心频率。

space_lo、space_hi 和 compact_lo、compact_hi 是同布局 B 对 C 的 TV 界，按 R1 首出上限截断。C_tv 是两布局规范分词边际向量之差绝对值之和的一半。B_lo、B_hi 是两布局 B 的 TV 界。对每个工具子集 U，已结算在 U 中的质量加完全落在 U 中的前沿质量得 L，加与 U 相交的前沿质量得 H。分别在全部子集上最大化 L_space−H_compact 和 H_space−L_compact，截到 [0,1]。反序同算。逐题检查 compact_lo 不超过 space_hi + C_tv + B_hi，容差 1e-10。

## 证据边界

[checks](checks.json) 中 records 和 distinct_envelopes 为断点数与去重数，trajectory_histories 为五档回放的评分历史合计，跨档有重复。max_existing_cache_error 来自原有无缓存对照。independent 是第二实现，模式数以分叉前缀和两条分叉边相等判定。original 依次为原 G 两端、K 两端和判读。其余核验计数见报告。wall、elapsed、cpu 单位为秒。

公开复算可从关系表重建改选数、从交叉表重建交集、核对分母和质量分解、用和与族均值之和重算聚合结果。不能由公开表单独证明题间配对、重建具体词元分歧或独立恢复逐题界。完整校验需私有原锁、断点、开发材料和词表。没有公开事件键、题族映射、位置指纹、逐题数值或可反推出单例的多维交叉表。
