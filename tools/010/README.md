# 010　复核入口

在完整的同一提交根目录用 Python 标准库运行，保留断言。第一条仅需本轮公开文件。第二条还复用 005 至 009 的已发布函数，使用临时合成文件，禁止读取真实答案。

```sh
python -ISB -X utf8 tools/010/verify_public.py
python -ISB -X utf8 tools/010/test_rules.py
```

将第一条输出与 [public_audit.json](../../reports/010/public_audit.json) 做 JSON 相等比较。它从服务和对话分组计数核对主表、交叉矩阵、直接配对、效应、知情上限、排序、重采样直方图和判据，同时查文件清单。仅凭公开表无法重建具体对话、最优切点搜索、真实配对索引、每折校正值和历史模型分数。

## 本地私有流程

以下程序只供具备原封存的本地审核。PC010 指向隔离目录，原件、时钟、清单、空白沙箱和输出目录须预置。每步独立进程，排除用户包，禁写字节码。历史启动器不参与。不要在已完成的目录内重跑。

1. evidence.py audit 与 freeze 核验源、清单、工件，生成库存和冻结。oldfit.py 遍历两个实际合法集并调用 007 的 choose。evidence.py stage 在旧切点封存后按文件摘要复制无标签输入。
2. blind.py 依次接收批号、forward 或 reverse、尝试号 1。每批两次，009 逐题重放已有轨迹，007 读取 008 的无标签投影。输入目录与金标目录分离。diagnostic.py seal 1 必须同时检查两批的两次逐字节相等和实际读取日志。
3. diagnostic.py score 才按批核对答案文件摘要并评分，调用 counts.py。crosscheck.py 为评分后的独立私有复核，trace_audit.py 用已有词表单独核对 005 原始输入历史摘要。后者只在已知摘要完全匹配的这批输入上成立，不作为通用分词器。两个核验器和 verify_public.py 在主分析冻结后加入，不参与预测与判据选择。原六个冻结文件保持未变。
4. 具体时间与输入见 [lock.json](../../reports/010/lock.json)，审计范围见 [SOURCE.md](../../reports/010/SOURCE.md)。
