# 001 代码入口

公开核对在仓库根目录使用 Python 标准库即可。实际验证环境为 Windows、Python 3.14.0，建议使用相同版本。保持 Git 原始 LF 换行，禁用 Python 优化模式。第一条命令输出 JSON，第二条只在临时副本注入错误。

```sh
python -I -S -B tools/001/verify_public.py
python -I -S -B tools/001/test_public.py
```

[公开复算](verify_public.py)只读随仓发布的 001 材料，检查清单、键、计数、分叉证明中的数值关系、簇频数、合成概率与成本。失败时以非零状态退出。`FILES.csv` 存在时同时核对[存档复算输出](../../reports/001/supplement/audit.json)。[故障测试](test_public.py)在隔离副本中省去清单校验，单独验证内容约束。

[补充导出程序](export_cached.py)仅作为审计代码保存。三个位置参数依次指向受保护运行目录、私有映射目录和独立空白交付目录。映射表只在本地产生。程序比对历史摘要，只投影已有开发缓存并生成公开版数值表，运行需要原始缓存。不可用公开版代替私有输入。交接文档和公开文件清单另行编制。

## 历史实现仅供阅读

[原始实现](original/src)按原运行目录的相对路径编写。`acquire` 取材，`split` 先分组再隔离，`codec/encode` 核对字节和路径，`finite` 为合成数学，`tree/structure` 为主遍历和分类，`verify` 为递归分区交叉验证，`summary` 为统计和原始簇抽样，`sensitivity` 为事后诊断，`recheck` 为原结果审计。[合成测试](original/tests/test_tree.py)使用虚构标记。[旧版复算](original/review/verify_review.py)依赖原始有序簇表，含重抽样步骤。以上历史程序本次均未执行，切勿在公开报告目录直接运行。

历史依赖、命令、取材快照和锁见[清单](../../reports/001/manifest.json)。首次代码锁覆盖的文件以 `code_lock` 为准。`checks.verified_code` 另含随后加入的核查及敏感性脚本。不要把后加代码当作预先冻结项。旧版复算代码仅有交接时文件摘要。原 `recheck` 读取的混合集族表和公开开发族表结构不同。
