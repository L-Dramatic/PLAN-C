# 002-R1 独立核验

在仓库根目录运行 Python 3.12 或兼容版本，公开核验只依赖标准库。

```sh
python -I -S -B tools/002-R1/verify_public.py
python -I -S -B tools/002-R1/test_public.py
```

第一条从匿名配对和脱钩的 T 分组表起算，核对汇总、切换、扫描、控制状态和主判。结果对照 [public_audit.json](../../reports/002-R1/public_audit.json)。主聚合位于 records 和 export，验证器独立实现。第二条使用临时合成数据覆盖原数学例、超时、内存、坏锁、重复、掩码、非零分数和缺失。Linux 才运行进程树测试。

## 私有实现审查

下列程序用于代码审查和获准的隔离环境，不能用公开配对表替代开发输入。所有私有入口均以独立工作目录为基准。不要在仓库根目录运行。

1. 固定 [002 协议](../../reports/002/protocol.json) 为 evidence/protocol.json，使用绝对时钟 clock.json、三份 inputs 和隔离的 Python 3.12 环境。代码位于 src。首次环境准备在 watch.supervise 监控下执行 bootstrap 和 setup_cpu，校验 [Linux wheel](linux312.json)、依赖及权重。pip 只从本地已核验文件安装。Triton 和 hf-xet 是平台依赖，评分走 CPU，模型文件通过固定 HTTPS 修订直接校验。
2. watch 清理环境并监督 run。freeze、language、structure、exit_masks 和两项 audit 处理顺序、模板、掩码与后置边界。run 建 R1 独立锁并检查内存、模型及五档顺序。weights 分段加载，probe 负责真实轨迹与缓存，calculus 负责质量分解和区间，controls 与 synthetic 处理数学对照。
3. records 绑定锁、尝试号、顺序、题键、格式、档位、同格式父摘要。重连时全程复查连续前缀和已完成断点，损坏、缺口或不兼容锁均拒绝，不自动改写。每题单独原子落盘。中断后缺失值不进入主判。
4. 经认证 SSH 回传并逐文件校验后，本地使用 export.read_private 校验完整断点、补集子集界和 F、U 等数值。replay.audit 只在本机从已存输出重建 C/S、贪心、首出、基线、展开与 B/H 已结算量。export.project 和 breakdown.build 生成[匿名表](../../reports/002-R1/DATA.md)。本机身份管理、云实例控制、回传通道和私有重识别键不随科研代码发布。
