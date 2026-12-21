# PLAN-C 本机归档

仅供研究者授权的 Windows 设备。依赖桌面端、Python 3.12+ 标准库、Git for Windows、Git Credential Manager 和用户级计划任务。无额外 Python 包。工具安装到本机用户专属目录，后续 Git 更新不会自动替换运行副本。

## 机制

1. [采集和脱敏](visible.py) 只以只读方式查询桌面状态库中的本项目主线程路径元数据。核对真实目录、来源、线程标识、回合上下文和起点。首线程使用字节偏移跳过旧内容。仅检查 task_started 至 task_complete、turn_aborted 或 task_failed 的可见消息。
2. [本地队列](archive.py) 在用户登录时启动，每约 2 秒核对记录变化，启动补查。独立项目钩子 SessionStart、Stop、Interrupt 仅写唤醒标志，不传正文、不决定授权、不延续对话。按[官方 Hooks 说明](https://developers.openai.com/codex/hooks)在桌面设置的 Hooks 页复核项目路径和命令，仅信任确认过的定义。未受信钩子不会执行，登录任务可独立观察落盘结束事件。
3. [隔离交付](delivery.py) 核对本地根、配置、分支、GitHub 登录身份、仓库 ID、属主与公开状态。只从远端 main 建立临时裸仓库，不检出代码。校验初始化祖先、文件名、内容、索引、差异和单提交历史，仅普通推送单一分支。推送后重新获取远端核对可达性和字节内容。用户主工作区不会自动合并交流提交，后续工程发布前先获取远端并核对差异，保留已有修改。
4. 本地队列只有状态、去重键、摘要与回执，原文仍由本机 Codex 保管。状态不明时先核对远端同名文件。网络错误按 10、20、40、80、160、320 秒退避，仍失败转待处理。授权、内容、分支和身份冲突直接停发对应记录。禁止强推。

## 安装和验收

先运行 `python -I -S -B -X utf8 tools/test_archive.py -v`。只用临时 Git 目录和虚构回合。确认本机当前用户、仓库身份和 main，审查脚本，先完成初始化推送并回读。确认没有同名任务、旧状态或项目钩子后，由本机执行者准备三个仅本地变量。Base 为已回读的初始化完整 SHA，Session 为已核验的桌面主线程标识，Since 为获准起点的 task_started 原始 UTC 时间戳。禁止按猜测回填起点或导入旧队列。

```powershell
./tools/manage.ps1 install -Base $Base -Session $Session -Since $Since
./tools/manage.ps1 status
```

安装在本机 LocalAppData 下独立目录 PlanC-1506269539，ACL 限当前用户和 SYSTEM，计划任务 PLAN-C-ChatSync-1506269539 以当前交互用户有限权限运行。脚本与本机绑定、队列和 .codex/hooks.json 不提交。确认 Running、近期心跳、pending，再在回合结束后核对 verified、完整提交和远端索引。手动推送不能充当自动化验收。

## 控制和恢复

```powershell
./tools/manage.ps1 status
./tools/manage.ps1 pause
# 仅在人工问题已修复且需要重置失败记录时，用 status 中对应的本地键
./tools/manage.ps1 retry -Key $Key
./tools/manage.ps1 resume
# 永久停用时单独执行
./tools/manage.ps1 uninstall
```

暂停写入停止标志、停止并禁用计划任务。撤权时立即暂停并核查在途状态。卸载注销本项目任务，仅移除摘要一致的本项目钩子，保留受保护的本地记录。private 不外发，held 先查看原因，review 和 identifier 需要人工复核，不可用重试绕过。断网恢复后核对队列。客户端升级后若心跳报错或长期 pending，先检查事件格式、存储路径和认证，禁止扩大采集范围。
