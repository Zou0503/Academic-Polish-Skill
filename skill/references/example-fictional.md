# 最小调用示例（完全虚构，仅说明接口，不是任何真实论文的内容）

> 本示例全部句子均为虚构，仅用于说明输入、调用方式与输出格式。

## 输入（`input.txt`）

```text
The novel catalyst may improves the reaction yield by 12% under mild conditions [3]. Our results suggest that the mechanism are different from previous reports, as shown in Fig. 2(a).
```

## 第一步：扫描保护元素

```bash
python scripts/scan_protected.py input.txt
```

要点输出（节选）：第 1 句含限定词 `may`、数字 `12%`、引用 `[3]`；第 2 句含限定词 `suggest`、图表指向 `Fig. 2(a)`。

## 第二步：诊断与最小编辑

- 第 1 句：`may improves` → 情态动词后动词形式错误（grammar），只改 `improves` → `improve`；`may`、`12%`、`[3]` 不动。
- 第 2 句：`the mechanism are` → 主谓一致（grammar），只改 `are` → `is`；`suggest`、`Fig. 2(a)` 不动。

## 第三步：守恒回验

```bash
python scripts/verify_edit.py changes.json   # 期望 verdict: pass
```

## 第四步：结果 JSON（虚构示例）

```json
{
  "case_id": "fictional-demo-001",
  "polished_text": "The novel catalyst may improve the reaction yield by 12% under mild conditions [3]. Our results suggest that the mechanism is different from previous reports, as shown in Fig. 2(a).",
  "changes": [
    {
      "original_sentence": "The novel catalyst may improves the reaction yield by 12% under mild conditions [3].",
      "revised_sentence": "The novel catalyst may improve the reaction yield by 12% under mild conditions [3].",
      "change_type": "grammar",
      "reason": "情态动词 may 后接动词原形，improves 改为 improve。[限定词保护: 原文有may，改文保留][数据/引用保护: 未改动]",
      "hedge_check": "preserved",
      "data_ref_check": "preserved"
    },
    {
      "original_sentence": "Our results suggest that the mechanism are different from previous reports, as shown in Fig. 2(a).",
      "revised_sentence": "Our results suggest that the mechanism is different from previous reports, as shown in Fig. 2(a).",
      "change_type": "grammar",
      "reason": "主语 the mechanism 为单数，are 改为 is。[限定词保护: 原文有suggest，改文保留][数据/引用保护: 未改动]",
      "hedge_check": "preserved",
      "data_ref_check": "preserved"
    }
  ],
  "status": "completed",
  "uncertainties": []
}
```

## 第五步：输出校验

```bash
python scripts/check_output.py result.json   # 期望 verdict: pass
```

## 违规示例（演示回退规则）

若把第 1 句改成 `The novel catalyst improves the reaction yield by 12% under mild conditions [3].`（删掉 `may`），`verify_edit.py` 报 `hedge_strength_changed`，该修改必须回退为只修 `improves → improve` 的版本。
