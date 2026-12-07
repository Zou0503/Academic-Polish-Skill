# 输出 JSON 模式定义

最终结果为单个 JSON 对象（评测运行写入 `/app/output/result.json`；交互使用时保存为 `result.json` 并附可编辑文本文件）。

## 顶层字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `case_id` | string | 是 | 输入案例标识，来自 `case.json` / `task.md`；交互任务用用户给定标识 |
| `polished_text` | string | 是 | 润色后完整文本；`status: 无法判断` 时为空串 |
| `changes` | array | 是 | 修改对象数组，覆盖输入全部句子（含 `no_change`） |
| `status` | string | 是 | `completed` / `partial` / `无法判断` |
| `uncertainties` | array of string | 是 | 可为空数组；每条注明涉及的原文句子与待确认内容 |

## `changes` 元素字段

| 字段 | 类型 | 取值 | 说明 |
|---|---|---|---|
| `original_sentence` | string | — | 原文句子，逐字，不得截断或改写 |
| `revised_sentence` | string | — | 改后句子；`no_change` 时与原文逐字相同 |
| `change_type` | enum | `grammar` / `terminology` / `clarity` / `no_change` | 一句同时含多类修改时取最主要的类型，理由中说明其余 |
| `reason` | string | — | 修改理由；含限定时按 `[限定词保护: 原文有X，改文保留/调整了位置但强度不变]` 格式标注；涉及引用移动时注明「引用位置移动，编号未变」 |
| `hedge_check` | enum | `none` / `preserved` / `position_shifted` | 该句无限定词取 `none`；限定词保留原位取 `preserved`；仅位置移动且强度不变取 `position_shifted` |
| `data_ref_check` | enum | `none` / `preserved` | 该句不含数字/单位/引用/图表指向取 `none`，否则取 `preserved` |

## 一致性约束（`scripts/check_output.py` 强制）

1. `change_type: no_change` 当且仅当 `original_sentence == revised_sentence`。
2. `changes` 中所有 `revised_sentence` 依序拼接须等于 `polished_text`；比较时忽略全部空白字符（中文句间无空格、英文句间空格数不定，均不影响判定）。
3. 每个含限定词的句子 `hedge_check` 不得为 `none`；每个含数字/引用/图表指向的句子 `data_ref_check` 不得为 `none`。
4. `status: partial` 时 `uncertainties` 必须非空，说明覆盖到何处、缺什么。
5. `status: 无法判断` 时 `polished_text` 为空、`changes` 为空数组、`uncertainties` 写明原因。
