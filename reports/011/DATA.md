# 011　数据字典

CSV 使用 UTF-8。每段对话在一个条件内一票。编号、轨迹、完整分差、个体标签、映射和重采样索引均只留本地。公共键 scope 表示单服务或 main。main 只包含 Flights_3 与 Hotels_4。BA 与 AB 表示原版输出次序，A、B 的展示次序固定。V 表示同题官方 v5 的 BA，I 合并两次单字段调用。变体、顺序和参照不扩充主分母。NA 为不适用、无有效分母或已说明的隐去项。

## 条件与冻结值

[锁](lock.json) 给出十进制和二进制浮点十六进制。保留自然生成的字符串须有 g 严格大于相应切点。g 在两类同时可达变为只剩一类时，取该次选择前真实合法集中前两名的原始 logit 差，平分取较小 token ID。等号删除，原生 null 不补，不能改值。条件名为顺序加下列后缀。

|后缀|A|B|
|---|---|---|
|G|tau|tau|
|C|tau|b|
|P|a|b|
|J|j|j|
|T|tau|舱位 f，星级 h|
|X|tau|舱位 h，星级 f|
|Ulow|tau|h|
|Uhigh|tau|f|
|D|tau|删除|
|AB 的 first|b|tau|

raw 为未过滤，E 为空，O 仅删除真实多填，L4 只在单个用户轮内对键名或枚举连续词匹配，数字相同，英文字母词相等或较短词至少 4 字母且为另一词前缀。V.origL4 用原始键名筛选同一 v5 候选。I.G 即 I.g。Restaurants_2 不使用 T、X 及两个端点。位置规则在 BA 上与提高 B 重合。

## 表的行与字段

- sources 每个文件一行，file 为固定源相对路径，bytes 是长度，blob 为 Git 对象 ID，sha256 为文件字节摘要。historical 每旧批次、服务及 all 一行，G、C、P、T 为完整对象正确数，equal 是 C 与 T 对象相同，win/loss 是 C 相对 G 仅胜/仅负，add_missing 是新增加的漏填位置。
- funnel 每服务一行。contains 包含该服务，single 仅该服务，first 有首调用，unique_call 首调用唯一，method 服务及意图相符，user 前轮为用户，active 唯一该服务 frame 且意图正确，consistent 状态投影和调用相符。prior 为历史重合并集，repeat 为本批重复并集。old/fold_old/text_old 和 exact/fold/text 依次为原文、归一化、仅归一化角色话语的重合数，三项可重叠。selected 为最终题数。
- summary 每范围、arm 一行。n 是完整对话数，correct、keys、same_wrong 为整题全对、键集对、键集对但值错，均除以 n。empty 中 false_empty 为空题误填，nonempty 中 nonempty_ok 为非空全对。extra 除以 absent 无状态位置，missing 除以 requested 有状态位置，wrong 除以 supplied 有状态且输出位置。_rate 是对应比例。upper 为同一候选的 O，filter_loss 为 upper 减全对，unreachable 为 n 减 upper。
- fields 每范围、条件、展示字段一行，n 对应每题一个位置，need 等于有状态数，correct 含应空且空，其他错误分母同上。explicit 是状态中的值等于官方默认值，不能当作用户逐字说出了默认值。implicit 是状态缺失而调用补默认。explicit_ok、implicit_extra 分别是在这些位置值对和多填。仅在主集合公开默认值聚合。
- paired 按范围、stratum（all、empty、nonempty）、左臂 a、右臂 b 一行。both、left、right、neither 为双对、仅左、仅右、双错，equal/different 是对象相同/不同，net 为仅左减仅右，pp 为 100 net/n。空题数和非空题数作为各层独立分母。
- bootstrap 主组每对条件一行。服务按航班、酒店排序，组内按私有可见摘要升序，Random(11) 在每服务整题有放回各抽原题数，所有条件共用抽样序列。reps 为 10,000。net 是原样本净题数，equal_pp 是两服务净百分点算术平均。lo/hi 为净题数升序第 250/9,750 项。histogram 每个 left_arm/right_arm 的净值 value 出现 count 次。只描述已选对话。
- risk 每范围、方向一行。need、absent 为 B 应填与应空。R 是 G 填对的 B，L 是 C 误删其中的数量，extra 是 G 的 B 多填，deleted_extra/deleted_wrong 为删除的多填/有状态错值，changed 为三类删除合计。net 是 C−G 整题正确数，lostT 是 T 误删原 G 正确 B 的数。loss_rate=L/R，zero_upper 仅在 R 正且 L 为零时给出单侧 95% 独立二项近似上界。
- bands 主组每方向与合并分段一行。原生 null 及 g≤tau 合入 null_low，change 对应 (tau,b]，高侧 (b,h]、(h,f]、>f 合入 high。n 为位置数，absent 应空，ok 应填且值对，wrong 应填错值，missing 应填但无候选，A_ 前缀只计 G 已判对 A 的子集。原六段计数留本机，合并保护小组与互补单元。
- decomposition 只计受影响的 B，n 为变动数，gain/loss 是 A 对时删多填/删正确，masked_extra、masked_correct 为 A 错时对应数量，wrong 为删除有状态错值，net=gain−loss。小组交叉项与互补单元不列，按服务主效应与损害另见 risk、paired。
- switch 每范围与 variant 一行，比较原 BA 和同题变体。raw_same、appear、vanish、different 依次指 B 候选相同、从空变字符串、从字符串变空、字符串异值。decision 是 C 最终 B 留删变化，filter_flip 是候选相同且留删变动，kept_change 为最终 B 含值变化。new_win/old_win 为 C 仅变体/仅原版对象全对。各臂 _gain/_loss 也按变体相对原版计。delta_diff 是变体净增减原版净增。
- cost 每范围与实际路径组一行。calls 为请求数，inputs 与 generated 是输入与生成 token 数（含输出 EOS），forward 为逐步前向，tokens 为缓存时实际送入模型的 token，cached 为复用 KV 步数，cold 为额外整条无缓存前向，cold_tokens 是对应输入总长度。I 为两次调用之和。main 与服务不能重复累计。
- results 记录门槛和简单对照。checks 记录样本、封存时序、访问、路径及核验。resources 给出字节、秒、时间点、峰值与实例回收。FILES 按 Git 文件字节核验，不含自身和根导航。
