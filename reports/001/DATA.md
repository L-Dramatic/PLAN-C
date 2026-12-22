# 001 数据字典

除 `FILES.csv` 外，表内记录均属于同一次 001。文件为 UTF-8，CSV 首行为列名，整数是计数或指示量，率取 0 到 1，浮点沿用原精度。0 为已测无命中或数值零，1 为是。`NA` 代表不适用，包括无命中的份额、无见证的局部字段及非本行条件。`WITHHELD` 表示为断开反查而隐藏，不能填 0。无开发题失败、排除或缺行。未测模型量没有数值行，受阻事项见 [RESOURCES](RESOURCES.md) 和 [PRIOR_ART](PRIOR_ART.md)。

## 题、条件与分叉

- [structure.csv](structure.csv) 每行一题，键 `sample`。`family` 为原连通分量的匿名键，`pool` 为本次公开字段相同的题组，不能代替独立工具族。`view=q3=q25` 代表两个 tokenizer 在本次路径上完全一致，只计一份。`status/included/exclusion` 分别为完成状态、是否计入和排除原因，`tools` 为题内候选数。开发题分母 161，族分母 62。先在题内按存在性计一次，再按族内至少有一题命中计族。交集在同一题上取，不把两种格式、分词器或路径当成独立题。
- `first` 为两个纯格式孩子共享至少两工具，`main` 另要求两侧各存在仍需后续 token 的身份路径，`direct` 为完整可归约开关，`format_remaining = main AND NOT direct`。`second0/1` 是各自规范路径内不同工具共享至少一个完整名称字符的 token 前缀，纯外壳不算。`third/only_post` 是任一工具或所有工具的两格式首次分歧均已到单一身份。`second` 为 second0 或 second1。
- `eq_available` 为有合法单点替代，`eq_early/eq_post` 为同工具路径在多工具或单工具节点分叉，二者可共存。`eq_canonical_alt_early` 要求早期分叉有规范路径参与。`eq0_witness/eq1_witness` 是对应同格式增广树中同工具两路径早期分叉，同时在分叉前或某孩子处有另一工具共享含名称字符的前缀。`eq_witness` 为两格式取或，`remaining = format_remaining OR eq_witness`。`reason` 为原缓存有见证 informative 或只有早期外壳竞争的 only-envelope。
- `eq_pre_shared` 为分叉前有名称竞争，`child_shared` 即 `eq_child_shared` 为至少一个孩子有名称竞争，`eq_both_children` 为两侧都有，`eq_two_sided_children` 为同一其他工具在两侧均可达。`eq_canonical_competitor` 要求相关名称前缀有另一工具的规范路径，`eq_alt_only_witness` 为存在两条均非规范路径的见证。上述为全树存在性，允许不同见证。`triple` 为原事后路径三元组核对。`alphanumeric` 即 `diagnostic_alphanumeric` 要求共享字母或数字，`diagnostic_one_replacement_only` 只额外加入一条替代路径，`diagnostic_proper_subset` 要求共享处排除至少一个候选。这三项是事后诊断。
- `w0_` 和 `w1_` 为原缓存每种格式保存的首个见证。`fork` 是分歧前相同 token 数，`reach/left/right/overlap` 是父、两个孩子和孩子交集的工具数，`has_canonical` 表示这对路径含规范路径。左右沿用缓存的两条路径顺序。不能据单例推断整棵树不存在其他见证。
- [diagnostics.csv](supplement/diagnostics.csv) 以 `sample,layout` 配对，每题五行。compact 是紧凑，space 是冒号后一个空格，union 是两种规范写法合并，eq0 和 eq1 分别在单格式内加入全部通过验证的单点替代。`ab_node_delta/ab_path_delta` 为原 B 减 A 节点数和叶数。`reach_equal/leaves_equal/depth_equal` 为当时两实现对可达集合、叶工具映射和身份深度的逐项一致标志。
- 所有成本表共用八个指标。`min_step/max_step` 为各路径首达唯一工具的最小与最大真实 token 数，根深度 0。`paths` 为去重路径数，`surfaces` 为不同表面串数，`nodes` 含根和终止叶。`unshared_tokens` 为独立逐路径长度之和，`shared_edges = nodes − 1 − paths`，`score_prefixes` 为原实现的孩子字典键数减路径数，均不计额外 EOS 成本。
- [forks.csv](supplement/forks.csv) 每题一行。`fork` 为格式分歧前深度，`distinct/prefix_match` 检查两边分支 token 不同及各自全部规范路径都匹配公共前缀和指定分支。`root/left/right/overlap` 为原候选数、两侧可达数及交集数，来自原工具顺序与全路径前缀核对。`all_tools/min_overlap_ge2` 表示两侧完整覆盖和交集至少二。`left_later/right_later` 分别比较并集两段最大身份步数与 fork+1，`ordered_depth_equal` 检查并集步数列表等于单格式顺序拼接。`node/edge/score/leaf/token_delta` 依次为节点、共享边、打分前缀、路径、未共享长度的并集减两单格式之和。`switch_A` 来自主遍历的全局开关证明，`agree_B` 来自原独立分区与直接后缀检查的一致记录，`eq_agree` 为等价分支分类一致。`mixture_error` 为合成权重下最大工具边际绝对误差。

