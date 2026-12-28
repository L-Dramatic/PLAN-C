# 011　复核入口

从本次研究提交的仓库根目录执行。保留断言，使用标准库。第一条只需要本轮公共包，第二条还导入本仓库 005 至 010 中的纯 Python 工具。核验不需要访问真实对话、权重或网络。

```sh
python -ISB -X utf8 tools/011/verify_public.py
python -ISB -X utf8 tools/011/test_rules.py
```

第一条输出与 [public_audit.json](../../reports/011/public_audit.json) 按 JSON 对象比较，检查文件字节、样本漏斗、真实分母、主要配对、B 的错误流向、阈值嵌套、重采样直方图、变体净差与判据。第二条覆盖合成输入、分数和隔离探针。统计字段见[字典](../../reports/011/DATA.md)。

## 执行程序

私有过程需要已授权的本机材料、独立空白工作目录和项目级 PC011 位置，不能直接在公开包中运行。为避免重复实验，此处仅记录执行次序。

1. fixed 定义旧切点、服务和隔离。historical 的 verify、blind、seal、score 依次校验历史、封存比较并核对旧标签。source 先取 schema 与目录，select011 检查字段映射。
2. test_rules 后执行 pipeline freeze，然后才用 source 获取 dev。select011 机械取样，pipeline runlock 锁定无答案输入。旧脚本只按显式清单调用函数。上传列表由 runlock 限定，阈值不进入推理端。
3. run 是独立 Linux CPU 入口，复用 005 监控、引导、加载、协议和后端及 007 的字节选项函数。模型 Qwen/Qwen3-0.6B，修订和摘要见 [lock.json](../../reports/011/lock.json)。按计划逐条保存，重启前须验证旧断点及剩余预算。不得用此交接自动发起云操作。
4. 全部回传核验后 pipeline terminal 固定范围。blind011 在两次独立进程中正逆重放，pipeline seal 比较，再由 pipeline score 接入金标并运行 metrics。independent 复核对象、错误、配对、误删和判断。release011 输出匿名汇总，verify_public 独立核验。三项后加程序不进入冻结清单。

仅凭公开包不能重建逐题分词、身份、原始分数与受保护交叉项，不能再做逐题分组或完全还原重采样索引。冻结阈值、聚合成绩、主效应、误删、跨版本方向与区间可以复核。
