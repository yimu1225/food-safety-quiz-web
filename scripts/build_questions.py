#!/usr/bin/env python3
"""Convert a Word (.docx) quiz bank into normalized questions.json."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}

QUESTION_START_RE = re.compile(r"^\s*(\d+)\s*[\.．、]\s*(.+)$")
OPTION_MARKER_RE = re.compile(
    r"""(?<![A-Za-z0-9])([A-Ha-h])(?:\s*[\.．、,:：]|(?=[\u4e00-\u9fff《“"']))"""
)
OPTION_LINE_RE = re.compile(
    r"""^\s*[A-Ha-h](?:\s*[\.．、,:：]|(?=[\u4e00-\u9fff《“"']))"""
)
ANSWER_LETTER_RE = re.compile(
    r"[（(]\s*([A-Ha-h](?:[\s、,，/;；]*[A-Ha-h]){0,7})\s*[)）]"
)
ANSWER_TF_RE = re.compile(r"^\s*答案\s*[:：]\s*(正确|错误|对|错|√|×)\s*[。.]?\s*$")


def normalize_text(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_docx_paragraphs(docx_path: Path) -> List[str]:
    with zipfile.ZipFile(docx_path) as zf:
        xml = zf.read("word/document.xml")

    root = ET.fromstring(xml)
    paragraphs: List[str] = []
    for p in root.findall(".//w:p", NS):
        parts = [t.text for t in p.findall(".//w:t", NS) if t.text]
        if parts:
            line = normalize_text("".join(parts))
            if line:
                paragraphs.append(line)
    return paragraphs


def find_section_indices(paragraphs: List[str]) -> Tuple[int, int, int]:
    single_idx = next((i for i, p in enumerate(paragraphs) if "单选题" in p), -1)
    multi_idx = next((i for i, p in enumerate(paragraphs) if "多选题" in p), -1)
    judge_idx = next((i for i, p in enumerate(paragraphs) if "判断题" in p), -1)

    if min(single_idx, multi_idx, judge_idx) < 0:
        raise ValueError("未找到完整的题型分区标题（单选题/多选题/判断题）。")
    if not (single_idx < multi_idx < judge_idx):
        raise ValueError("题型分区顺序异常，请检查文档格式。")
    return single_idx, multi_idx, judge_idx


def extract_answer_letters(text: str) -> List[str]:
    matches = ANSWER_LETTER_RE.findall(text)
    if not matches:
        return []
    raw = matches[-1].upper()
    letters = [c for c in raw if "A" <= c <= "H"]

    # Remove duplicates while preserving order (just in case)
    seen = set()
    result = []
    for c in letters:
        if c not in seen:
            seen.add(c)
            result.append(c)
    return result


def strip_last_answer_marker(text: str) -> str:
    matches = list(ANSWER_LETTER_RE.finditer(text))
    if not matches:
        return normalize_text(text)
    last = matches[-1]
    return normalize_text(text[: last.start()] + text[last.end() :])


def parse_options_from_text(text: str) -> List[Tuple[str, str]]:
    matches = list(OPTION_MARKER_RE.finditer(text))
    if not matches:
        return []

    options: List[Tuple[str, str]] = []
    for idx, m in enumerate(matches):
        key = m.group(1).upper()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = normalize_text(text[start:end])
        if body:
            options.append((key, body))
    return options


def split_stem_and_inline_options(stem: str) -> Tuple[str, List[Tuple[str, str]]]:
    matches = list(OPTION_MARKER_RE.finditer(stem))
    if len(matches) < 2:
        return normalize_text(stem), []

    first = matches[0]
    before = normalize_text(stem[: first.start()])
    inline_part = stem[first.start() :]
    options = parse_options_from_text(inline_part)

    if len(options) >= 2:
        return before, options
    return normalize_text(stem), []


def add_or_extend_option(question: Dict, key: str, text: str) -> None:
    text = normalize_text(text)
    if not text:
        return

    for opt in question["options"]:
        if opt["key"] == key:
            opt["text"] = normalize_text(f"{opt['text']} {text}")
            return
    question["options"].append({"key": key, "text": text})


def should_use_unlabeled_option_block(
    block: List[str], next_line: str | None, max_option_count: int = 6
) -> bool:
    if len(block) < 2 or len(block) > max_option_count:
        return False
    if not next_line or not QUESTION_START_RE.match(next_line):
        return False

    # Heuristic for cases like:
    # 237.xxx
    # 矿泉水
    # 汽水
    # 纯净水
    # 白开水
    for text in block:
        if len(text) > 18:
            return False
        if re.search(r"[。！？?；;：:]", text):
            return False
    return True


def parse_choice_section(paragraphs: List[str], q_type: str) -> List[Dict]:
    questions: List[Dict] = []
    current: Dict | None = None

    def flush_current() -> None:
        nonlocal current
        if not current:
            return
        current["question"] = normalize_text(current["question"])
        current["options"] = sorted(current["options"], key=lambda x: x["key"])
        questions.append(current)
        current = None

    i = 0
    while i < len(paragraphs):
        line = normalize_text(paragraphs[i])
        if not line:
            i += 1
            continue

        q_match = QUESTION_START_RE.match(line)
        if q_match:
            flush_current()
            q_no = int(q_match.group(1))
            stem_raw = q_match.group(2)
            answer = extract_answer_letters(stem_raw)
            stem_clean = strip_last_answer_marker(stem_raw)
            stem_text, inline_options = split_stem_and_inline_options(stem_clean)
            current = {
                "number": q_no,
                "type": q_type,
                "question": stem_text,
                "options": [],
                "answer": answer,
            }
            for key, text in inline_options:
                add_or_extend_option(current, key, text)
            i += 1
            continue

        if current is None:
            i += 1
            continue

        # Option lines can contain one or multiple options.
        if OPTION_LINE_RE.match(line):
            parsed = parse_options_from_text(line)
            if parsed:
                for key, text in parsed:
                    add_or_extend_option(current, key, text)
                i += 1
                continue

        inline_answer = extract_answer_letters(line)
        if inline_answer and not current["answer"]:
            current["answer"] = inline_answer
            line = strip_last_answer_marker(line)

        # Handle unlabeled options blocks.
        if not current["options"] and line and not inline_answer:
            j = i
            block: List[str] = []
            while j < len(paragraphs):
                probe = normalize_text(paragraphs[j])
                if not probe:
                    j += 1
                    continue
                if QUESTION_START_RE.match(probe) or OPTION_LINE_RE.match(probe):
                    break
                if extract_answer_letters(probe):
                    break
                block.append(probe)
                j += 1

            next_line = normalize_text(paragraphs[j]) if j < len(paragraphs) else None
            if should_use_unlabeled_option_block(block, next_line):
                option_keys = ["A", "B", "C", "D", "E", "F"]
                for key, text in zip(option_keys, block):
                    add_or_extend_option(current, key, text)
                i = j
                continue

        # Wrapped text: if options already started, it most likely extends the last option.
        if current["options"]:
            current["options"][-1]["text"] = normalize_text(
                f"{current['options'][-1]['text']} {line}"
            )
        else:
            current["question"] = normalize_text(f"{current['question']} {line}")
        i += 1

    flush_current()
    return questions


def parse_judge_section(paragraphs: List[str]) -> List[Dict]:
    questions: List[Dict] = []
    current: Dict | None = None

    def flush_current() -> None:
        nonlocal current
        if not current:
            return
        current["question"] = normalize_text(current["question"])
        questions.append(current)
        current = None

    for raw_line in paragraphs:
        line = normalize_text(raw_line)
        if not line:
            continue

        q_match = QUESTION_START_RE.match(line)
        if q_match:
            flush_current()
            current = {
                "number": int(q_match.group(1)),
                "type": "judge",
                "question": normalize_text(q_match.group(2)),
                "options": [
                    {"key": "T", "text": "正确"},
                    {"key": "F", "text": "错误"},
                ],
                "answer": [],
            }
            continue

        if current is None:
            continue

        ans = ANSWER_TF_RE.match(line)
        if ans:
            token = ans.group(1)
            current["answer"] = ["T" if token in {"正确", "对", "√"} else "F"]
            continue

        current["question"] = normalize_text(f"{current['question']} {line}")

    flush_current()
    return questions


def convert_docx_to_questions(docx_path: Path) -> Dict:
    paragraphs = extract_docx_paragraphs(docx_path)
    single_idx, multi_idx, judge_idx = find_section_indices(paragraphs)

    single_questions = parse_choice_section(paragraphs[single_idx + 1 : multi_idx], "single")
    multi_questions = parse_choice_section(paragraphs[multi_idx + 1 : judge_idx], "multiple")
    judge_questions = parse_judge_section(paragraphs[judge_idx + 1 :])

    all_questions = single_questions + multi_questions + judge_questions
    for i, q in enumerate(all_questions, start=1):
        q["id"] = i

    stats = {
        "single": len(single_questions),
        "multiple": len(multi_questions),
        "judge": len(judge_questions),
        "total": len(all_questions),
    }

    return {
        "meta": {
            "title": "食品安全知识试题",
            "source_docx": str(docx_path),
            "stats": stats,
        },
        "questions": all_questions,
    }


def validate_dataset(data: Dict) -> List[str]:
    issues: List[str] = []
    for q in data["questions"]:
        if not q["question"]:
            issues.append(f"空题干: {q['type']}#{q['number']}")
        if not q["answer"]:
            issues.append(f"缺少答案: {q['type']}#{q['number']}")
        if q["type"] in {"single", "multiple"}:
            keys = [o["key"] for o in q["options"]]
            if len(keys) < 2:
                issues.append(f"选项数量过少: {q['type']}#{q['number']}")
            if len(set(keys)) != len(keys):
                issues.append(f"选项键重复: {q['type']}#{q['number']}")
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Build questions.json from a .docx quiz bank")
    parser.add_argument("docx", type=Path, help="Path to source .docx file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("questions.json"),
        help="Output JSON path (default: questions.json)",
    )
    parser.add_argument(
        "--js-output",
        type=Path,
        default=None,
        help="Optional JS output path (window.QUESTION_DATA = ...;)",
    )
    args = parser.parse_args()

    data = convert_docx_to_questions(args.docx)
    issues = validate_dataset(data)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.js_output:
        args.js_output.parent.mkdir(parents=True, exist_ok=True)
        js_text = "window.QUESTION_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n"
        args.js_output.write_text(js_text, encoding="utf-8")

    stats = data["meta"]["stats"]
    print(
        "解析完成: 单选={single}, 多选={multiple}, 判断={judge}, 总计={total}".format(
            **stats
        )
    )
    print(f"输出文件: {args.output}")
    if args.js_output:
        print(f"JS 文件: {args.js_output}")

    if issues:
        print(f"警告: 检测到 {len(issues)} 个潜在问题，前 20 条如下:")
        for row in issues[:20]:
            print(f"- {row}")
    else:
        print("校验通过: 未发现明显结构问题。")


if __name__ == "__main__":
    main()
