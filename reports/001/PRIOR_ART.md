# 001 原文与实现核验

2026-12-22，北京时间。核对十篇指定论文原文、两篇补充原文、作者公开仓库可获得的实现片段。下列页码按 PDF 文件顺序。核验限于阅读，没有运行第三方代码、复现作者结果或测试真实服务。成本均为算法所需操作或论文描述，不是本机计时。固定文件摘要见 manifest.json。

## 同一动作与既有评分

1. [Surface Form Competition](https://aclanthology.org/2021.emnlp-main.564/)，第 3–5 页、式 1–2 及域条件评分。动作是多选假设字符串。普通全串分数为各 token 条件对数概率之和，AVG 除以长度，域条件 PMI 从条件对数概率减去域提示下同一假设的对数概率。增加基准上下文，冻结模型，需逐候选计分并计算域基线。指标为选择准确率。跨 token 乘积与多表面路径求和是两个操作。[作者实现](https://github.com/peterwestuw/surface-form-competition/blob/ffc22c6352f41ae1519c370564c9f4cb993fed75/utils.py#L378-L414)以域交叉熵减条件交叉熵。
2. [One Task, Many Interfaces](https://arxiv.org/abs/2610.20576)，第 6–7 页式 1–3、附录 A 第 16 页。工具或不调用为动作。开头序列 o，名称 nₐ，按 p(o)·p(nₐ|o)/Σᵦp(nᵦ|o) 求工具质量，不调用为 1−p(o)，多 token 名称按自回归条件积。扰动接口并训练，重评分 KL 增加前向，rollout KL 另采样两批轨迹。含 BFCL 完整调用准确率。核到[扰动构造](https://github.com/ArtinTD/cross-interface-policy-regularization/blob/0465909ce219cdd1202affff75e41330697e4862/perturb/build_bfcl_twin.py#L73-L132)和[训练补丁](https://github.com/ArtinTD/cross-interface-policy-regularization/blob/0465909ce219cdd1202affff75e41330697e4862/verl_patch/verl/workers/actor/dp_actor.py#L95-L130)。附录公式不等于已核实所有发布实现都支持任意长度的原生名。
3. [PA-Tool](https://aclanthology.org/2026.acl-long.948/)，第 3–5 页式 1–4。采样组件候选名称，按相似邻居数最大化峰度，同分取编辑距离较小者。改变输入 schema 并维护映射，不训练。离线候选生成与两两比较有额外成本，未对合法 token 树求边际。MetaTool、RoTBench 上检查选工具与参数。所查[仓库](https://github.com/holi-lab/PA-Tool/tree/a5d4be86923b57904e45f709b3da43a7741541bc)自述仅托管项目网页，未核到生成实现。
4. [Action-Space Shaping](https://arxiv.org/abs/2609.34971)，第 4 页表 1、式 1，第 8–9 页。操作符把原 schema 变为另一套接口，动作可由单次或多次调用还原。改变可见工具及决策步数。比较免训练指令或解码限制、LoRA SFT 和 GRPO，成本含新交互步骤或训练，指标为任务成功率。跨调用语义映射不等于跨编码的概率求和。[实现](https://github.com/williamLyh/ToolSchemaSpace/blob/d266b7879fd840292770f69e260450866b7b0512/toolschema/operators.py#L351-L389)提供序列解码入口。

## 局部约束、前瞻和分支

5. [Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047)，第 3、5、6 页式 2–5、算法 1。完整合法字符串为目标。下一步质量正比于 p(v|h)c(hv)，c 为后缀合法概率。ASAp 用历史样本树逼近后续质量，固定原输入，无模型训练，需重复采样与树更新。衡量与条件分布接近程度及采样效率。[实现](https://github.com/ebmoon/transformers-GAD/blob/bc062c68e0d7b34e543898c9de300d62ee8d99a8/transformers_gad/generation/logits_process.py#L200-L233)将估计成功率的对数加到 token 对数质量。有限树精确条件与 ASAp 近似分开。
6. [Mitigating Bias via Tractable Proposals](https://proceedings.mlr.press/v306/dang26c.html)，第 2–6 页式 1–5、算法 1、§5.2。GCD 在预算内检查可完成性，P-GCD 引入蒸馏 HMM 与自动机乘积，并以提案和 SMC 重加权。固定给定语法和提示，不要求改名。训练辅助模型、前后向消息与粒子采样均有成本，式 5 将单步矩阵传播降为 O(H²E+HE²)。xLAM 同时要求可解析、函数和参数正确，包含 JSON 与 Python 风格。[提案代码](https://github.com/MhDang/gelatwo/blob/d974a70b9c0ae72d414467057676bc2a9a26aa41/gelatwo/decoding/logits_processor.py#L113-L126)和[粒子权重](https://github.com/MhDang/gelatwo/blob/d974a70b9c0ae72d414467057676bc2a9a26aa41/gelatwo/decoding/smc.py#L63-L83)均有相应项。需区分跨语法任务比较与同一原生接口的逐题干预。
7. [CliGen](https://arxiv.org/html/2612.20920v2)，第 3–5 页式 5–8、17–21。动作由当前解析器分支定义，式 8 为 Σ(v∈Vₜ(a))qℓ,t(v) / Σ(u∈V合法)qℓ,t(u)。层间对比再分配动作质量，保留动作内比例。固定输入、无需训练，额外成本为中间层投影、动作聚合与重权。第 6–7 页报告 SQL 执行正确性、可执行率、延迟等。只聚合同一步支持集，未在该式中对未来多 token 完成路径求和。[仓库快照](https://github.com/DMIRLAB-Group/CliGen/tree/584b91e4665445b4743314f3def1920c8ba2e61d)只见说明、许可和忽略规则，未验证核心代码。
8. [Draft-Conditioned Constrained Decoding](https://proceedings.mlr.press/v306/reddy26a.html)，第 5 页式 9–14。先生成自由草稿，第二阶段把草稿加入上下文，按最终输出前缀的合法集对第二阶段概率归一化。无需训练，至少两阶段生成，未对同一工具等价路径边际化。指标含严格结构化准确率。[生成脚本](https://github.com/avinashreddydev/dccd/blob/701e4ecb78637b65204ac9b2ad21cb1bc600a4eb/generate.py#L214-L247)可见两次生成与上下文拼接，未据此确认所有实验后端的掩码细节。
9. [The Parser Already Knows](https://arxiv.org/abs/2608.10137)，第 4–8 页式 1、表 1–2。SHIM 对掩码后 token 概率乘校正因子 γ 后归一化，借解析器及词法状态近似未来。输入不需重写，需从采样记录训练轻量校正器，推理时逐步加 log γ，不逐工具枚举未来路径。评估 KL 和延迟。原文给出算法及发布计划，未找到可确认的独立实现快照。

## 分词与有限集合

10. [Trie Automata](https://arxiv.org/abs/2608.12574)，§4、表 1–3、附录 H.9 第 26–27 页。动作是有限枚举字符串。字符 trie 与 Aho–Corasick 对齐 token，允许同串非规范拆分。无需训练，输入不变，主要成本为构建和解码掩码，考察编译、吞吐与输出一致性。非规范路径可达不等于模型会选用。作者在四个规模、各百次 Qwen3-8B 贪心试验中报告两类 trie 输出序列一致。该观察不移植到本题。未定位可核原始实现，不把语言可达性解释成概率校正。
11. [Decoding-Free Sampling Strategies for LLM Marginalization](https://arxiv.org/abs/2510.20208)，第 2–6 页与算法 1。固定字符串 s，对所有解码成 s 的路径 τ 求 `Σ_{τ:decode(τ)=s} ∏ᵢ p(τᵢ | τ_{<i})`，其中条件为之前的 token。用格结构提出候选，另需对候选计分。涉及跨 token 聚合，未以原生工具完整调用为指标。另查[相关分词枚举实现](https://github.com/naver/marginalization/blob/6839d89c99dd5e2a3db9fa25284ab9e4700b6f5e/tokenizations.py#L220-L246)，仅作相关实现参考，不认作该文官方代码。
12. [Understanding and Mitigating Tokenization Bias](https://arxiv.org/abs/2406.16829)，第 3–4 页式 1–3 与算法 1。目标为给定字节前缀的条件分布，讨论跨越前缀边界的 token 与前缀修正，有额外条件概率计算。不同于直接判断完整调用对错。

## 交叉检索和边界

交叉检索 semantic equivalence class、trie normalization、lookahead、tokenization marginalization、constrained tool selection，并结合 grammar、multi-token、function name 与 semantic action 检索原文。补查 [ToolDec](https://arxiv.org/abs/2310.07075)、[ToolGen](https://arxiv.org/abs/2410.03439)、[Repair, Not Improvement](https://arxiv.org/abs/2608.13959) 的作者摘要。三者分别涉及语法约束、把工具表示为专用 token、路由与拒答中的约束作用。此三条只核到摘要，未完成公式和代码排重，不能当作否定或确立创新性的证据。

在本轮执行边界内，单步结构支持集求和、改名、全名打分、标准精确条件采样以及允许非规范拆分本身均有明确先例，不能单独作为新方法主张。仍未解决同一提示、同一原生接口、同一可执行语义下，局部生成是否实际走到替代路径、是否改变正确性及相近计算预算下能否纠正。文献检索不构成无等价方案的证明。方法选择与最终创新性判断交由研究者及 ChatGPT。
