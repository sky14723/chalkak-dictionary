#!/usr/bin/env python3
"""우리말샘 '사전 내려받기' 파일에서 키보드 사전에 넣을 단어만 뽑는다.

우리말샘(opendict.korean.go.kr) 내용은 CC BY-SA 2.0 KR. 뽑은 단어 목록도 같은 조건(CC BY-SA)으로 배포한다.

사용법 (Mac 터미널, 파이썬 3 기본 내장 모듈만 씀):
    python3 tools/opendict/extract_opendict.py ~/Downloads/우리말샘_내려받기.zip -o opendict-words.tsv

- 입력: 내려받은 zip 그대로, 또는 압축을 푼 폴더, 또는 .json / .xml 파일 하나 (JSON·XML 둘 다 됨)
- 출력: 단어<TAB>품사<TAB>뜻 갈래 수 (한 줄에 하나, 가나다순). 수 MB 정도라 그대로 올려 주면 된다.
- 거르는 것: 구·관용구·속담(띄어 쓴 말), 방언·옛말·북한어만 있는 말, 한글이 아닌 글자가 섞인 말
"""
import argparse
import io
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

HANGUL = re.compile(r"^[가-힣]+$")
KEEP_TYPES = {"일반어"}          # 뜻 갈래 종류: 일반어 / 방언 / 옛말 / 북한어 ...
WORD_UNITS = {"어휘", "단어", ""}  # 우리말샘: 어휘 / 구 / 관용구 / 속담 (표준국어대사전은 "단어")


def first(node, *keys):
    """중첩된 dict/list 에서 keys 중 하나와 이름이 같은 첫 값 (문자열)"""
    stack = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for k in keys:
                v = cur.get(k)
                if isinstance(v, (str, int)):
                    return str(v)
            stack.extend(reversed(list(cur.values())))
        elif isinstance(cur, list):
            stack.extend(reversed(cur))
    return ""


def all_values(node, key):
    out, stack = [], [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for k, v in cur.items():
                if k == key and isinstance(v, str):
                    out.append(v)
                else:
                    stack.append(v)
        elif isinstance(cur, list):
            stack.extend(cur)
    return out


def sense_types(item):
    """뜻(sense) 정보 아래의 type 값들"""
    types = []
    for k in ("senseinfo", "sense_info", "sense"):
        if k in item:
            types += all_values(item[k], "type")
    if not types:
        types = all_values(item, "type")
    return types


def items_from_json(data):
    stack = [data]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            if any(k in cur for k in ("wordinfo", "word_info")):
                yield cur
                continue
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)


def element_to_dict(el):
    children = list(el)
    if not children:
        return (el.text or "").strip()
    d = defaultdict(list)
    for c in children:
        d[c.tag].append(element_to_dict(c))
    return {k: (v[0] if len(v) == 1 else v) for k, v in d.items()}


def items_from_xml(stream):
    for _, el in ET.iterparse(stream, events=("end",)):
        if el.tag == "item":
            yield element_to_dict(el)
            el.clear()


def read_items(name, stream):
    if name.lower().endswith(".json"):
        yield from items_from_json(json.load(io.TextIOWrapper(stream, encoding="utf-8-sig")))
    elif name.lower().endswith(".xml"):
        yield from items_from_xml(stream)


def sources(path):
    if os.path.isdir(path):
        for root, _, files in os.walk(path):
            for f in sorted(files):
                full = os.path.join(root, f)
                if zipfile.is_zipfile(full):
                    yield from sources(full)
                else:
                    with open(full, "rb") as s:
                        yield from read_items(f, s)
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                n = info.filename
                try:
                    n = n.encode("cp437").decode("cp949")  # 윈도에서 만든 zip 의 한글 이름
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass
                with z.open(info) as s:
                    yield from read_items(n, s)
    else:
        with open(path, "rb") as s:
            yield from read_items(path, s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output", default="opendict-words.tsv")
    args = ap.parse_args()

    senses = defaultdict(int)
    pos_of = {}
    seen = skipped = 0
    reasons = defaultdict(int)     # 건너뛴 이유별 수 (형식이 달라 다 건너뛸 때 원인 찾기용)
    units = defaultdict(int)
    sample = None
    for item in sources(args.input):
        seen += 1
        info = item.get("wordinfo") or item.get("word_info") or item
        word = first(info, "word")
        unit = first(info, "word_unit")
        units[unit] += 1
        if sample is None:
            sample = item
        if unit not in WORD_UNITS or "^" in word or " " in word:
            skipped += 1
            reasons["구·관용구·띄어 쓴 말"] += 1
            continue
        word = re.sub(r"[-^ㆍ·\d]", "", word)
        if not HANGUL.match(word) or len(word) > 12:
            skipped += 1
            reasons["한글 아닌 글자·너무 긴 말"] += 1
            continue
        types = sense_types(item)
        if types and not any(t in KEEP_TYPES for t in types):
            skipped += 1
            reasons["방언·옛말·북한어"] += 1
            continue
        senses[word] += 1
        pos_of.setdefault(word, first(item, "pos"))
        if seen % 100000 == 0:
            print(f"{seen:,}개 읽음...", file=sys.stderr)

    with open(args.output, "w", encoding="utf-8") as out:
        for w in sorted(senses):
            out.write(f"{w}\t{pos_of[w]}\t{senses[w]}\n")
    print(f"항목 {seen:,}개 중 단어 {len(senses):,}개 → {args.output} (건너뜀 {skipped:,})", file=sys.stderr)
    print("건너뛴 이유: " + ", ".join(f"{k} {v:,}" for k, v in reasons.items()), file=sys.stderr)
    print("word_unit 값: " + ", ".join(f"{k or '(없음)'} {v:,}" for k, v in sorted(units.items(), key=lambda x: -x[1])[:8]),
          file=sys.stderr)
    if not senses and sample is not None:
        print("첫 항목 (형식 확인용):", file=sys.stderr)
        print(json.dumps(sample, ensure_ascii=False)[:1500], file=sys.stderr)
    if seen == 0:
        print("항목을 하나도 못 찾았어요. 파일 형식이 예상과 다를 수 있으니 파일 이름과 앞부분을 알려 주세요.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
