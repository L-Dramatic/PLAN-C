# 004 复算字典

所有统计均为同一批合成输入的配对比较。每工具 14 题，八个匿名工具等权。总计 112 题，16 个工具与取值组，各组内有重复语义。六臂按 RAB、RBA、ARB、ABR、BRA、BAR 排列，索引从 0 开始。R 必填，A 和 B 可选。U 是六个字节语言去重并集。display 按原提示显示顺序，vote 是对象多数票，literal 按指令正文中完整单词首次匹配枚举值排序。票数并列优先 U，若 U 不在并列中，取最早固定臂。literal 忽略大小写，位置相同或未命中均按显示序。显示和 literal 需一次解码，vote 使用六次及并列所需的 U，U 可由六条轨迹离线导出。

- **summary.csv** 每行一个条件在一个工具或全体上的分子。n 是题数，correct 为完全正确，keys 为键集合正确，omit、extra 为至少漏一个、至少多一个，二者可重合。same_keys_wrong 为键相同但取值错误，required_wrong 为必填取值错误，均除以 n。missed、optional_wrong 为遗漏和已填但错误的要求项数，除以 requested。added 为误填项数，除以 unrequested。r_only_extra 除以 r_only。rescue、harm 分别是相对 U 的错转对、对转错。按工具等权时先各自取率再平均，本设计各工具分母相同。全体行不可与分工具行累加。
- **patterns.csv** 每行是一个工具内一类联合模式及其 count。exact、keys 是六位正确位图，左起第一个字符对应 RAB。priority 是从优到劣的六个索引。equal 每位指向相同完整路径的最早臂。均按字符串读，保留前导零。重复路径评分相同，优先级按列序稳定破平局。集合掩码 m 的预测取 priority 中最先出现且 m 包含该位的臂。无样本键或明文。聚合可含单例，仅描述本批全合成条件，未给出请求、取值组、指令序或轨迹关联。
- **static.csv** 每工具每指标一行，correct 与 keys 分开。m1 到 m63 是对应集合的正确题数，最低位是 RAB，m63 是 U。O 为逐题最佳正确数，F 为单工具统一集合最佳正确数，H 为差。mask 是最小最优掩码，ties 是最优集合数。always、never、mixed 指六个固定顺序全对、全错和有对有错。先按工具优化，再求和。六条路径、63 种集合均不增加样本数。
- **pairs.csv** 每条件每指令次序对一行，左侧为 pair 所列，右侧为其逆序。每种 16 对，all 合并为 48 对。equal 为对象一致，both、left、right、neither 为都对、只左对、只右对、都错。分母 n 为对数。
- **reach.csv** 每固定臂、显示顺序和六臂去重各一行。both、fixed_only、u_only、neither 对应与 U 的完全正确性列联。any 行固定侧成功指六臂全对，失败取任一失败。lost 指固定序首次失去正确补全，u_reachable 指同一已输出字节前缀下仍有正确 U 补全，also_u_correct 再要求实际 U 成功，shared_prefix_success 还要求实际 U 共享该 token 前缀。每列按题去重。标签在首个失去可达性的 token 上判定，可以重叠。skip 为已写入排在遗漏项后的键，extra 为触及多余键，wrong_value 为触及错误值，early 为已关闭且有遗漏，cross_key 为含字段间逗号或触及多个字段，other 为其余。live_ 前缀限同一次损失仍有 U 正确补全。标签描述轨迹，不推断意图。
- 缺分、遮罩冲突、路径冲突均停止受影响核查，不填零。以上均为整数计数，比例用原分数重建。无逐题原文、词表路径或原始打分时，无法独立重做模型推理、答案解析、投票或前缀判定，只能复算对应汇总关系。
