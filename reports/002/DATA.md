# 002 公开数据字典

UTF-8 CSV 首行为字段名。0 是已查无事件或零计数。NA 为不适用或未测，WITHHELD 为隐去关联。blocked 为资源受阻，unresolved 为无法判读。仅统计开发集。一个工具在不同题中的位置、同一字节的多条分词及两种格式都不额外增加独立题数。

## 配对和分层

- [pairs](pairs.csv) 一题一格式，键 sample、layout。sample 和 family 是仅用于 002 的随机键。space 为主格式，compact 为敏感性。layer 标记原始层，pooled 表示断开稀有层关联。B_name_multi 与 S_name_multi 为至少一条名称内多工具首出边的存在性。C/S/B_structure 是输入、路径或匹配器检查状态。status 与 reason 是评分状态和受阻原因。各臂 greedy、首出率 epsilon、单工具与多工具首出质量 singleton 和 multi、名称内多工具首出质量 M、S_exact_error 及 TV 上下界均未实测。BU、BS、Bsum、Bmean 分别为 B 对均分、S、全名总分、长度归一化基线的距离，lo 和 hi 为区间端点。
- [families](families.csv) 每匿名族一行，n 为原有效题数，cohort 区分 giant 和 rest，scored 是已评分题数。T_sum_lo/hi 为族内 T 端点和，K_low_hit/high_hit 为族内至少一题跨阈值的标志。未测时分子和命中标志为 NA。
- [summary](summary.csv) 每 group 和 layout 一行。questions、families 为题数和独立族数。checked 为短串掩码历史数，canonical、augmented 为 C、S 路径数。B/S_multi_name_questions 是有名称内多工具出口的题数，B/S_exits 是首出边数。scored、missing 是模型实测与缺失题数。greedy_switches 与各概率指标未测，decision 仅在主格式 rest 行给出。G_lo/hi、K_low/high 见[报告](REPORT.md)。
- [groups](supplement/groups.csv) 每个切面一行，n、families、context 为题数、族数和模板输入 token 总和。all 为全部，giant/rest、shared/added/none、n2/n3/n4 各为一套互斥题分层，分别按最大族、001 规范共享或仅增广或未命中、候选数划分。每套按题加和一次。不同层可涉及同一族，不得直接累加族数。
- 新匿名题键与族键仅关联必要表。去标识后的题级公开组合至少两例，单题族不与 001 的层和候选精确特征全联接。实际工具槽、稀有反例、精确输入长度和路径成本只提供分组或边际，频数行无隐含顺序。联合表的小计数没有题键。无法仅凭公开版还原逐题提示、完整分支或与 001 的对应关系。无方式能保证抵抗任意外部辅助数据。

## supplement 内的证据

| 表 | 行键与字段含义 |
| --- | --- |
| masks.csv | group 与 layout。short 为短串，extended 为主格式边界测试。byte_states 为按题去重字节状态总数，paired 为其中有两条代表历史者，histories 为去重的完整 token 历史数，含 C/S 前缀与代表历史，C_prefixes 为 C 前缀数。checked 为位图分母，terminal 为终止检查分母。cross_input 与 retokenized 为规范串与输入连编时的跨界数及分词变化数。reject、stop_error、different_masks 分别为不接受、终止异常、位图有差异的历史数。extra/missing 按 ordinary、added、special、hole、padding、eos 六个互斥类别计 ID 次数，EOS 优先。extended 无短串分词统计。 |
| boundary.csv | group 与 arm。n 为题数，visited 为任一侧仍有竞争时的共同历史或字节状态数，changed 为至少一处合法集或可达集改变的题数。cross 分别计 C 路径与 B 字节边跨原短串末端的次数。 |
| eligible.csv | group 和两格式中 B/S 的四个布尔值组成行键，n 为联合题数。一票一题。 |
| exit_edges.csv | group、layout、target、kind、multi、C_fixed、target_fixed 联合频数。edges 计整棵 C 首次离开边。shell、name、tail、boundary 依次为名称前、引号内名称、名称后及跨界。multi 指出口后仍有多工具。fixed 指父节点已唯一。稀疏表未出现组合为零条边。 |
| exit_hist.csv | layout、target、metric、value 联合题频数 n。total、multi、M 分别计题内全部、多工具、名称内多工具首出边数量。每个条件的 n 合计 161，Σ value × n 给边总数。此处 M 是计数，无概率。 |
| stages.csv | layout 与预算档 budget，n 为计划题数，scored 与 missing 为有效和缺失，expanded 未测，reason 为失败来源。 |
| resources.csv | 每次受监测子任务的启动时间 start、job、合计峰值估计 peak、CPU 秒 cpu、运行期间最小可用字节 min_available、墙钟秒 wall 及退出码 exit。各次顺序运行，非整轮资源追踪。 |
| memory.csv | 每次模型加载前的物理字节核算。available 为当时可用，estimated 为 fp32、runtime、workspace 之和，reserve 为另留系统余量，deficit 为差额正部。weight_bytes 是文件大小。 |
| downloads.csv | 每次静态请求的 URL、相对保存名 path、北京时间、SHA-256、最终文件字节 size 和此次收到的响应体字节 received。仅提供元数据。 |

[FILES](FILES.csv) 为 002 包内各文件相对路径、字节、SHA-256 和 CSV 数据行数，不含自身与根目录交接索引。protocol、lock、manifest、controls、checks、audit_structure 和 supplement 下两个 audit JSON 分别提供设计、执行锁、交接清单、合成量、状态、私有结构复核、首出边复核和公开复核。
