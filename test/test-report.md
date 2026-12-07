# minimal-edit-academic-polish 测试报告（讲稿.docx / 讲稿 (1).docx）

日期：2026-12-07 ｜ 测试对象：`/bohr-workspace/skills/minimal-edit-academic-polish/`（修复后版本已同步至提交包）

## 1. 测试输入

| 案例 | case_id | 内容 | 规模 |
|---|---|---|---|
| 讲稿.docx | test-jiangao-zh | 中文文献汇报讲稿（ULM 四篇论文），含错别字、杂糅句、中英文混排、大量数字/单位 | 64 段 → 106 句 |
| 讲稿 (1).docx | test-jiangao-en | 英文课堂讲稿（医学 AI 论文文体分析），含直接引文、限定词（may/could/suggested）、大量统计数字 | 35 段 → 79 句（含 14 个 Page 标记） |

## 2. 基线测试发现的缺陷与修复（对照赛题要求）

| # | 缺陷 | 违反的赛题要求 | 修复 |
|---|---|---|---|
| G1 | 中文 `。` 后无空格时不切句，64 段只出 64「句」，无法逐句记录 | 讲得清（逐句原文/改文/理由）、结果完整性 | `split_sentences`：中文按 `。！？` 直接切分，英文维持 `.!?`+空白；切出 106 句 |
| G2 | 英文数词（four/three/two）不受数字保护 | 没改坏（数据保持原样） | 新增 `_EN_NUMWORD_RE`（one–million，排除序数词） |
| G3 | 中文数词（四篇、七种、十分之一波长）不受保护 | 没改坏 | 新增 `_ZH_NUM_RE`：数词+量词才命中，`一致/同一` 不误报 |
| G4 | 复合单位 `90 μL/min` 只识别 `μL` | 没改坏（单位零改动） | 单位表加入 `μL/min` 等复合单位，长匹配优先 |
| G5 | 拼接一致性校验对中文误报（句间无空格） | 结果可核验性 | `check_output.py` 改为忽略全部空白后比较 |
| G6 | 无规则覆盖 `Page N` 标记、列表编号、引号内直接引文 | 没改坏（结构性内容与引文可能被误改） | SKILL.md 规则三新增第 5、6 条；editing-rules.md 同步 |
| G7 | 未说明 docx 等二进制输入如何进入流程 | 调用与易用性 | SKILL.md 与 editing-rules.md 异常处理表新增 docx/PDF 行 |

## 3. 修复后完整流程结果

- 中文：106 句全部入 `changes`；16 处修改（grammar 14、terminology 2），90 句 `no_change`；5 条 uncertainties（文体未指定、内容缺失「训练过程是…」、3 处基于语境推断的修复）。
- 英文：79 句全部入 `changes`；4 处修改（grammar 3、terminology 1），75 句 `no_change`；3 条 uncertainties（xxx 占位符、文体未指定、事实核查范围声明）。
- `verify_edit.py`：两案例 185 个句对全部 `pass`，无 violation、无 warning。
- `check_output.py`：两案例 `verdict: pass`，0 error / 0 warning。
- 负例回归：`七种→八种` 被捕获（`data_ref_changed`）；虚构示例回归 `pass`。

## 4. 与赛题四维要求的最终对照

- **改得对**：修改全部为可判定的硬错误（错别字、衍字、杂糅、标点、大小写），无同义替换式掩盖。
- **说得像**：保留讲稿口语语体（「大家看这张图」「let's」等未动），文体未指定走 uncertainties 而非擅自改写。
- **没改坏**：限定词（可能、约、部分、may、could、suggested）全部保留；数字（90.3%、1.85、467、68.8%、90 μL/min、数词七/三/两/four/three）与引文逐字未动，脚本双重回验。
- **讲得清**：每处修改含原文、改文、类型、理由与两类保护标记；歧义修复单独列入 uncertainties 请求人工确认。

## 5. 产物

- `zh_result.json` / `en_result.json`：结构化结果（通过全部校验）
- `zh_polished.txt` / `en_polished.txt`：可编辑润色文本
- `zh_changes.json` / `en_changes.json`、`scan_zh.json` / `scan_en.json`：过程记录
