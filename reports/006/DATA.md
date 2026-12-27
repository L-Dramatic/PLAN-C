# 006 数据字典

CSV 为 UTF-8，首行列名，计数精确，浮点以 Python 可回读精度保存。NA 表示分母为零或不适用，不补零。私有配对用同一对话的可见输入摘要，字段配对再加服务与真实键。公开表不含个体键。分层有重叠，禁止跨层相加。服务名首个下划线之前为领域。Hotels 三服务合并。正确、净胜、AUC 越大越好，错误和成本越小越好。

## 题级

- summary.csv 每行对应 scope 和 arm。all 为全体，empty 和 nonempty 按目标状态区分，only_ 是单个领域，drop_ 是删除该领域。n 是题数。correct 为归一对象完全相同，keys 为键集相同，same_wrong 为键对值错，均除以 n。requested、absent 为已给及未给的字段数，miss、extra 分别以两者为分母。supplied 是给定且输出的字段数，wrong 为其中错值数。
- arm 无点号时为原始对照。点号前 L4、N、I 分别取用户词面、N-AB 和 I 的非空键。L4 逐 USER 轮匹配键名或枚举的连续英文或数字词，英文完整短词至少四字母时允许前缀。后缀 Dmap、Ps、Qs 为原映射、P*、Q*。按空、A、B、AB 的顺序，原映射选 P 的 ABR、RBA、RAB、U，Ps 只将第三项替换为 ARB，均返回完整投影。Qs 取空、原 Q-BA、过滤 Q-U、过滤 Q-U。其他后缀指同名来源输出与 K 取交，不回填。I 是 IA、IB 合并。D 和 Dn 为原映射配 L4 和 N，E 为空，P-L4 和 Q-L4 为各组 U 用 L4 过滤。
- K_ok 是 K 正确数，off_K 是最终键偏离 K 数。K_ok_value_wrong、K_ok_changed 分别是 K 正确后保键错值和改变键的题数。K_bad_fixed 是 K 错但最终对象正确，其中删除多余键纠正的计 deletion_fix。K_bad_keys_fixed 只要求最终键正确。以上均按题计，原对照不另接 K。calls、skip 是含识别成本的名义解码次数与空 K 可省则省的次数，规则见[资源](RESOURCES.md)。
- recognition.csv 每行一种 K，empty、A、B、AB 是四种预测键型，exact 是键集合正确题数。equivalent.csv 仅列全体对象逐题一致的策略对，不保证成本相同，也不保证在其他数据上等价。
- pairs.csv 每行一个范围和有序左右策略 a、b。both、left、right、neither 对应双对、只左、只右、双错。net 为左减右，equal 为输出对象相同数，含同错。反向读取时互换左右并取反净差。macro.csv 每行一对，在各领域先除以该领域 n，再对 domains 个领域等权。oracle.csv、oracle_pairs.csv 使用相同列义，仅评分端把真实键集合传给路由。提供 K 的代价不计，不能作为可部署策略。
- shapes.csv 每服务每个固定臂与 U 一行，统计输出键型，modal 为最多键型的题数，types 为不同键型数量。agreement.csv 每对同组臂一行，masks.csv 每组、掩码、服务一行，all 为合计。首个固定臂最低位。P 依次 RAB、RBA、ARB、ABR、BRA、BAR，Q 依次 AB、BA。rep 为事后代表。P 依次优先含 RAB、含 RBA 或 BRA、含 ARB、剩余，分别代表为 RAB、RBA、ARB、ABR。Q 优先 AB。keys、objects、paths、correctness 为键相同、对象相同、含 EOS 路径相同、正误相同数，反例数用 n 减。此两表 left、right 为各自正确总数。
- optima.csv 每范围、组、服务、候选一行，mask 后跟十进制掩码，其余为 005 的 C16。diagnostics.csv 先按服务算。O 为任一固定臂对，F 为所有掩码正确数的最大值，B 为 C16 最大值，G 为 O 减 F 和 B 的较大值。W、both、reverse、neither 为固定臂至少一对和 C 至少一对的仅前、均有、仅后、均无。Wplus 为把 P-ARB 加入对照后剩余 W，W_only_B 为原 W 中仅 B 题数。先按服务求值再按领域相加，保留负数。

## 字段级

- layers.csv 每层一行。all 为全体，miss 为该字段 L4 未命中，value 为该字段 I 非空，main 为交集，exclusive 从交集剔除对侧最佳仍可走两类的机会。n 为机会，dialogs 为去重对话，pos 和 neg 为有无状态。filled 为有状态且写出，ok 和 wrong 为其中值对和错，extra 为多填，missing 为漏填。unresolved 为未决，valid 为可核数。equal_gap 是 m 精确等于普通分差的数量，overlap 是两候选集相交数，shared 是对侧最佳共享数，tie 与 top_tie 分别是 m 为零与普通前两名同分数，cross 指实际决定 token 同含冒号后分隔空格和至少一个值字节。
- fields.csv 每层、分数和有效服务字段一行，在领域内无标识排列。重复的统计行仍是不同服务字段，不去重，不按行号跨表连接。m 为最后双可达历史上的非空侧最大值减 null 侧最大值。gap 为普通合法前两名分差。votes 为 N-AB、N-BA 判该键非空次数。均按高分预期有状态。win、tie、loss 为正样本对负样本的胜、平、负。pairs 为 pos 乘 neg，auc 为胜加一半同分后除以 pairs。单类字段不进入此表。
- auc.csv 每行对应层、分数、范围。n、dialogs、pos 含所有可用机会，阴性为 n 减 pos。comparable、c_dialogs、c_pos、c_neg 只计有效字段。fields 和 domains 为有效字段、领域数。胜平负为各字段累加，weighted 按总对数算。macro 在领域内先平均各字段 AUC，再平均有效领域。pooled_ 在该范围混合所有可用机会，允许跨字段比较。所有排序对均相关，不是独立重复。
- checks.json 为本地检查计数。public_audit.json 为公开复算的关键结果与精确分数。lock.json 记录冻结版本与一次评分工程修复。FILES.csv 每行一个交付文件的相对路径、字节数、SHA-256 和 CSV 数据行数，其他类型行数记 NA。按 Git 原字节核对，检出文本换行规整为 LF。清单自身和三个根导航文件另由远端逐字节回读校验。
