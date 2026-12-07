# minimal-edit-academic-polish 使用与方法说明


## 1. 用途与适用场景

对中英文科研文本（摘要、引言、方法、讨论、基金申请书段落、审稿回复、讲稿）做**最小编辑式润色**：只修正硬错误（语法、术语、搭配、标点）并在必要时改善流畅度，不重写。核心保障是**限定强度守恒**（may/suggest/可能/提示 等限定词不得删除或改变强度）与**数据零改动**（数字、单位、引用编号、图表指向逐字符一致）。交付物为润色全文 + 逐句可复核的修改记录 JSON。

不适用：整段重写、全文翻译、从 PDF 做结构化笔记、纯内容问答。

## 2. 运行环境与依赖

- Python 3（≥3.8），仅标准库，无外部安装；脚本之间以 `sys.path` 同目录引用。
- 资源约束：9 个 UTF-8 文本文件，约 39 KB，满足 ≤50 文件 / 单文件 ≤500 KB / 总量 ≤2 MB。
- 评测运行契约：从 `/input/case.json` 与 `task.md` 读取输入，工作目录 `/app/work`，结果写入 `/app/output/result.json`；交互使用时输入为任意文本文件，结果保存为 `result.json` 并附可编辑润色文本。

## 3. 完整调用步骤

```bash
# 0. 若输入为 docx：先提取纯文本（解包读 word/document.xml）
# 1. 分句并扫描保护元素（限定词/数字单位/引用/图表/公式）
python scripts/scan_protected.py input.txt > scan.json
# 2. 逐句诊断与最小编辑（Agent 按 SKILL.md 三条硬规则执行），组装 changes.json
# 3. 守恒回验：任何 violation 必须回退后重验，直至 pass
python scripts/verify_edit.py changes.json        # 退出码 0 = pass
# 4. 组装 result.json（polished_text 由改后句拼接而成）
# 5. 结构校验：pass 才允许交付
python scripts/check_output.py result.json        # 退出码 0 = pass
```

## 4. 输入输出解释

- 输入：纯文本 / Markdown / LaTeX 片段 / 章节稿；docx/PDF 先提取文本。
- 输出 JSON 顶层字段：`case_id`、`polished_text`、`changes`、`status`（completed/partial/无法判断）、`uncertainties`。
- `changes` 覆盖输入**每一个**句子（含 `no_change`），字段：`original_sentence`、`revised_sentence`、`change_type`（grammar/terminology/clarity/no_change）、`reason`（含 `[限定词保护: …]`、`[数据/引用保护: 未改动]` 标注）、`hedge_check`（none/preserved/position_shifted）、`data_ref_check`（none/preserved）。
- 完整模式定义见 `references/output-schema.md`。

## 5. 关键方法

1. **最小编辑原则**：能改一词不改整句；清晰准确的句子记 `no_change`；禁止为「看起来不同」而同义替换。
2. **限定强度守恒**：核心词表写入 SKILL.md（may/might/could/suggest/indicate/appear/likely/possibly/potentially/tend to + 可能/或许/倾向于/提示/暗示），扩展词表按 possibility/evidential/quantifier_scope 三层存于 `assets/hedge_lexicon.json`；跨层替换或删除即违规，必须回退。
3. **数据/引用/图表保护**：阿拉伯数字（含 `90 μL/min` 复合单位）、英文数词、中文数词（数词+量词）、`[1]` 引用、`Fig. X`/`Table X` 指向、LaTeX 公式均逐字符保护；引号内直接引文与页码/列表编号等结构性内容原样保留。
4. **脚本双通道回验**：`verify_edit.py` 做逐句守恒比对（多重集合级），`check_output.py` 做结构/枚举/一致性/标记交叉校验，均以非零退出码报告失败。
5. 方法设计依据 PAR-GenAI（Applied Soft Computing 206, 116866）的受控修订思想：原文为语义锚点、保留原文恒为可行候选、确定性保真门控、决策全程留痕；其「多角色提示无显著增益」的阴性结果是本 Skill 选择确定性脚本而非多智能体架构的依据。

## 6. 异常处理

空/非文本输入 → `status: 无法判断`；歧义句 → 保留原文 + `uncertainties`；LaTeX 公式 → 原样保留；中英混排 → 按句主语言套用规则；术语冲突/文体不明 → `uncertainties` 请求人工确认；超长输入 → 分批处理并即时落盘 partial 结果；材料事实不足或冲突 → 不补造，记入 `uncertainties`。

## 7. 限制

- 启发式分句对缩写密集文本可能切错边界，需人工复核。
- 守恒检查保证词表层级强度不变，不覆盖语用细微差别。
- 不做事实核查：保真相对于所给原文，不验证原文陈述本身正确性。

## 8. 自查方法

交付前依次运行 `verify_edit.py`（守恒）与 `check_output.py`（结构），两者 `verdict: pass` 才可交付；另抽查 `changes` 中含限定词句子的 `hedge_check` 标注与理由是否一致。最小调用示例（完全虚构句子）见 `references/example-fictional.md`；真实测试证据见本包 `test-evidence/`。
