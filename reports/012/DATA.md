# 数据字典与复算边界

CSV 使用 UTF-8、逗号和表头。scope 或 service 表示服务，main 为 Flights_3 91 段加 Hotels_4 29 段，Hotels_1 27 段及 Restaurants_2 44 段不混入。n 为行内实际样本数。同一原可见对话摘要贯穿两版和各条件，公开只给聚合。计数按原题累加，比例为分子除以对应分母，NA 表示分母为零、不适用或抑制，不作零处理。除损失、误差和成本外，正确率、净增及排序胜率越高越好。

## 条件 arm

- BA 与 V 分别为原版及改写后的 B 先生成。AB 为原版 A 先生成，I 合并独立两次生成。只滤除已生成的字符串，不补原生空。raw 保留全部字符串，E 全空，O 用答案仅删多填，不修值，作为知情上限。R 直接沿用原版 C，M 仅沿用其保留位置并取 V 自身的候选。
- 首次从两种类型均可达转为仅一种可达时，g 为合法最高与次高 logit 之差。s 在字符串取正、空取负。严格大于切点才保留。G 使用双 τ，C 使用 τ 和 b，P 使用 a 和 b，Uhigh 使用 τ 和 f，T 在航班用 Uhigh，酒店用 τ 和 h。D 在 C 基础上清空 B。原精度见 lock.json 的 cut_hex 和[旧规则](../../tools/011/fixed.py)。
- S 与 F 在 C 上加另一折相同服务的平均 s 差（V 减原版），S 合并两个位置，F 按字段。均含空。L4 在调用前每个 USER 轮内对键名或枚举进行连续词匹配，允许双方至少四字母的前缀。LN 先把独立英文 zero 至 five 换为数字，保留 L4 其余规则。LV 只匹配规范化后的生成值完整连续词，按小写英文字母串或数字串分词。均无否定推理。ZL 单列航班，A 只看独立的 0 或 zero，B 用当版 L4。ZL_HotelC 在目标酒店保留 C。

## 对象、字段与反例

- summary 每组每条件一行。去真空后要求整对象相同，correct 为全对，keys 为键集合对，same_wrong 为键对值错。empty、nonempty 为应空、非空题数，false_empty 为应空却填写，nonempty_ok 为非空全对。requested、absent 为应填和应空字段数，supplied 为应填且实际写出。extra、missing、wrong 分别为多填、漏填、错值，分母依次为 absent、requested、supplied。前 3 项正确或错误对象率分母 n，其余对象率用对应空或非空题数。macro 逐指标先算两服务比例再等权平均。objects 将整题拆为对、仅 A 错、仅 B 错、双错。states 为主组按应填个数的总量。
- risk 每条件每字段。pos、neg 对应应填和应空。与同版 C 比，lost 为填对后被删，restored 为漏填后填对，changed_value 为都保留但异值，changed_correct 为其中原本填对。相对 raw，native_absent 和 native_wrong 是必要候选原生缺失和错误，new_miss 是有必要候选后被删，deleted_correct 是其中正确候选，removed_extra 是删除多填。rescue_blocked 为删掉该多填仍未全对，loss_blocked 为删正确字段时原对象已错。R 是跨版返回，需结合值变化解释。
- cross 以 BA → V 同题同字段为单位。empty、appear、vanish、same、different 对应双空、出现、消失、同值和异值。keep/drop 组合依原版、V 的 C 是否保留，未生成也算 drop。diff_present 为异值有状态，correct_lost/new 为正确候选消失或出现，wrong_lost/new 为旧错值离开或新错值出现。same/diff 加 keep 或 drop 表示新留或新删，same_damage/rescue 指同值对变错或错变对，same_true_deleted 是同值真值误删。damage 的 events 跨字段计，affected 跨对话去重。
- lexical 的 digit、word、zero、bags、overlap、both_forms 分别是数字、英文、二者并、行李词、零与行李词交、两种零交。tp/fp/fn 对航班 A 状态计数。diagnostic、zl_risk、zl_pairs 仅给事后组合及其对照，口径同主表、风险与配对。expectations 是封存后人工列出的复核点，eq 为等式，ge 为下界，match 为是否满足。
- subsets 为主组分层，nonempty、same_A/B、explicit 分别为非空、该位置两版相同字符串、至少一项显式默认。defaults 按主组字段列状态明确等于默认值时的输出及正确数，缺省补入 added 本批为零。one_bounds 单字段题给不泄露双字段小组的逻辑界，上界为非空正确与单字段总数之小，下界为非空正确减双字段总数并限非负。精确计数与敏感互补配对留本地。

