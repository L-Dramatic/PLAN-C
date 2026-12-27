# 007 聚合表字典

CSV 使用 UTF-8 和 LF。整数为实测计数，浮点保留 Python 回读精度，NA 代表零分母或不适用。单位为对话，题内字段、路径、服务内重采样及排序对均相关。私有配对使用同一可见前缀摘要，字段另按 schema 顺序 A、B。公开文件不含个体标识或可恢复路径。

## 输入与拟合

- sources.csv 每行一个原 005 上游文件，列出相对路径、字节、Git blob 及 SHA-256。funnel.csv 每服务一行，contains 为包含服务，scope 限严格单服务，first 至 active 依次要求存在首次系统调用、该轮只调用一次、方法和服务匹配、紧前用户轮、唯一匹配 frame 和意图。consistent 为通过状态投影、默认及调用参数核验。duplicate 和 duplicate_conflict 为精确重复和冲突剔除，pool 为最终池。old、source_old、fold_old、same_fold、cap、new 分别为旧题、额外同源、折叠同旧、扫描时折叠重复、服务已满、入选。先按原摘要复现旧题，再按加盐摘要及原摘要打破并列，每服务 32 题，最后按原摘要升序。折叠仅将各轮话语 casefold 后规范空白。
- thresholds.csv 每分数一行。unique 为旧非空不同分数数，candidates 为全部切点数，ties 为最低错误并列数。切点用相邻中点，舍入至右端时改左端，另加最大值和全留哨兵（最小值正时 0，否则 −1）。先最小化 errors，再最少 fp，再取较大值。threshold 和 hex 为同一浮点的两种表示。old.csv 每臂一行，n 和 correct 按旧对话，tp、fp、fn、tn 按 106 个非空字段的正确保留、误保留、误删除、正确删除。frequency.csv 每个旧服务字段一行，去掉键名和服务并重新排序。positive、negative 为旧非空中有无状态数，keep 为严格多数，平局或无候选删除。

## 新题对象

- I 是 IA 和 IB 两次独立单字段结果。N-BA 显示 A、B 而输出 B、A。移除真正的 null，字符串 False 保留。E 永远为空。L4 仅用用户历史的键名或枚举连续英文词与数字，允许英文完整短词至少四个字母的前缀匹配，数字精确相等。frequency 依旧字段多数。X. 表示在冒号和空格之后强制边界，其余设置相同。
- g 为两类仍可达且下一实际 token 首次排除一类的历史处合法首两名原始分差。b 取整条路径所有至少两选项步骤的最小分差。m 为该决策步可达字符串与可达 null 的候选最大值之差。signed 为生成字符串取正 g，生成 null 取负 g。保留非空值要求严格大于阈值，m 使用 g 的阈值，X. 不另拟合。所有过滤只删键。
- summary.csv 每范围和臂一行。all 为全体，empty、nonempty 按真状态分，s_ 为服务，d_ 为领域，drop_ 删除相应领域。酒店三服务同一领域。n 为对话数。correct、keys、same_wrong 是完整正确、键集合正确、键对值错数，分母为 n。false_empty 是空目标误填，分母 empty。nonempty_ok 分母 nonempty。extra 多填分母 absent，missing 漏填分母 requested，wrong 错值分母 supplied（要求且填出）。带 _rate 的列为对应比率。oracle.csv 同义，评分后单独用真键过滤，不补键。
- deletion.csv 每范围和臂一行，removed_extra、removed_ok、removed_wrong 分别是删除的多填、原正确值和原错值，kept_extra、kept_wrong 是保留的多填和错值。均按字段计。paired.csv 每范围和有序臂对一行，both、left、right、neither 为双对、只 a、只 b、双错。equal 为对象相同，net 为只 a 减只 b，pp 为净差除 n 再乘 100。macro.csv 按领域先求率再等权。a 为 metric 时 b 指策略，否则为 a 对 b。domains 为有效领域数，rate 为相应 metric 等权率。
- bootstrap.csv 仅列 g 对指定 b 列策略。固定旧阈值。Random(7) 每次按服务升序、服务内原摘要升序，各以 randrange(32) 抽 32 段完整对话，四对共用索引。reps 为重复数，low、high 为净差排序第 250、9750 项，_pp 为百分点。bootstrap_hist.csv 的 net、reps 是各净差及其频数。原序列和关联键留在本机。

## 字段与成本

- auc.csv 每条件、层、目标、分数一行。all 为全部机会，value 为 I 输出字符串，miss 在 value 内限定该字段 L4 未命中。present 为有状态，correct 还要求值对。n、dialogs、pos、neg 为机会、不同对话、正与负。c_ 仅指同时有两类的有效服务字段。fields、domains 为有效字段和领域数。win、tie、loss 和 pairs 为字段内正负比分数的胜平负与合计。每场同分计半胜。macro 按字段再按领域等权，weighted 按字段内总对数，pooled_ 跨字段混合。field_auc.csv 每有效字段一行，仅保留领域，不按行号连接。重复行仍各算一个字段。
- boundary.csv 每条件一行，positive 是预测非空，cross 是决定 token 跨过边界，overlap 是两侧候选有交，shared 指对侧最佳可走两侧，tie、m_tie 分别为 g 或 m 等于零。equal_m_g、equal_b_g 限非空，equal_signed 为全体 m 等于 signed，unresolved 未决，decision_g_ 后缀为实际过滤决定与 g 不同的次数。positions.csv 是首个集合变化 first、赢家分歧 split、决策历史 token 步 step 和字节偏移 byte 的频数，均零起算。
- changes.csv 统计共同历史次数、集合不同次数、集合或赢家发生过变化的字段数及五种候选变化。flips.csv 每分数和范围一行，same_value 限两侧均非空且同值。both、left、right、neither 是两边保留、仅原、仅干预、均未保留。orig 和 forced 的 extra、ok、wrong 分别为两条件删除的多填、正确和错值数。
- calls.csv 每臂列名义部署调用、L4 判空可跳过数和所需数。compute.csv 汇总共用推理，prompts 和 prompt_tokens 按题内三提示，paths、nominal_input、generated 按五条独立路径，生成含 EOS。forward、tokens 是实际常规前向次数与送入 token 数，shared_steps 为重用完全相同历史步数。cold_paths、cold_tokens、cold_positions 是完整无缓存核验，near_calls 和 near_tokens 为近同分核验。seconds、IA、IB、N 是总题内和三组累计秒数，peak_kib 是模型进程峰值。不能把共享耗时作为单臂延迟。
- checks.json、lock.json 和 public_audit.json 分别记录核验、版本锁与公开复算。FILES.csv 提供相对路径、字节数、SHA-256 与 CSV 数据行数，非 CSV 为 NA。按 Git 原字节核对，工作树 CRLF 规整为 LF。清单自身与根导航另由发布回读核验。
