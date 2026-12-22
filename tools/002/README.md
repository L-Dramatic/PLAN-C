# 002 复核入口

在仓库根目录运行以下两条标准库命令，无需权重或第三方包。

```sh
python -I -S -B tools/002/verify_public.py
python -I -S -B tools/002/test_public.py
```

第一条核查 002 清单、匿名题与格式配对、族分母、三个分层切面、首出频数、历史数、合成概率、资源和缺失判读。第二条在临时副本中注入 12 类错误，并用虚构族分布测试判读函数。无法重现私有输入上的接受轨迹或检查缺失的模型分数。

## 实现记录

其余代码仅供审计，需要独立私有运行目录。不可用公开表代替缓存。请勿在仓库根目录运行历史取材、导出或研究脚本。

- freeze 固定开发顺序与协议，fetch、deps 和 weight 取静态文件。环境及哈希见 [lock](../../reports/002/lock.json)。
- language、structure 实施模板、字节参考、XGrammar、边界核对。exit_masks 枚举 C 首出边。audit_structure、audit_exits 从缓存独立复查。projection 按受阻状态拆出安全频数。
- calculus 实现概率和区间，synthetic 与 controls 检查合成算例。probe、weights、run 为真实评分实现，watch 负责进程监测。本次仅执行到 run 的加载前守卫。其后代码未在权重上验证。代码存在不代表取得对应实测结果。
- 主要历史入口为 `python -B tools/002/watch.py`，依次传入 structure、synthetic、controls、audit_structure、exit_masks。固化锁后 run 返回 3 表示内存不足。公开复算不触发上述入口。