## 排序和分词

- ranking 每服务、字段、集合、分数一行。all 全位置按状态，both 两版均有字符串且正类均正确，same 再限同值。single 按单版字符串比较。no_candidate、wrong_excluded、different_excluded 依次排除无共同候选、有错值、异值。pos、neg 为支持数，pairs 为乘积。W/T/L 表正分高于、等于、低于负分，双字符依原版、V 排列。AUC 为胜加半平除以对数。flips 为 WL+LW，fraction 除以 pairs，affected 为翻转涉及的去重正、负题数之和。任一类少于 5 时 supported=0，仅公开支持量。BA_equal、V_equal 为该集合 m=s 的位置数。m 取字符串侧最高分减空侧最高分。
- shift 为 s 差的均值、线性插值四分位数（下标为 n 减一乘分位）、正负零计数，up/down 按 C 切点，sign 为严格变号。same_top、same_legal、same_edge 为赢家、两侧集合、跨界类型一致数。仅给汇总，不给小于 5 或可相减得小组的分数摘要，部分近重合层仅在本地。
- legal 为两侧大小 nv、nz 和交集大小 shared 的频数。tokens 中 nv、nz、common 为位置上的大小之和，overlap 为存在交集的位置数，shared 为另一侧最高项共享的位置数，tie、mtie 为 g、m 等零。start/end 为赢家跨入或越出值边界。九格依次为最高及次高的仅字符串、仅空或共享类型。opposite 为次高只支持另一侧，other_possible 包含共享次高。equal、unequal 比较 s 与 m。

## 配对、折和成本

- paired 每组每层每个有序比较 a、b 一行。both、left、right、neither 为双对、仅左、仅右、双错，equal 为对象相同。net 为仅左减仅右，pp 为净百分点。masked 仅评分时忽略航班 A。去掉航班直接看 Hotels_4。histogram 为每个净题数 delta 的次数，intervals 的 low、high 取第 250、9750 个升序值，macro_pp 为两目标服务净百分点等权。Random(12) 共用一万次索引，每次先航班后酒店，组内按原摘要升序整题有放回取原数。固定折、估计与服务，描述范围不含重拟合或服务抽样。
- folds 按服务、测试折 test、条件和字段列参考题数 references、平均差 d、两均值之差 separate、二者差 diff 与实际切点 cut。limits 按折列 S 方向，非负时保留 C 的 A 漏填约束，负时保留 B 多填约束，再与 O 取小得 bound，并列实得。
- cost 为历史调用量。current 是该折全部当前题，除以 n 得每题平均。reference 是一次缓存另一折所需的两版，batch 为服务内两折去重合计，重复显示两次不可相加。V_only 适用于 V 的原生和词面规则。calls 请求数，inputs 输入、generated 输出含结束符，forward 常规前向，cached 缓存步，tokens 参与前向的 token 数，cold 与 cold_tokens 为冷核验次数及 token 数。new_forward 是本轮实际新增。access 按方向和文件类别列文件数、打开次数及许可子清单摘要。FILES 清单不含自身及根导航。

## 接口角色

原版 A/B 依次为 Flights_3 的 number_checked_bags 和 flight_class，Hotels_4 的 smoking_allowed 和 star_rating，Hotels_1 的 has_wifi 和 star_rating，Restaurants_2 的 price_range 和 has_seating_outdoors。V 保持角色一一对应，具体接口别名见旧锁的 variant。
