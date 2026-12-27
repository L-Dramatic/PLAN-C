# 009　公开表字典与复算范围

所有 CSV 使用 UTF-8、LF。计数为整数，比例从原始整数求得，NA 表示分母为零、不适用或隐私抑制。数值仅对允许公开的汇总使用。各表没有个体对话、散列或跨表逐题关联码。时间戳是 Unix 秒，交接中的当地时间为北京时间。

## 取样与拟合

- [funnel](funnel.csv) 每服务一行。contains 为包含该服务，scope 为严格单服务，first 起依次检查首次系统调用、调用唯一、方法匹配、紧前用户轮及其唯一匹配意图，consistent 为状态、默认及调用一致。duplicate 与 duplicate_conflict 为精确重复和冲突剔除，pool 为合格数。old 为 005 数量，source_old、fold_old、same_fold、cap、new 为 007 扫描时的同源、旧题折叠重复、当轮重复、满额和入选。009 的 prior、overlap、cap9、repeat、selected 对应旧题、与旧题同源或折叠相同、服务满额、当轮重复及入选，其和等于 pool。
- [cuts](cuts.csv) 每拟合组一行。A、B 对应旧 BA 的次位、首位，joint、avg 为旧 BA 全局分差、局部平均概率。field 是达到支持条件的匿名字段，不能跨表拼接。n 是旧非空候选数，unique、candidates、ties 分别为不同分数、切点数、最低总错的并列切点数。threshold、hex 同一数的两种表示。状态存在为正，错值也算有状态。tp、fp、fn、tn 依次为真阳、假阳、假阴、真阴。errors 为误留与误删之和。支持不足回退到 τI。小于五项的字段拟合明细留私有。
- [old](old.csv) 每旧题策略一行，旧题用过标签，不作验证成绩。decision_changes 在 BA 各过滤方案中计相对 BA.g 改变的字段决定数，其他方案此列为 0 占位。其余列沿用主表。
- 旧题切点为相邻不同分数的中点，舍入到右端时取左端，另取最大值以及全留哨兵（最小值严格正用 0，否则 −1）。依次最少总错、最少误留、较大阈值。所有过滤仅作用于字符串，等于阈值时删除。

## 主表及配对

- [summary](summary.csv) 每个 scope、arm 一行。all 为全体，empty、nonempty 按目标空与非空分层，s_ 为服务，d_ 为领域，drop_ 为删除该领域的其余题，reduced 同时去掉 Homes_1、Hotels_2。每题两字段，酒店三服务同一领域。
- E 为空对象，I 是 IA、IB 分别生成后合并，AB、BA 为对应联合顺序。L4 是原 USER4 词面规则，g 用原单字段阈值，joint 用旧 BA 全局阈值，pos 让切点跟位置，key 让切点跟字段字母，field 跟服务字段，freq 为旧非空中的状态严格多数，avg 为合法集上值区间有交叠且有竞争的各步赢家概率的几何均值。无合格步记 1，跨两值时每个值各计一次。BA.key 与 BA.pos 重合不另计。[oracle](oracle.csv) 用真键只删多填，不参与排名。
- n 为对话数，correct、keys、same_wrong 分别是对象正确、键集合正确、键对值错，均除以 n。false_empty 为空目标误填，除以 empty。nonempty_ok 除以 nonempty。extra 除以 absent 无状态字段数，missing 除以 requested 有状态数，wrong 除以 supplied 有状态且输出数。raw_extra、raw_ok、raw_wrong 为过滤来源的多填、正确值、错值数，removed_extra、removed_ok、removed_wrong 分别以它们为分母。kept_wrong 分母为 raw_wrong，kept_extra 等于 extra。_rate 是相应比例。
- [paired](paired.csv) 每一有向比较 a 减 b 一行。both、left、right、neither 为双对、仅左、仅右、双错。equal 为对象相等，含相同错误。net = left − right，pp = 100 × net / n。[macro](macro.csv) 将五个领域各自的比例等权平均，domains 为有效领域数。a 为 arm 时 b 是方案，其他行为配对计数除以该领域对话数。metric 给出聚合项。
- [changes](changes.csv) 按方案与同输出 g 对比字段判留，opened 为新增保留，closed 为新删，changed 为两者之和。[decision_checks](decision_checks.csv) 每种自然来源一行，n 是字段机会，strings 是字符串数，no_step 是无可计平均概率步骤数（含 null），empty_score 是无分差数。tie、mtie 为 g、m 等于零，overlap 为两类下一步有交集，shared 为对侧最优在交集内，gm 为非空且 g=m，sm 为 s=m，simultaneous 为同一步决定两键的题数，cross 是纳入平均概率的跨两个值的步骤数。
- [cost](cost.csv) 为各方案名义 calls、inputs、generated（含 EOS）。needed_ 为 L4 匹配两键均为空就跳过该题后的成本，skipped 为可省请求数。单路径与干预成本分列，不将共享轨迹反复相加。

