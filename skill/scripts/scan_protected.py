#!/usr/bin/env python3
"""扫描文本中受保护的元素：限定词（hedge）、数字/单位、引用编号、图表指向、LaTeX 公式。

用法:
    python scan_protected.py <input.txt> [--lexicon assets/hedge_lexicon.json]
    cat input.txt | python scan_protected.py -

输出: JSON 到 stdout，按句列出受保护元素。出错时以非零码退出。

分句为启发式（保护 Fig./Table/Eq./e.g. 等缩写后的句点不断句），复杂文档请人工复核分句边界。
同时作为 verify_edit.py / check_output.py 的共享抽取库被 import。
"""
import json
import os
import re
import sys

DEFAULT_LEXICON = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "assets", "hedge_lexicon.json")

# 句点前不视为句尾的缩写
_ABBREV = ["Fig.", "Figs.", "Table.", "Tab.", "Eq.", "Eqs.", "Sec.", "Sect.",
           "e.g.", "i.e.", "et al.", "vs.", "cf.", "No.", "Dr.", "Prof.",
           "approx.", "resp.", "Ref.", "Refs."]

_LATEX_PATTERNS = [
    re.compile(r"\$\$.+?\$\$", re.S),
    re.compile(r"\$.+?\$", re.S),
    re.compile(r"\\\(.+?\\\)", re.S),
    re.compile(r"\\\[.+?\\\]", re.S),
]

_NUMBER_RE = re.compile(
    r"\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:%|°C|°F|ppm|ppb|kDa|Da|"
    r"μL/min|uL/min|mL/min|μL|uL|mL|L|mg|g|kg|μg|ug|ng|"
    r"nm|μm|um|mm|cm|m|km|"
    r"ns|μs|us|ms|s|min|h|Hz|kHz|MHz|GHz|mV|V|mA|A|"
    r"K|Pa|kPa|MPa|GPa|bar|mol|mmol|μmol|umol|mM|μM|uM|nM|pM|"
    r"J|kJ|W|kW|eV|keV|MeV|×10\^?\d+))?"
)
# 英文数词（one..twenty 等，排除序数词 first/second）
_EN_NUMWORD_RE = re.compile(
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million)\b",
    re.I)
# 中文数词：数词（含「分之」分数）后接量词才匹配，避免「一致」「同一」误报
_ZH_NUM_RE = re.compile(
    r"[零一二三四五六七八九十百千万两]+(?:分之[零一二三四五六七八九十百千万]+)?"
    r"(?=(?:个|种|篇|帧|次|倍|页|维|层|例|项|类|期|轮|年|月|日|天|周|步|"
    r"波长|环节|微米|纳米|毫米|厘米|赫兹|分钟|小时|位|组|套|台|通道|样本))")
_CITATION_RE = re.compile(r"\[\d+(?:\s*[,\-–]\s*\d+)*\]")
_FIGTAB_RE = re.compile(
    r"\b(?:Fig\.?|Figure|Table|Tab\.|Eq\.?|Equation|Section|Sec\.|图|表)"
    r"\s*S?\d+(?:\.\d+)*(?:\s*\([a-zA-Z0-9]+\))?", re.I)


def load_lexicon(path=None):
    with open(path or DEFAULT_LEXICON, encoding="utf-8") as f:
        return json.load(f)


def extract_latex(text):
    spans = []
    for pat in _LATEX_PATTERNS:
        spans.extend(m.group(0) for m in pat.finditer(text))
    return spans


def extract_hedges(text, lexicon):
    """返回 [{'tier': ..., 'lexeme': 原文命中形式, 'lang': ...}]，长词优先、大小写不敏感。"""
    hits = []
    occupied = []  # 已匹配区间，避免子串重复命中
    for lang in ("en", "zh"):
        for tier, words in lexicon.get(lang, {}).items():
            for w in sorted(words, key=len, reverse=True):
                if lang == "en":
                    pat = re.compile(r"\b" + re.escape(w) + r"\b", re.I)
                else:
                    pat = re.compile(re.escape(w))
                for m in pat.finditer(text):
                    span = m.span()
                    if any(not (span[1] <= s or span[0] >= e) for s, e in occupied):
                        continue
                    occupied.append(span)
                    hits.append({"tier": tier, "lexeme": m.group(0), "lang": lang})
    hits.sort(key=lambda h: text.find(h["lexeme"]))
    return hits


def extract_protected(text, lexicon=None):
    """抽取一句/一段文本中的全部受保护元素。

    数字抽取前先掩码引用编号、图表指向与公式片段，避免其中的数字被重复计数。
    """
    lexicon = lexicon or load_lexicon()
    masked = text
    for span in extract_latex(text):
        masked = masked.replace(span, " " * len(span))
    masked = _CITATION_RE.sub(lambda m: " " * len(m.group(0)), masked)
    masked = _FIGTAB_RE.sub(lambda m: " " * len(m.group(0)), masked)
    numbers = [re.sub(r"\s+", "", m.group(0)) for m in _NUMBER_RE.finditer(masked)]
    numbers += [m.group(0).lower() for m in _EN_NUMWORD_RE.finditer(masked)]
    numbers += [m.group(0) for m in _ZH_NUM_RE.finditer(masked)]
    return {
        "hedges": extract_hedges(text, lexicon),
        "numbers": numbers,
        "citations": [re.sub(r"\s+", "", m.group(0)) for m in _CITATION_RE.finditer(text)],
        "fig_table_refs": [_norm_figtab(m.group(0)) for m in _FIGTAB_RE.finditer(text)],
        "latex_spans": extract_latex(text),
    }


def _norm_figtab(ref):
    r = re.sub(r"\s+", "", ref).lower()
    r = re.sub(r"^(figure|fig\.)", "fig", r)
    r = re.sub(r"^(table|tab\.)", "table", r)
    r = re.sub(r"^(equation|eq\.)", "eq", r)
    r = re.sub(r"^(section|sec\.)", "sec", r)
    return r


def split_sentences(text):
    """启发式分句：英文在 .!? 后的空白处切分（先保护常见缩写中的句点）；
    中文在 。！？ 后直接切分（中文句间通常无空格）；换行始终切分。"""
    protected = text
    placeholders = {}
    for i, ab in enumerate(_ABBREV):
        ph = f"\x00{i}\x00"
        placeholders[ph] = ab
        protected = protected.replace(ab, ph)
    parts = re.split(r"(?<=[。！？])|(?<=[.!?])\s+|\n+", protected)
    out = []
    for p in parts:
        for ph, ab in placeholders.items():
            p = p.replace(ph, ab)
        p = p.strip()
        if p:
            out.append(p)
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser(description="扫描受保护元素（限定词/数字/引用/图表/公式）")
    ap.add_argument("input", help="输入文本文件路径，或 - 表示 stdin")
    ap.add_argument("--lexicon", default=None, help="限定词词表 JSON 路径")
    args = ap.parse_args()
    try:
        text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    except OSError as e:
        print(f"error: 无法读取输入: {e}", file=sys.stderr)
        sys.exit(2)
    if not text.strip():
        print("error: 输入为空或非文本", file=sys.stderr)
        sys.exit(2)
    lexicon = load_lexicon(args.lexicon)
    sentences = split_sentences(text)
    report = {
        "sentence_count": len(sentences),
        "sentences": [
            {"index": i, "text": s, "protected": extract_protected(s, lexicon)}
            for i, s in enumerate(sentences)
        ],
    }
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
