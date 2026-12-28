# 015 复算字典

CSV 均为 UTF-8。n 为行内样本量，主表一段一个字段，H0 按整对。scope 的 all、服务名、领域名、noRestaurants、text、hit、nohit、explicit 分别表示全体、各原服务、三领域、去餐馆、去音乐、全 USER 精确集合非空或空、原显式默认。层彼此重叠。两租车服务先合并再作领域等权。按原段拼接所有折外结果，不平均五折。缺分母的率记 NA。计数是整数，率在 0 到 1，pp 为百分点。

arm 及左右方法 a、b 的名称见 [报告](REPORT.md) 和 [规则](TASK.md)。view 取 T 或 U。mode 为 strict 原状态、equiv 双侧折叠具体默认。状态层始终按原始严格标签。主表等效时的填空混淆、写出和误差按折叠后计算。

## 评分与判据

|表|行键、分母与计算|
|---|---|
|summary.csv|scope、mode、arm。correct、extra、missing、wrong 依次为完全正确、误填、漏填、错值。tp、tn、fp、fn 仅判是否填写，tp 含错值。writes 为 tp 加 fp，filled_ok 为 tp 减 wrong。accuracy 为 correct/n，presence 为 (tp+tn)/n，precision 为 filled_ok/writes，recall 为 filled_ok/(tp+fn)，fp_rate 为 fp/(tn+fp)。explicit、other 是显式默认和非默认分母，后缀 ok 为各自正确数。loss 后数字为错值代价，另加误填和漏填数。|
|macro.csv|mode、arm。domains 个领域内各算五项比例后等权，任何一域分母为零则该指标 NA。|
|H0.csv|scope、mode、arm。positive、negative 为各端正确对数，both、pos_only、neg_only、neither 为两端均对、只正、只负、双错。|
|paired.csv、pair_contrast.csv|scope、mode、a、b。前者按段，后者以两端同时正确为成功。both、left、right、neither 是双成功、左独赢、右独赢、双失败。net 为 left 减 right，pp 为 100 倍 net/n。|
|legacy.csv|严格 K-U 左、A-U 右。unit 为全段 dialog、正端 positive、整对 pair，计数同上。|
|recovery.csv|scope、arm 内只用无精确命中段。required、empty、explicit 分别为非默认、空、显式默认，三者和为 n。T、wrong、missing 为非默认恢复、错值、漏填。FP 为原空位误填，net 为 T 减 FP。explicit_ok 另列。|
|transition.csv、repairs.csv|scope、arm。列名前半为原 A-U 状态，后半为新状态。前表所有段，后表仅 H0 正端。均为严格计数。wrong_correct 和 missing_correct 对应原错值及漏填的恢复。|
|cross.csv|scope 内 H0 正端，前后状态分别为 A-U、K-U 的严格结果。|
|replacement.csv|scope 内无命中段，按 J 变体分行。trigger 包括同值，changed 为值有变化，gain、lost 为相对 A-U 改对与改错，lost_explicit、lost_positive 为损失的显式默认和非默认。|

## 机制核查

|表|含义|
|---|---|
|support.csv|按 view。重映射入口 eligible 按支持分 zero、one、two_plus，majority 为有效严格多数。changed 为替换，fixed、harmed、wrong_again 为改对、改错、错换错。新增入口 queries，matched 为找到合格短语，added 为实际新增，分 correct、fp、wrong。explicit 为正确中的显式默认。|
|locations.csv|G-U 新出值按所有最高优先级短语的出现轮次归类。last_only、early_only、both 分别是仅末句、仅早轮和兼有。|
|stress.csv|J-excl 的 queries 个查询。train、removed 按查询累计训练组合和剔除组合，changed_set 为集合改变查询数。unsupported、lost_class 是原缺真类与新增缺真类，empty_train、no_neighbors、ties 为空训练、无邻居和最高票并列。original、excluded 为 J、J-excl 对 A-U 的逐段独赢，retained 为交集。pair_wins、pair_kept 为 J 的整对独赢及保留。|
|oracle.csv|全体与 H0 分别计算。candidate、equiv 是候选集合严格、等效上限。presence 是固定填空任取值的严格上限。keys 为胜出短语路由键数，conflicts 为含不同标签的键数，covered 为可改段数。fixed 为不可改处正确数，best 为逐键最高非空票数之和，mapping 为以上两者之和。union 为逐段择优。H0 负端 A 恒空且正确，按正端算整对可达数。|
|union.csv|pair_best 为 A-U 和 K-U 整对择优上限，missed 为两者均错正端，R、G 为其中 R-U 和 G-U 分别救回数。|
|residual.csv|按 scope 计所有实测 U 方法均未对的正端 unrecovered，方法间求共同失败，不能当成合并方法。|

## 审计

access.csv 按 job 视图及折和 way 方向列 train、test 段数，source、training、queries、learned、output、access 为整份许可输入、训练、测试、训练表、输出和访问日志的摘要。runtime.csv 按 name 与 attempt 记录结束时间 at、退出码 exit、cpu 和 wall 秒。resources.json 为导出时快照。lock.json 为正式冻结。checks.json 包括封存、评分、独立核验、私有及公开表规模。public_audit.json 列出门槛与复算结果，scores 顺序为严格、等效、整对。gain 顺序为严格净段、整对净对、等效净段、去餐馆严格净段。FILES.csv 记录路径、字节、SHA-256 和 CSV 数据行数，不含清单自身与根导航。