## 机制和干预

[mechanism](mechanism.csv) 每行在 kind、scope 和 state 指定的分层上配对同一对话同名字段。n 为字段机会，两个顺序合计每题两个。state 为 all、present 有状态、absent 无状态。

- order 左为该键作首键，右为作后键。intervention 左为前键写字符串，右为前键写 null。受控条件只比较自由的后键。A、B 指被比较的字段，AB、BA 指干预时的联合方向，f_ 为服务字段。focus 合并 Hotels_1 星级与 Flights_1 舱位，others 为余下十二个字段。front_given 和 front_absent 按前键有无状态，front_ok 和 front_error 按自然前键原始值与状态是否相符（都空也相符）。
- raw 为不过滤，g 为原切点，field 为旧 BA 同服务字段切点。各自的 both、left、right、neither 表示均填、仅左、仅右、均空。different 为均填异值。net 为仅左减仅右，delta 为 net/n，flips 为仅左加仅右。l、r 下的 ok 含应空且空，extra、miss、wrong 为多填、漏填、错值，diff 为两侧相应计数之差。D0、Dg 为干预行在 absent 层的 raw_net、g_net。
- 将原始填与不填的方向记为 +1、−1、0。与 g 过滤后相比，stable 为两次均无左右填空差，gone 为原有差异消失，appeared 为新增，persisted 为同向保留，reversed 为反向。s 为对字符串取正对 null 取负的普通分差，m 为可达字符串最大分减可达 null 最大分。先逐字段取左减右，再在排序下标 (n−1)q 线性插值得 q1、med、q3。显示四位小数，过小或可反推个体的交叉分层不发布。
- [upper](upper.csv) 每顺序按原首键写字符串 string、被删 deleted、删除后首键正确 front_ok、且原过滤后后键错误 upper 逐层取交集。只有最后一列为可能救回的题数上界。
- [repair](repair.csv) 每顺序一行。trigger 为原首键写字符串被删，触发时首键仍删，替换为已有 null 分支按固定切点过滤的后键。base、after 为全体原、新全对，rescue、harm 为救回、破坏，net 为差，different 为对象改变。calls、inputs、generated 是若把触发的分支整条另算的名义额外开销，suffix 是复用已有决定前历史后尚需输出的长度，含分歧步及 EOS。没有依答案选择。

## 重采样

[bootstrap](bootstrap.csv) 每个 test 一行，n 是抽样次数，low、high 是第 250、9,750 项。[histogram](histogram.csv) 为净差 value 及频数 count。test 为对照名时用 BA.g 减对照，reduced 只对 L4.BA，Dg、D0 是多填计数差。按服务及可见摘要升序，每服务用 Random(9) 的同一连续随机流 randrange(20) 抽 20 个整题，共 10,000 次。所有比较用相同抽样，reduced 跳过两服务的贡献。

[increments](increments.csv) 每个检验、服务、单题计数增量一行，count 为对话数，不含个体或其他条件的对应关系。机制增量先将同题两个后键相加。服务内将该频数多项式自卷积 20 次，再合并服务，归一化分母为 20 的总题数次方。精确边际分位与抽样区间分别列在 [public_audit.json](public_audit.json)，前者不替换预设抽样端点。

## 公开范围与资源

[release.py](../../tools/009/release.py) 对已经完成的汇总副本执行转换。旧字段切点仅显示支持至少 5 的六组，另有一组已拟合但留私有。机制交叉层至少 5 项，服务字段只给自然换序全状态合计，干预在服务与领域分解保留主机制所需的无状态层。前键条件优先保留合计与无状态后键。小组省略不表示结果为零。所有受控和自然对照仍有全体状态分层。

[resources.json](resources.json) 中 attempts 记录每次启动、可用内存、载入时长、锁和实际前向。phases 依次为安装和两次作业。elapsed 以秒计，内存和存储以字节计。costs 中 forward 为缓存调用数，shared_steps 为历史复用步数，tokens 为缓存调用处理长度，cold_paths 和 near_calls 单列两类核验调用数。nominal_input 按所有研究路径重复计入提示，prompt_tokens 对同题三个提示各计一次。账本与清理字段见[资源说明](RESOURCES.md)。[清单](FILES.csv)记录路径、Git 原字节数、SHA-256 及 CSV 数据行数，排除清单本身和根导航。
