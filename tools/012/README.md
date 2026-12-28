# 012 复算入口

在已检出本研究提交的仓库根目录，用 Python 标准库运行。执行环境 Python 3.14.0，无需模型、网络或安装依赖。请保持断言开启。

```sh
python -ISB tools/012/test_rules.py
python -ISB tools/012/verify_public.py
```

第一条仅用合成数据和同一仓库既有纯 Python 函数。第二条只读公开包，标准输出应与 [public_audit.json](../../reports/012/public_audit.json) 的 JSON 一致。校验文件、全对及风险、候选交叉、三乘三排序、翻转、配对、重采样区间、折界、上界和判断条件。清单校验按 Git 的 LF 字节。要独立构造 10,000 组抽样索引对应的结果需有私有整题记录。

本机证据链保留在仓库外。base12 定义冻结常量、读写和时钟。control12 的 stage 检查旧证据及映射，freeze 创建锁。blind12 的 forward 与 reverse 隔离回放，control12 seal 封存。scoring12 单独打分，stats12 负责整题和成本，rank12 负责排序和合法集合。后加 independent 复算私有明细，release12 只导出合规汇总，verify_public 核对公开表。私有流程绑定原始父提交、本地许可材料、原时钟和独占写入，不适合在公开树直接重跑。预期核对表由封存后的数值与既定推导逐项比对，不参与评分。
