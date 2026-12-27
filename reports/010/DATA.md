# 010　公开数据字典

CSV 为 UTF-8，计数是整数，率为比例，pp 为百分点。每批内同一对话配对，两个顺序共享对话。007 仅有 BA。NA 表示分母零或不适用，masked 为小组分数保护。保留分母和小计，未发布个体、可关联行键或少于 5 项的分数统计。步骤数和成本按题求和。

## 键和条件

- batch 为批次，order 或 use 为使用顺序，fit 为 005 拟合顺序。A/B 始终指原展示位置。service 为服务，field 为同一展示字段。scope 的 all、empty、nonempty 为全体、空、非空。s_ 为单服务，d_ 为单领域，drop_ 为删一领域。drop_Hotels 删除三个酒店服务。reduced 删除 Homes_1 与 Hotels_2，posthoc 删除 Buses_2 与 Hotels_2，后者看过 009 后指定。
- arm 中 AB/BA 为原始自然输出，后缀 .g 用固定单键切点，I.g 为拆成两单键，L4 为旧用户字面匹配过滤，E 为空。O 为只保留真实键的自然候选上限。J、F、K 后两段依次为拟合与使用顺序，全局、逐字段、共同支持字段分别拟合。g 或 F 后接 S、Z、pref 表示固定自然前键最终输出，后键来自字符串分支、null 分支或 005 对应组前键原始字符串严格过半选择 S，否则 Z。此处 F 为 BA 拟合。repair 只在 g 删除前键时切换后键。mean 和 center 固定原 F 前键与自然候选，用校正分数和中心分数过滤后键。

## 校准和成绩

- old 每旧顺序一行，除下述错误统计外，steps 含 EOS，required/covered 为必要/已覆盖合法分数，removed 仅另一序合法，missing_logits 为缺件，shared 为对侧最优 token 两类共享的决定位置，simultaneous 为同一步决定两键的题数。
- support 每个顺序的全局和服务字段各一行。n 为自然字符串数，positive/negative 按真实存在计数，错值也算存在。fit 为可拟合，common 为两序均可拟合，cut 为实际切点的 float.hex，回退使用固定切点。front_strings 为该服务 16 题前键原始非空数，prefer 为多数选择，重复在同服务两行，勿相加。
- summary 每批、范围、条件一行。n 为对话数。correct、keys、same_wrong 分别为全对、键集对、键集对但值错，均除以 n。false_empty 为 empty 中误填，nonempty_ok 为 nonempty 中全对。extra 为 absent 无状态位置上多填，missing 为 requested 有状态位置上漏填，wrong 为 supplied 有状态且输出位置上值错。后缀 _rate 按上述分母。calls、inputs、generated 为名义请求数、输入和输出 token 数，additional 是额外分支数，needed_ 允许 L4 词面集合空时跳过。O 沿用原路径成本，不包括知情成本。
- matrix 每批、规则、拟合序和使用序一行，C 全对，O 真键筛选上限，gap 为 O−C。field 每批服务、使用序和展示字段一行，只计原始自然错误，n 为对话数，每题该字段一个位置。
- paired 以 batch、scope、左 a 右 b 配对。both、left、right、neither 依次为双对、仅左、仅右、双错。equal 是两对象完全相等，含双错。net 为仅左减仅右，pp 为 100 net/n。macro 每批、条件、指标一行，a~b 是两条件的配对净差率。先领域内汇总再对有分母的 domains 个领域等权。
- bootstrap 以 batch、a、b 为键。每批单独 Random(10)，服务及私有 k 升序，服务内 randrange 有放回抽原题数，整题共用索引。折和均值固定，不计重新校准的不确定性。bootstrap_hist 每个净差 value 的出现次数 count。两类模拟表中 reps 为 10,000，avg 为模拟均值，lo/hi 为升序第 250/9,750 个，先除以 scale 还原题数。

## 机制

- branch 以 rule、order、stratum、value 为键。g、F、same 依次为固定单键、旧 BA 逐字段、同序逐字段。all 为总体，按 need 后键应填、T 自然前键原始字符串、front_needed 前键应填、w 前键最终正确的 0/1 分层，后缀 _need0/1 限定后键。互补单元过小时一并省略。各层互相重叠。n 是后键数，其余列为事件和。
- both/onlyS/onlyZ/neither 为后键双留、仅 S、仅 Z、双删，different 双留异值。good、wrong、extra 加 S 或 Z 为值对、应填错值、多填。risk 和 exposed 为仅 S 且应空及其中自然走 S，help 和 saved 为仅 S 且值对及其中自然走 S。cS/cZ 为后键正确，含应空且空。d 是 cS−cZ，Td、wd、Twd、wZ 分别逐题乘 T 与 d、w 与 d、T 与 w 与 d、w 与 cZ 后求和。natural 与 object 为自然后键对与对象对。best 为任一后键对，upper 为 best 且前键对，blocked 为 best 但前键错。blocked_rescue 是其中自然后键错的数量。rescue 为 upper−object。
- effect 按 rule、order、scope 汇总。每服务顺序组 20 段，positive/negative 是 d 正负数，mode_agree 为 T 多数计数，constant 表示 T 恒定，active 表示 T 和 d 均变，effective 为有效组题数。Z 即 cZ 合计。H20 = 20 ΣTd − ΣT Σd，Hobj20 将 d 换为 wd。先组内计算再跨组求和，除 20 得 H 和 Hobj。expected、expected_obj 为保留各组 T 比例时后键和对象正确数的解析期望。variation 按规则列有效组数、服务并集及去重对话数。
- shuffle、shuffle_hist 以规则、顺序、metric 对应 H 或 Hobj。独立 Random(10) 每次按服务升序，在各自 k 升序内打散整题成对 T，只索引本题分支。直方图 value 为题数的 20 倍，模拟均值与区间已经换回题数。分析描述关联。

## 分差和审计

- shift 每范围、方向与 metric 一行。delta 为同题后键有符号分差 sS−sZ，residual 再减异折均值。pooled 合并位置。n 是位置数，avg 均值，q1/med/q3 用 (n−1)q 线性插值。nonpositive 为非正数，abs_mean 为平均绝对值，mad_mean/mad_median 为相对均值/中位数的平均绝对偏差。
- ranking 每范围、方向一行。W/L/T 为状态正例分数相对负例高、低、平，两个字母依次表示 S、Z。只配同一服务同一字段。fields/n 为字段数与位置数，pos/neg 为状态正负数。usable、used_pos、used_neg 和 pairs 为双类字段数、其中正负数和可比对数。aucS/aucZ 为胜加半平除以 pairs。auc_macro 为方向、分支上先汇总域内可比对再对有效领域等权。
- limits 每范围方向一行。outside 为均值修正越过两分支区间，outside_candidate、outside_changes、outside_kept 为其中有自然字符串、相对原 F 输出变动、校正后保留。both_raw、raw_diff 为双字符串及其中值不同，both_keep/drop 为原 F 双留/双删。candidate、front_ok、natural_ok 为自然后键字符串、前键对、自然原 F 对象对。filter_upper 固定首键且只能保留或删除自然后键的知情全对，rescuable 为相对原 F 可增加数。center_changes/mean_changes 是相对原 F 对象变动数。
- overlap 每批对一行，na/nb 为各自对话数，exact、folded、source 是可见键、归一化可见键、源对话交集。access 为批次、遍历方向、白名单类别，files 是文件数，opens 含先验摘要核对，digest 是类内文件名与摘要映射的整体摘要。FILES 按路径记录字节、SHA-256、CSV 数据行，排除自身与根导航。
