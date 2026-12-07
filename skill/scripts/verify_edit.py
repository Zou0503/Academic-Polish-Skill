#!/usr/bin/env python3
"""回验润色修改的守恒性：限定词强度、数字/单位、引用编号、图表指向、LaTeX 公式。

用法:
    python verify_edit.py <changes.json>

changes.json 为 {"changes": [...]} 或直接为数组；每个元素至少含
original_sentence 与 revised_sentence 两个字段。

判定规则（与 references/editing-rules.md 一致）:
  - LaTeX 公式片段必须逐字出现在改文中；
  - 数字/单位、引用编号、图表指向的多重集合必须与原文完全一致；
  - 限定词按层级（possibility/evidential/quantifier_scope）比较多重集合：
    层级构成变化（删除、新增、跨层替换）即违规；同层换词仅警告；
    位置移动不算违规（对应 hedge_check: position_shifted）。

输出: JSON 报告到 stdout。存在任何 violation 时退出码为 1，否则为 0。
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scan_protected import extract_protected, load_lexicon  # noqa: E402


def verify_pair(original, revised, lexicon):
    src = extract_protected(original, lexicon)
    dst = extract_protected(revised, lexicon)
    violations, warnings = [], []

    for span in src["latex_spans"]:
        if span not in revised:
            violations.append({"kind": "latex_altered",
                               "detail": f"公式片段被改动或丢失: {span[:60]}"})

    for field, label in (("numbers", "数字/单位"), ("citations", "引用编号"),
                         ("fig_table_refs", "图表指向")):
        if Counter(src[field]) != Counter(dst[field]):
            missing = Counter(src[field]) - Counter(dst[field])
            added = Counter(dst[field]) - Counter(src[field])
            violations.append({"kind": "data_ref_changed", "field": field,
                               "detail": f"{label}不一致; 丢失: {dict(missing)}, 新增: {dict(added)}"})

    src_tiers = Counter(h["tier"] for h in src["hedges"])
    dst_tiers = Counter(h["tier"] for h in dst["hedges"])
    if src_tiers != dst_tiers:
        violations.append({"kind": "hedge_strength_changed",
                           "detail": f"限定词层级构成变化; 原文: {dict(src_tiers)}, 改文: {dict(dst_tiers)}"})
    else:
        src_lex = Counter(h["lexeme"].lower() for h in src["hedges"])
        dst_lex = Counter(h["lexeme"].lower() for h in dst["hedges"])
        if src_lex != dst_lex:
            warnings.append({"kind": "same_tier_substitution",
                             "detail": f"同层限定词被替换; 原文: {dict(src_lex)}, 改文: {dict(dst_lex)}"})
    return {"violations": violations, "warnings": warnings}


def main():
    if len(sys.argv) != 2:
        print("usage: python verify_edit.py <changes.json>", file=sys.stderr)
        sys.exit(2)
    try:
        data = json.load(open(sys.argv[1], encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: 无法读取 changes.json: {e}", file=sys.stderr)
        sys.exit(2)
    changes = data.get("changes", data) if isinstance(data, dict) else data
    if not isinstance(changes, list):
        print("error: 输入须为数组或含 changes 数组的对象", file=sys.stderr)
        sys.exit(2)

    lexicon = load_lexicon()
    report, n_bad = [], 0
    for i, ch in enumerate(changes):
        orig, rev = ch.get("original_sentence", ""), ch.get("revised_sentence", "")
        if orig == rev:
            report.append({"index": i, "status": "unchanged"})
            continue
        r = verify_pair(orig, rev, lexicon)
        r["index"] = i
        r["status"] = "violation" if r["violations"] else "ok"
        n_bad += bool(r["violations"])
        report.append(r)
    out = {"total_pairs": len(changes), "pairs_with_violations": n_bad,
           "verdict": "fail" if n_bad else "pass", "details": report}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()
    sys.exit(1 if n_bad else 0)


if __name__ == "__main__":
    main()
