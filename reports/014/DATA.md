# 014 表与复算口径

CSV 为 UTF-8。计数按整数，比例为 0 到 1，pp 为百分点，零分母记 NA，不用缺失补零。统计单位为一段的一个字段，整对表为原固定一对，按键列定位行。各层有重叠，不跨层重复相加。折外结果先逐段归并，未将五折当作独立重复。详细逻辑见 [计分](../../tools/014/score14.py) 和 [公开投影](../../tools/014/package14.py)。

## 维度

- scope 表示 all 总体、服务、领域、去餐馆 noRestaurants、去音乐 text、全用户精确集合非空 hit 或空 nohit、原状态 empty 空、explicit 显式默认、other 非默认、H0 两端、positive 正端、negative 负端。服务到方法与字段一一对应，见 [锁](lock.json)。单轮 single 和多轮 multi 另列。H0 的正负身份只作评测。
- mode 为 strict 严格或 equiv 默认等效。后者把指定默认同时从预测和状态映射为空。显式与非默认层始终按原状态分。n 为该行段数或对数。view 的 T、Uall、P、FULL 依次为最后用户、所有用户、紧前系统与末句、完整可见前缀。P 缺系统时等于 T。
- arm 表示 E 恒空、U 唯一精确、L 最近且结束最晚再取最长、L-T 末句 L、A-T 和 A-U 分别在各自 L 无精确命中时查固定别名。Mode 和 ModeH 为字段众数与再按有无历史分组的众数，空组回退，最高票并列省略。K 系列后缀为视图，U 表示 Uall。

## 主表、错误与胜负

|文件|行键与量的含义|
|---|---|
|fields.csv|service 或总体。complete 为完整对象数。empty、explicit、other 为三类原状态。strict、equiv 为相同路由和精确命中集合内组大小减最大同标签数之和。后缀 E、U、L 各列为相应正确数。|
|summary.csv|scope、mode、arm。correct、extra、missing、wrong 依次为正确、误填、漏填、错值，和为 n。empty 是该口径应空数，fp_rate 为 extra 除以 empty。explicit、other 后缀 ok 为各自正确数。accuracy 为 correct 除以 n。|
|macro.csv|mode、arm。domains 个领域分别算 accuracy 和 fp_rate 后等权平均，租车先合并服务。|
|turn_bounds.csv|轮次层、mode、arm。low、high 为正确段数的闭区间，单轮至少有音乐领域的正确数，最多再加单轮与音乐的分母差，多轮用全体互补。不是置信区间。|
|H0.csv|scope、mode、arm。positive 和 negative 为各端正确数，both、pos_only、neg_only、neither 为双对、仅正、仅负、双错。|
|paired.csv、pair_contrast.csv|scope、mode、方法 a 与 b。前表按段，后表按整对同时正确。both、left、right、neither 为双对、a 独赢、b 独赢、双错。net 为 left 减 right，pp 为 100 倍 net 除以 n。|
|recovery.csv|scope、arm 内仅取全 USER 无精确命中。严格非默认 required 中恢复 recovered，错值 wrong。应空 empty 中误填 fp。net 为 recovered 减 fp。显式默认 explicit 及其正确数 explicit_ok 另列。|

## 信息与支持

|文件|行键与量的含义|
|---|---|
|views.csv|scope。single、multi、previous 分别为单用户轮、多用户轮、有紧前系统。positive 指严格非空。sys_last、sys_early_only、sys_any 为真值在紧前、只在更早、任一系统轮精确出现。|
|collisions.csv|scope、mode、view、normal。0 原序列，1 逐句 casefold 后折叠空白。groups 为带路由的角色序列组数，repeat_groups 为重复组，covered 为其中段数，conflicts 为标签冲突组数，lower 为各组非众数数目之和。|
|aliases.csv|scope、view。exact、any_alias、overlap 为精确、别名、两者重合。eligible 为无精确，triggered 为其中命中别名，used 为实际输出。recovered、fp 为回退中非空命中和应空误填。conflict 计别名首位并列异值。|
|cues.csv|scope 内 H0 正端。T、earlier_only、system_only、residual 按末句 A-T 正确、更早用户别名、系统精确、其余依序互斥。T_alias、earlier_any、system_direct、system_alias 为各类独立真值命中。T_earlier、T_system、earlier_system、triple 为前三类判别条件交集。no_cue 排除所有别名及系统精确。U_not_T、T_not_U 为 A-U、A-T 各自独对。|
|system.csv|总体严格 K-FULL 对 K-U 的 side 独赢 left 或独输 right。signature 为末次或全部系统轮，按 013 切词并遮蔽数字。with_system 是有系统数，distinct、peak、repeated 为模板数、最大组量、重复组覆盖段数。|
|components.csv|size 段组件有 count 个，共 dialogs 段。组件由全用户模板与配对边的传递闭包给出。|
|folds.csv|fold 测试折。train、test、components 为训练段、测试段、测试组件。unsupported 为同字段训练缺对应类别的测试段，repeat 及 repeat_rate 为同字段末句逐字重合数与占比，fallback 为 ModeH 回退段数。|
|crossfold.csv|按折。required_classes 是测试侧不同字段类别组合数，absent_classes 为训练缺失数。raw、norm 为跨服务合并检查的测试末句跨折重合段数，分别取原句和大小写空白规范句。|
|neighbors.csv|折和视图。comparisons 为同字段比较总数，neighbors 为入选数之和，zero、none、short、expanded、tie 依次为空向量、无邻居、有但不足三、超过三、最高票并列的查询数。|
|z_totals.csv|仅还原 013 历史。scope、mode 原始或模板、kind 困难类型。groups 为分组数，two_sided 为正负均存在的组数，minimum 为逐组两端较小数之和，pairs 为实际配对数之和。生成见 control14.ztotals。|

## 证据

access.csv 按任务 name 给出 n_train、n_test 和输入、训练侧、测试侧、权重、输出、文件访问日志的整批摘要。runtime.csv 按 name、方向 way 记录 CPU 秒、墙钟秒、退出码。失败单列在 resources.json。checks.json 保留选择与封存时间、门槛、核验差异、修复摘要、私有与公开表规模。public_audit.json 是独立公开核算输出。FILES.csv 的 path、bytes、sha256、rows 为发布文件相对路径、字节、摘要、CSV 数据行数，非表记 NA，清单不含自身和根导航。未发布逐段键、规则命中内容、标签、邻居、权重、敏感小组与可识别互补项。
