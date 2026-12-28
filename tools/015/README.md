# 015 复核入口

从本仓库根目录运行，使用标准库和断言。公开复算不依赖任何私有文件。合成测试另引用已冻结的 [014 规则](../014/predict14.py)。

```sh
python -ISB tools/015/test_rules.py
python -ISB tools/015/verify_public.py
```

核对输出与 [公开回执](../../reports/015/public_audit.json)。[字典](../../reports/015/DATA.md) 解释分母、合并和缺失。独立程序检查清单与代码摘要、执行时间顺序、两方向摘要、主表、配对及迁移守恒、无命中风险、组合区间、知情界与门槛。逐段输入、标签、学习表与删除集合留在受保护区，无法仅凭公开统计复现其身份与内容。

## 私有运行顺序

以下是已执行的记录，依赖当时的工作目录、PC015、原封存和截止，不是公开复算的前提。

1. common15.py 管理文件、进程计时和写一次约束。driver15.py 调用 audit15.prepare，验证原件、014 代码与输入输出链，恢复身份与配对，生成许可文件。test_rules 运行合成进程。freeze 后不更改程序。
2. run 经 worker15.py 分折拟合和预测。旧规则用位置参数调用。剔除时遍历该折全训练侧同路由记录，再用 014 原分类器完整重建。正序用点积，逆序用倒排，余弦及平方票保留 12 位，第三名并列全部纳入。两方向分别合并 J 后逐字节核对。
3. score15.py 产生主表、整对、风险、迁移、支持、剔除和残差。bounds15.py 调用独立阶段的 informed。independent15.py 从折成员、词元与票数重新构造检查，另算余弦、计分和上界。export15.py 按公开范围投影，verify_public.py 单独生成回执。没有从评分结果返回训练阶段的步骤。

## 补充一致性核对

以下只读检查在私有层完成，未改变封存结果。未删样本 K-U 的 343 个排名与训练权重完全一致，共 24,824 条同字段相似度。两个视图的规则输出、精确集合、别名集合均与旧封存相同。

```python
from common15 import *
data,pairs,outputs=assets()
edges=missing=0
for i in range(5):
    saved=rd(B/('knn_Uall_'+str(i)+'_forward.json'))
    live=rd(V/('U'+str(i)+'forward.json'))
    assert saved['weights']=={s:r['full'] for s,r in live['tables'].items()}
    for k,r in saved['results'].items():
        assert r==outputs[k]['U']['replay']
        edges+=len(r['rank'])
        missing+=int(data[k]['y'] not in {data[j]['y'] for j,x in r['rank']})
for v,q in [('U','Uall'),('T','T')]:
    rule=rd(B/('rule_'+q+'_None_forward.json'))['results']
    for k,r in rule.items():
        x=outputs[k][v]
        assert (x['A'],x['aliases'],x['exact'])==(r['A'],r['aliases'],r['M'])
print(dict(queries=len(data),edges=edges,missing=missing))
```
