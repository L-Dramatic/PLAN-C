# 数据字典

CSV 第一行为字段名。n 为实际分母，计数为整数，比例在 0 至 1 之间，有符号净差为左减右，pp 为百分点。NA 代表不适用、无分母或抑制，不按 0 处理。所有配对沿用同一对话，各服务等权另列。方法比较以正确数高为好，错误与不可避免错误下界越小越好。各分层彼此重叠，不相加。

## 单位与规则

pool=old 为 012 已有轨迹，main 合计仅航班和目标酒店。Hotels_1 独立参照。train 为新探索池。scope 的 service、method、domain、width、field、type、default 表示服务、服务下意图、服务名去末尾编号、可选分类字段个数、服务意图下的具体槽、枚举类型、默认类型。total 是训练探索总体。旧数据字段 A/B 按原始角色。stratum 固定为严格原状态的空题、含显式具体默认值题、其余非空题。

mode=strict 是状态投影，equiv 是预测与答案两边都折叠唯一匹配的具体枚举默认。匹配前去首尾空格并 casefold。未定义、空串、dontcare、非枚举及歧义都不折叠。本批实际为 concrete 或 dontcare。真 null 表示省略，字符串 0 和 False 是值。A、B 模式仅在航班折叠单个角色。旧臂定义见 [012 字典](../012/DATA.md)。BA 与 V 分别指原版与 v5。C 固定阈值，S 共享偏移，F 分字段偏移，R 旧对象，M 旧保留掩码，LV 匹配模型生成值，LN 为数字规范化后的原词面过滤，raw 未过滤，O 知情只删多填，V.E 恒空。

纯文本 E 恒空。对每个 USER 轮和枚举小写化，独立英文 zero 至 five 变成对应数字，匹配连续完整的英文字母串或数字串。M 在命中集合语境表示命中的所有不同枚举，不漏掉嵌套。U 仅取唯一命中值。L 取最新轮、结束位置最靠后、命中词数最长者，仍并列时省略。两者均与旧版掩码方法 V.M 无关。

## 评分表

- [summary](summary.csv) 每层、口径、方法一行，按整段完整对象计。correct 为全对，accuracy 为其比例，empty 与 nonempty 为本口径下应空和非空数，false_fill 为应空却输出，nonempty_ok 为非空全对，keys_wrong_value 为键集合正确但至少一个值错。
- [fields](fields.csv) 以有效字段为分母，含对象不完整的有效位置。empty、explicit、other 为应空、具体默认、其余应填。extra_default 与 extra_other 分别为应空却写默认或其他值，missed_default、missed_other 为两类应填省略，supplied 为应填且有输出，wrong 为其错值数。correct 含正确省略。折叠后的空与漏填按折叠后的标签分。
- [paired](paired.csv) 以同一分母下 a、b 两法的整题正确性列 both、left、right、neither，依次为双对、仅左、仅右、双错。equal 是输出对象相同数。net 为仅左减仅右，pp 为 net 乘 100 除以 n。[macro](macro.csv) 是先按服务合计分子分母，再对有分母的服务等权平均，services 给实际服务数。unit 为 summary 和 fields 时 rate 是正确率，paired 时是净比例。
- [transition](transition.csv) 仅旧主组，列名按“严格类别_等效类别”形成 4×4 迁移矩阵。[recovery](recovery.csv) 仅航班，strict、equiv 为两种全对数。A_only、B_only 表示只折叠该字段就从错变对，joint 须同时折叠。三类互斥。[old_defaults](old_defaults.csv) 为历史封存每角色应填 state、显式默认 explicit、状态没有而调用补入 added 的数量。[expectations](expectations.csv) 逐项给出事前核对上下限、实测和是否相符。

## 探索池

- [catalog](catalog.csv) 每服务、意图、可选分类字段一行。values 是枚举个数，kind 按恰为 True/False 双值、全 ASCII 数字、其余分别记 bool、digit、text。[methods](methods.csv) 每个合格意图一行，explore 为段数，complete 为全部字段有效的段数，fields 与 valid 为位置和有效位置。无探索题保留零行。
- [funnel](funnel.csv) 依次为 total 原始、single 单服务、first 有首调用、unique 该轮唯一、service 服务匹配、method 符合意图、user 紧前用户、frame 唯一相应帧、active 活动意图一致。old_exact、old_normalized、old_text、old_source 是可重叠的剔除量，prior 为并集，repeat 为池内重复，conflict 为其中服务冲突。reserve 仅登记总量，explore 为剩余。[quality](quality.csv) 按位置给核验状态。
- [bounds](bounds.csv) 分母 positions 包括 invalid，valid 为核验通过的位置，complete 为其中所属对话全部位置通过的字段量。conversations、valid_dialogues、complete_dialogues 为对应去重段数。added 为调用补默认。empty_hit 是应空但有命中，other_hit、other_miss 分非默认需求的真值是否命中，ceiling 为前者除以 other。strict 和 equiv 为各自的错误下界。每个 z 组的大小减该组最高标签频数，再按层求和。z 固定为服务、意图、槽、完整命中集合，groups_strict 为组数，两口径共用这些组。[field_bounds](field_bounds.csv) 同定义，按槽列示。
- [evidence](evidence.csv) 每层、原状态、命中类别一行，n 为位置数，dialogues 为格内去重段数。none 没有命中，空字段 single 或 multi 表示命中一个或多个值。应填 miss、alone、nested 依次为有命中但无正确值、只命中正确值、正确值与其他值共现。[annotations](annotations.csv) 限真值未命中 USER 的应填位置，system 表示此前 SYSTEM 有字面提及，annotated 为有动作数组，affirm、select、either 为相应动作及并集。未解释动作所指语义。

## 自然配对

- [support](support.csv) 一行是一个范围、一类、一次独立配对。all、nonbool、text 分别为全部、排布尔、仅文本。raw 直接匹配，template 先按 USER 轮界和数字统一替换的词串签名去重。eligible、kept 是模板处理前后不同端点对话数，含没有找到对端者。pos、neg 是端点字段数，minimum 为各 z 组取较少一侧再求和，可跨字段复用对话。pairs 是类内对话不复用的实际对数。complete_endpoints、complete_pairs 为完整对象端点及两端完整的对数。bool、digit、text 是按配对字段类型累计。
- z 中命中集合按原枚举字符串排序，紧凑 UTF-8 JSON 字节排序遍历各组。每组先剔除本类已占用对话，再按规范化纯文本摘要排序逐一配对。H0 不按正端取值另分组。模板模式先按相同摘要次序每签名留首段及其所有合格字段。不同类别和范围独立执行。
- domains 和 domains5 为有对和至少五对的领域数。max_domain、share、remaining 给最大领域对数、占比和剔除后余量。[domains](domains.csv) 只列至少五对的领域。[type_pairs](type_pairs.csv) 汇总原始组容量和配成对数。[z_totals](z_totals.csv) 的 groups 和 two_sided 为端点分组总数和两端都存在的组数。[overlap](overlap.csv) 列两类已配端点对话的并集与交集。

## 公开边界

不发布逐题、逐模板、逐命中值和逐组键。小分母方法及其可差分的同服务方法、细粒度证据分层、身份敏感的动作项等合并、置 NA 或仅本地留存。总体不可关联的错误、迁移及门槛计数仍按真实整数给出。省略行不能当作零。公开重建以未抑制聚合为限，无法复查逐题对应、保留池键、模板去重或每组标签众数。检查摘要见 [checks.json](checks.json)，后加辅助表 z_totals 单独进入 FILES 清单。
