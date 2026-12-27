# 008　复算字典

UTF-8、LF、逗号分隔，NA 为分母为零、无有效比较、不适用或保护小组。计数均为整数。除专门标明的展示精度外，浮点使用 Python 可回读表示。对话为统计单位。配对依同一历史可见输入摘要，字段再按 schema 的 A、B 对齐。无逐题标识、个体分数、内容或映射。重复的服务、折、字段、条件与排序对不能当独立样本。

## 分层与方案

- scope 取 all、empty、nonempty、s_服务、d_领域、drop_被删领域。酒店三个服务同一领域。字段表另有 A、B、服务或领域后缀 .A 或 .B、A_after_null 和 A_after_string，后两项按原联合 B 值分组。n 随表为对话数、字段数、切点拟合项或重采样次数。
- arm 中 E 为空对象，I 合并 IA 和 IB，N 只取 N-BA，X 是强制边界的单字段条件。L4 为旧 USER4 过滤，g 和 m 后缀用相同原阈值。joint、position、frequency 为 005 联合校准、B/A 位置校准和服务字段频率。true.I、true.N 仅在评分时给真键，只删不补。
- g 取决定字段类型的实际步之前的合法前二分数差。s 在输出 null 时取 −g，字符串时取 g。m 为可达字符串的最大分减可达 null 的最大分。仅保留严格超过阈值的字符串。

## 旧题及主比较

|表|行与字段|
|---|---|
|[thresholds](thresholds.csv)|每个拟合位置一行。threshold 和 hex 同一切点，unique、candidates、ties 为不同分数、候选切点、最低总错误并列切点数。正类为有状态，tp、fp、fn、tn 为真阳、假阳、假阴、真阴，errors = fp + fn。|
|[frequency](frequency.csv)|按冻结 keep 决定合并旧服务字段。fields 为字段组数，yes、no 为旧联合非空中有、无状态计数。每字段先比较 yes 严格大于 no，再合并。公开可查总量与方向，不能还原各字段决定。|
|[old](old.csv)|每旧方案一行。correct 为完整正确，empty 为空目标数，nonempty_ok 非空正确，given 有状态且输出，extra 多填，miss 漏填，wrong 已给且输出中值错。|
|[summary](summary.csv)、[oracle](oracle.csv)|每层每臂一行，后者用真键。correct、keys、same_wrong 分别为对象正确、键集合正确、键对值错，分母 n。false_empty 是空目标误填，分母 empty。nonempty_ok 分母 nonempty。extra、missing、wrong 分母分别为 absent 无状态、requested 有状态、supplied 有状态且输出。_rate 为对应比例。removed_extra、removed_ok、removed_wrong 为自原臂删掉的多填、正确值和错值，kept_extra、kept_wrong 为保留错误数。|
|[paired](paired.csv)|每层有向比较 a 减 b。both、left、right、neither 为双对、仅左、仅右、双错，equal 为两对象相等，含相同错误。net = left − right，pp = 100 × net / n。|
|[macro](macro.csv)|每比较与 metric 一行。a 为 metric 时 b 是单臂，删除数按每题计，其他按主表分母。其余行为两臂配对计数除领域题数。rate 为 domains 个有效领域的等权均值，百分点另乘 100。|
|[bootstrap](bootstrap.csv)、[histogram](histogram.csv)|每个 b 均被 N.g 减。前表 low、high 为净题数区间端点，_pp 为相应百分点。后表 count 为该净题数 net 的出现次数，未列者 0。|
|[cost](cost.csv)|每臂的原始来源 source，calls 为名义请求数，inputs、generated 为输入和含 EOS 的生成长度总和。needed_ 为 L4 两字段均判空就跳过该题后的量，skippable 为少用请求数。条件间共享来源，不相加。|

## 字段与排序

