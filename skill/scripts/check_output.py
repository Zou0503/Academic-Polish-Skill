#!/usr/bin/env python3
"""校验润色结果 JSON 的结构与一致性（references/output-schema.md 的一致性约束）。

用法:
    python check_output.py <result.json>

校验项:
  1. 顶层字段齐全、类型与枚举合法；
  2. changes 元素字段齐全，change_type / hedge_check / data_ref_check 枚举合法；
  3. change_type=no_change 当且仅当 original_sentence == revised_sentence；
  4. 含限定词的句子 hedge_check 不得为 none；含数字/引用/图表指向的句子
     data_ref_check 不得为 none；
  5. 全部 changes 通过守恒回验（复用 verify_edit.verify_pair）；
  6. revised_sentence 依序拼接（空白归一化）须等于 polished_text；
  7. status=partial 要求 uncertainties 非空；status=无法判断 要求
     polished_text 与 changes 为空且 uncertainties 写明原因。

输出: JSON 校验报告到 stdout。存在 error 时退出码为 1，否则为 0。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scan_protected import extract_protected, load_lexicon  # noqa: E402
from verify_edit import verify_pair  # noqa: E402

CHANGE_TYPES = {"grammar", "terminology", "clarity", "no_change"}
HEDGE_CHECKS = {"none", "preserved", "position_shifted"}
DATA_CHECKS = {"none", "preserved"}
STATUSES = {"completed", "partial", "无法判断"}


def _norm_ws(s):
    """忽略全部空白后比较：中文句间无空格，英文句间空格数不定，均不应影响一致性判定。"""
    return re.sub(r"\s+", "", s)


def check(result):
    errors, warnings = [], []
    lexicon = load_lexicon()

    for field in ("case_id", "polished_text", "changes", "status", "uncertainties"):
        if field not in result:
            errors.append(f"缺少顶层字段: {field}")
    if errors:
        return errors, warnings
    if not isinstance(result["changes"], list) or not isinstance(result["uncertainties"], list):
        errors.append("changes / uncertainties 必须为数组")
        return errors, warnings
    if result["status"] not in STATUSES:
        errors.append(f"status 非法: {result['status']}")

    changes = result["changes"]
    for i, ch in enumerate(changes):
        for f in ("original_sentence", "revised_sentence", "change_type",
                  "reason", "hedge_check", "data_ref_check"):
            if f not in ch:
                errors.append(f"changes[{i}] 缺少字段: {f}")
        if any(f"changes[{i}]" in e for e in errors):
            continue
        if ch["change_type"] not in CHANGE_TYPES:
            errors.append(f"changes[{i}] change_type 非法: {ch['change_type']}")
        if ch["hedge_check"] not in HEDGE_CHECKS:
            errors.append(f"changes[{i}] hedge_check 非法: {ch['hedge_check']}")
        if ch["data_ref_check"] not in DATA_CHECKS:
            errors.append(f"changes[{i}] data_ref_check 非法: {ch['data_ref_check']}")

        same = ch["original_sentence"] == ch["revised_sentence"]
        if ch["change_type"] == "no_change" and not same:
            errors.append(f"changes[{i}] 标记 no_change 但句子有改动")
        if ch["change_type"] != "no_change" and same:
            errors.append(f"changes[{i}] 句子未改动但 change_type={ch['change_type']}")

        prot = extract_protected(ch["original_sentence"], lexicon)
        if prot["hedges"] and ch["hedge_check"] == "none":
            errors.append(f"changes[{i}] 原文含限定词但 hedge_check=none")
        if not prot["hedges"] and ch["hedge_check"] != "none":
            warnings.append(f"changes[{i}] 原文无限定词但 hedge_check={ch['hedge_check']}")
        has_data = prot["numbers"] or prot["citations"] or prot["fig_table_refs"]
        if has_data and ch["data_ref_check"] == "none":
            errors.append(f"changes[{i}] 原文含数字/引用/图表指向但 data_ref_check=none")

        if not same:
            r = verify_pair(ch["original_sentence"], ch["revised_sentence"], lexicon)
            for v in r["violations"]:
                errors.append(f"changes[{i}] 守恒违规: {v['kind']} — {v['detail']}")
            for w in r["warnings"]:
                warnings.append(f"changes[{i}] 警告: {w['kind']} — {w['detail']}")

    joined = _norm_ws(" ".join(ch.get("revised_sentence", "") for ch in changes))
    polished = _norm_ws(result["polished_text"])
    if result["status"] == "无法判断":
        if polished or changes:
            errors.append("status=无法判断 时 polished_text 与 changes 必须为空")
        if not result["uncertainties"]:
            errors.append("status=无法判断 时 uncertainties 必须写明原因")
    else:
        if joined != polished:
            errors.append("changes 拼接结果与 polished_text 不一致（空白归一化后）")
        if result["status"] == "partial" and not result["uncertainties"]:
            errors.append("status=partial 时 uncertainties 必须说明覆盖范围与缺口")
    return errors, warnings


def main():
    if len(sys.argv) != 2:
        print("usage: python check_output.py <result.json>", file=sys.stderr)
        sys.exit(2)
    try:
        result = json.load(open(sys.argv[1], encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: 无法读取 result.json: {e}", file=sys.stderr)
        sys.exit(2)
    errors, warnings = check(result)
    out = {"verdict": "fail" if errors else "pass",
           "error_count": len(errors), "errors": errors,
           "warning_count": len(warnings), "warnings": warnings}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
