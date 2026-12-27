# 005 数据字典与复算范围

## 单位和配对

一个样本是一段符合条件的单服务训练对话，仅取首次系统调用之前的前缀。每题所有条件在本地用同一可见内容摘要配对。公开表无个体键。每题只有一个状态投影，解码臂、集合及同题重复路径均不增加样本量。每个服务固定两键 A 和 B，顺序见 [select_data.py](../../tools/005/select_data.py)。服务名首个下划线之前为领域。酒店三服务属同一领域。所有错误数越小越好，正确数越大越好，G 允许负数。

- sources.csv 每行一个官方文件，path 为上游相对路径，bytes、git_blob、sha256 分别为大小、Git 对象和字节摘要。
- funnel.csv 每个指定服务一行，contains 为任何包含该服务的对话数，跨行可能重叠。scope 限唯一服务。first、unique_call、method、user、active 依次累计要求首个非空系统调用、同轮唯一、服务和方法正确、紧前用户轮、唯一对应 frame 与意图匹配。not_list、empty、multi、nonstring、ambiguous、dontcare、unmapped 为首个状态异常。call_missing、call_extra、call_diff 为有状态无调用、非默认新增、值不一致。按 A 后 B 检查，状态先于调用，比对 trim 加 casefold 后还原原枚举。consistent 为保留数，duplicate 和 duplicate_conflict 为去除数。pool 为精确去重合格数，selected 为按摘要前 16。filled_raw、filled_pool、filled_sel 分别为三个阶段的默认补入题数。pool_ 和 sel_ 后缀 empty、A、B、AB 是四种目标键型计数。
- summary.csv 每行对应一个分层和一种预测。stratum 的 all、s_、d_、drop_、no_default、L4_1、L4_0 分别为全体、指定服务、指定领域、删除指定领域、无默认补入、词面键预测正确或错误。shape_empty 和 shape_A 分别为空、仅 A。双键只有两题，发布时将其与仅 B 合成 shape_B_present。完整四种成绩与可关联明细留在本机。分层互有重叠，不跨分层相加。
- n 为题数，correct、keys、same_wrong 分别为完整正确、键集合正确、键对值错，均除以 n。requested、absent 为状态已给和未给的字段机会，miss、extra 分别除以前两者。supplied 是要求且确实填出的机会，wrong 是其中值错误数。empty、nonempty 为目标空、非空题数，false_empty 和 nonempty_ok 分别为对应的误填和完全正确数。
- averages.csv 按 level、arm、metric 取率，all 是微平均，s_ 和 d_ 是先在各服务或领域内以该指标分母取率再等权平均。units 为有效单位数，零分母跳过，全缺为 NA。所有可复算整数保留原值，浮点不预先取整。
- lexical.csv 为键预测成绩，mentions.csv 每行一个规则与两方命中组合。user、system 为 0 或 1，given 为有状态值的机会数。用户和系统各自逐轮匹配，只有用户命中用于预测。L0 按小写的英文或数字词完整匹配，L4 另允许英文短词长度至少 4 的完整前缀。不得跨轮拼接。
- pairs.csv 为全体两策略的完整对象配对。a、b 分别为左右侧，both、left、right、neither 为双对、只左对、只右对、双错。reach.csv 是显示序的嵌套题数，lost 为首次失去正确补全，live 为同一字节前缀下并集可补全，success 再要求实际并集成功，shared 再要求其共享该 token 前缀。已验证所有单字节都可编码。

## 策略和开销

P 包含固定意图 R，六个固定位按 RAB、RBA、ARB、ABR、BRA、BAR 排列。Q 不含 R，按 AB、BA 排列。两组均允许省略，U 取组内严格并集。N 的两键必须写出，可为 JSON null。I 合并两个独立单键结果。已验证 R 后去除，N 和 I 移除 null，字符串 False 保留。E 为空。V 按 P 六条完整归一对象投票，平局优先并列中的 P-U，再按固定臂序。P-L0、P-L4、Q-L0、Q-L4 是相应 U 的词面过滤。D 将 L4 的空、A、B、AB 映射至 P 的 ABR、RBA、RAB、U。Dn 以 N-AB 非空键替换 L4。P-N 用 N-AB 非空键过滤 P-U。

cost.csv 每行一个独立策略，n 为题数，calls 为直接解码次数，input_tokens 与 generated 为实测输入与生成长度总和，后者含 EOS。IA-A 和 IB-B 为 I 的两个组成调用。E 不用模型，D 仅一次，I、Dn 和 P-N 各两次。V 用六次，平票所需的 U 离线导出。总开销不能当单个策略的实测延迟。

## 判据

static.csv 每行一个范围、指标、组、服务、非空掩码的正确数，首臂最低位，P 为 1 至 63，Q 为 1 至 3。diagnostics.csv 另按 swap 列区分主表 0 与交换基准 1。scope 取 all 或 no_default。metric 为 correct 或 keys。mask 是达到最高正确数的最小掩码，ties 为并列集合数。always、never、mixed 为各固定臂全对、全错、不一致。

C 包含 E、P-U、Q-U、P-RAB、Q-AB、V、四个词面过滤、D、Dn、N-AB、N-BA、I 和 P-N。交换只替换 Q-AB 为 Q-BA。coverage.csv 在各服务内按所有 C 都错 c0 或至少一项正确 c1，与固定臂 none、mixed、all 交叉。O 为 mixed 加 all，F 为最大集合数，H 为 O−F，B 是 C 的最大正确数，G 为 O−max(F,B)。W 等于 c0 的 mixed 加 all。reverse 为 c1_none，both 为 c1 的 mixed 加 all，neither 为 c0_none。先按服务计算，再按领域带符号相加。公开复算无需个体键。完整轨迹和打分只在受保护环境复核。