- [field_stats](field_stats.csv) 每层每条路径一行。nonnull 为写出字符串数，positive 为真实存在数，extra、wrong、miss 同旧表。lost_ok 为删除正确值，lost_required 为删去有状态的输出，kept_extra、kept 为固定 g 判留的多填和全部。overlap 表示两类可达集合相交，shared 是对侧最优也共享，tie、mtie 为 g、m 为零，gm 为非空且 g=m，sm 为 s=m，decision_diff 为 g、m 固定阈值决定不同。计数以字段为单位。
- [transition](transition.csv) 每行 I 到 N 的配对分层。both_null、lost、gained、same、different 为均空、失去、新增、均非空同值、均非空异值。仅同值再分 retain_both、only_I、only_N、retain_neither。
- [position](position.csv) 每位置、条件、分数、subset 一行。all 为全部，strings 为原非空。avg 为均值，q1、med、q3 按有序下标 (n−1)q 线性插值。小于五项仅记数量。分数均值显示三位小数，分位四位。
- [auc](auc.csv) 每条件、层、目标、分数一行。all 为全部，value 为本条件非空，X_null 为 X 空，lost 为 I 非空转 X 空。state 为有状态，correct 为候选值正确。n、pos、neg、dialogs 为字段、正、负及覆盖对话。c_ 限同服务字段内两类都出现的有效组，fields、domains 为有效字段组与领域数。每个正负对比较分数得 win、tie、loss，pairs 为三者和。weighted 为 (win + tie/2) / pairs，macro 先在有效字段内算，再领域内等权，再领域等权。pool_ 为跨字段直接混合。
- [auc_cells](auc_cells.csv) 每行一个有效同服务字段的比较计数，auc 为胜加半平除以正负对数。domain 为每个分析块重新排列的匿名领域组，仅用于组内聚合，跨块不可连接。保留相同行的重数，无服务、字段或逐题标识。单类字段不入此表，仍进入混合统计。

## 强制边界

- [mass](mass.csv) 每个层和局部量一行。I_value、I_keep、same、both_null 分别为 I 有值、原阈值保留、I 与 X 同一字符串和均空。lost 同上。a、z、w 为原字符串专属、null 专属、共享空格质量，r 为强制独立空格后的字符串质量，p = a + w × r，delta = p − r。valid 为结构验证通过数，minimum、maximum 为该层极值，above 为严格超过 1% 数，rate 分母 valid。均值与分位算法同上，局部质量保留计算精度。
- [shift_stats](shift_stats.csv) 每层、分数和分组一行。I、X、delta 分别为原、强制、X−I。分组少于 5 项不列分数行，保留总体。展示精度同 position，delta_avg 由展示均值相减，误差至多 0.001，其他分位直接在逐项差上计算。up、equal、down 为上升、不变、下降。rho 只对同服务字段按平均秩求相关，常数列 NA。ww、wl、lw、ll 为 I 到 X 两次同字段正负对排序胜负。tied 为至少一次同分，tie_I、tie_X、tie_both 为各条件同分及交集。
- [offsets](offsets.csv) 每个测试折、分数、cell 一行。train 为对折，n 为该折参与的字段数，global 混合或按服务字段分开。delta 为 I−X 的中位数，加到测试折 X。无标签。
- [decisions](decisions.csv) 每分数、规则、折或合并一行。orig、raw、global_shift、field_shift 依次为原、强制未校正、全局和逐字段平移。dialogs 为对话数，n 为字段数。相对原决定，both、opened、closed、neither、same 为均开、误开、误关、均关、相同。recover = both / (both + closed)。混淆计数以真实存在为正，precision、recall 的分母为判开及真实存在。keys 为完整键集合正确对话数，gained_keys、lost_keys 为较原新增和失去的正确题。no_X、no_I 为判开但相应路径无候选。fixed_fp、fixed_fn、new_fp、new_fn 为纠正或新增的假阳、假阴。
- [dual](dual.csv) 每分数、规则、目标层一行。以原 I 候选套决定，相对 I.g 的对象配对和错误字段沿用主表定义。需要目标折原值。

[清单](FILES.csv)列 path、Git 字节数 bytes、SHA-256、CSV 数据行数 rows，不含清单自身和根导航。[冻结](lock.json)记录输入、代码和约束，[检查](checks.json)记录回放、封存、锚点及局部条件计数，[复算输出](public_audit.json)保留主判据和决定恢复判据。