## 原始统计与脱敏族表

- [families.csv](families.csv) 每匿名开发族一行，N 为族内题数，其余为各指标命中题数。来自历史开发簇计数，已与逐题输出比对。`X_and_Y` 表示同题交集，eq 指 eq_witness，`all_three` 为 first、second、third 交集。与原混合划分文件无关联。
- [summary.csv](summary.csv) 每个 metric 一行。`n/N/rate` 为命中题、总题、比率。`families/K/family_coverage` 为命中族、总族、族覆盖率。`ci025/ci975` 为按协议整族重抽取题率的描述分位数，仅原值。`max_family_hits/max_share` 为最大命中数与占全部命中的份额，`hit_HHI` 为各族命中份额平方和。`outside_largest/families_outside_largest` 排除题量最大族后的命中题和族。`bootstrap.json` 给出匿名最大族、规模、题量 HHI、重抽样分母范围、次数和种子。匿名族顺序不能恢复原随机抽取顺序。
- [cost.csv](cost.csv) 每 layout 和 metric 一行。`low/high/total/mean` 为题级指标最小、最大、总和、总和除以 161。所有成本是结构计数，不能换算真实模型开销。

## supplement 内的频数和配对

除下列求和表外，`n` 为该行联合条件的出现次数。按指定分母在同一指标内累加。分表间没有隐含行序关联。

| 表 | 行键和使用方法 |
| --- | --- |
| [joint](supplement/joint.csv) | tools、second0/1、eq0/1_witness 联合取值，每题计一次。覆盖全部 161 题，含未命中。 |
| [diagnostic_pairs](supplement/diagnostic_pairs.csv) | 每个 metric 按 second、eq 与该指标 hit 联合计题，分母分别为 161。 |
| [family_hist](supplement/family_hist.csv) | metric、族内总题 size、命中题 hits 的联合族频数。每项共 62 族，Σ hits × n 给命中题数，正 hits 行的 n 求和给命中族数。与具名族表重叠。 |
| [cost_distribution](supplement/cost_distribution.csv) | 每指标一个五条件数值分布。scope 为 paired 时五列是同题配对，稀有向量拆成 scope 指定单条件的剩余边际。对每条件分别选 paired 和该条件，再按 n 加权，合计 161。 |
| [strata](supplement/strata.csv) | tools、second、eq、layout 组合内的题数 n 及八个成本总和。 |
| [pooled_cost](supplement/pooled_cost.csv) | 每 pool 和 layout 的题数及八个成本总和，可通过 structure 关联。两张求和表均以和除以 n 得组均值，不能回填为个体值或相互叠加。 |
| [depths](supplement/depths.csv) | layout、role 规范或替代、首次识别步数 step 的路径数。每条件分母为其叶数。 |
| [identity_change](supplement/identity_change.csv) | 单格式 layout 下同一规范路径加入替代前后步数 base_step、augmented_step 的转移频数，各 458。 |
| [positions](supplement/positions.csv) | 增广 layout 中合法替代对应的原路径 token 下标 index，从零起，每种格式 2,349 条。不能从成功路径推回每个失败切点。 |
| [witness](supplement/witness.csv) | 增广 layout 下首个见证的单个 metric 与 value 的边际频数，每指标每格式 52。 |
| [local_branch](supplement/local_branch.csv) | 同一首例 left_multi、right_multi 指两侧是否各有多个工具，common_other 指两侧交集是否含另一工具，每格式 52。 |
| [mixture](supplement/mixture.csv) | 原始误差 error 的精确频数，共 161 题。 |

[FILES.csv](FILES.csv) 逐文件列出仓库相对路径 path、字节 bytes、SHA-256 和 CSV 数据行 rows，仅覆盖 reports/001 和 tools/001，排除自身和会随轮次更新的根索引，非表行数为 NA。[清单](manifest.json) 保留历史命令、时间、资源、锁和源文件收据。资源 metrics 顺序为遍历、统计、独立复核，时间为秒，峰值为采样字节。source_receipts 的 header 为源版本响应头，缺失为 null。original_result_hashes 属于私有历史文件，公开投影或换行规范化后用 FILES 校验。
