# pre001 离线复算

## 只核对公开数据

在仓库根目录使用 Python 标准库执行下列命令。期望得到 924 项比较、0 项差异。[cross.py](cross.py) 不导入主汇总模块，按条件直接累加各行权重。

```powershell
python -I -S -B tools/pre001/cross.py reports/pre001
```

[联合频数表](../../reports/pre001/pair_counts.csv) 一行是一种标志组合。count 是题数。A 和 B 分别为普通与约束贪心，F 为按 A 合规性回退，P 为唯一可行名字替换。parsed 为成功提取，V 为完整合规，T 为名称正确，S 为严格成功。D 比较去除首尾空白后的原文。E 对应作者的结构可恢复子集。F_B 表示选 B，P_try 表示进行了候选枚举，rename 表示实际改名。PB 四列仅在共同救回内比较类型敏感对象、保留键序的对象、可构造时的名称替换文本及常规 S 标志。该交集为空，公开时均遮蔽为 NA。

[汇总](../../reports/pre001/summary.csv) 每组各有 all、valid、invalid 三行。后两行按 A 的 V 分层。S、V、T 后两位依次为 A/B 的 0 或 1。R 和 H 是 S01 和 S10，G 是当前行净差，net_rate 除以当前行 N，contribution 除以全组 N。G_valid 和 G_invalid 为组级值，在三行重复展示，禁止相加重复行。F_minus_B 以当前行计算。extra_generations 为假设串行回退的额外次数。空分母 NA，保留完整浮点精度。

errors 下的交集仅统计 A 错题。coverage 以当前范围的 R 作分母，joint_share 以当前范围的错误题作分母。sub_ 限定 A 已解析、不合规且名称错误。both_PB 各列数共同救回内的相同数，_na 表示该交集内无法比较的数量。P_try、rename、unchanged、renamed_success 和 renamed_fail 按行分母统计，unchanged_error 仅在 A 错题统计。R_P、H_P 为 A→P 严格翻转。

## 从原始存档独立复算

适用于 Windows x64、CPython 3.14。先在受保护且忽略的个人目录准备[固定清单](../../reports/pre001/manifest.json)列明的十个文件，位于 inputs 下并保留相对路径。预备 [requirements.txt](requirements.txt) 指定的官方 wheel 到 wheels 目录。命令示例沿用项目的本机目录约定。限制进程亲和性为两核，确保剩余空间与资源符合授权。不得运行下载的 notebook。

```powershell
$L = "local/private/reports/pre001"
$P = "tools/pre001"
[Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity = [IntPtr]3
python -I -B -m pip install --no-index --no-cache-dir --no-compile --find-links "$L/wheels" --require-hashes -r "$P/requirements.txt" --target "$L/deps"
python -I -S -B -X utf8 "$P/test_rules.py" $L -v
```

依赖已就绪时，完整离线复算只需以下一条命令。输出子目录必须全新，程序拒绝覆盖旧结果。仅在获得复算授权后运行。

```powershell
python -I -S -B -X utf8 tools/pre001/audit.py local/private/reports/pre001 independent-01 reports/pre001/protocol.json
```

[主入口](audit.py)先检查冻结实现字节、隔离依赖和十份输入，调用[配对及选择](pairs.py)、[独立评分](score.py)、[主汇总](aggregate.py)和[第二路径](cross.py)。本地 decisions.jsonl 先写入并关闭，再读回评分。逐题诊断只写私有目录。P 没有模型原文，诊断性名称替换在选择和判分后才执行，不修复错误。缺字段、配对冲突或核验失败应检查本地记录，禁止以作者值填补。

[事后原文回查](review.py)和[脱敏导出](release.py)独立于事前锁。前者接收私有运行目录，后者接收该目录和新的受保护暂存目录。发布前仍需逐文件审查，不能直接上传私有运行目录。
