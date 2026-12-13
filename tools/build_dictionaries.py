#!/usr/bin/env python3
"""찰칵 기본 사전 만들기.

입력: wordfreq 패키지의 빈도 데이터 (CC BY-SA 4.0, 상업적 이용 가능, 출처 표시·동일조건)
출력: ios/ChalkakCore/Sources/ChalkakCore/Resources/{ko,en}.tsv
      한 줄에 "단어<TAB>빈도(10억 단어당 횟수, 정수)", 빈도 높은 순.

사용법:
    pip download --no-deps wordfreq==3.1.1 -d /tmp/wf
    pip install msgpack
    python3 tools/build_dictionaries.py /tmp/wf/wordfreq-3.1.1-py3-none-any.whl

출력 파일도 CC BY-SA 4.0 이다 (docs/dictionary-licenses.md).
"""
import gzip
import io
import re
import sys
import zipfile
from pathlib import Path

import msgpack

OUT = Path(__file__).resolve().parent.parent / "ios/ChalkakCore/Sources/ChalkakCore/Resources"

HANGUL = re.compile(r"^[가-힣]{1,10}$")
ENGLISH = re.compile(r"^[a-z]+(?:'[a-z]+)?$")


def load(whl: zipfile.ZipFile, name: str):
    data = msgpack.unpackb(gzip.decompress(whl.read(f"wordfreq/data/{name}.msgpack.gz")), raw=False)
    header, buckets = data[0], data[1:]
    assert header.get("format") == "cB", header
    for i, bucket in enumerate(buckets):
        per_billion = round(10 ** (-i / 100) * 1e9)
        for word in bucket:
            yield word, per_billion


def write(name: str, rows):
    path = OUT / f"{name}.tsv"
    with path.open("w", encoding="utf-8") as f:
        for word, freq in rows:
            f.write(f"{word}\t{freq}\n")
    print(f"{path.relative_to(OUT.parent.parent.parent.parent.parent)}: {len(rows)} words, {path.stat().st_size // 1024} KB")


def main(whl_path: str):
    with zipfile.ZipFile(whl_path) as whl:
        # 한국어: wordfreq는 형태소 단위(예: 학교 / 에서)로 나뉘어 있다. 교정 엔진이 조각을 이어 붙여 어절을 만든다.
        ko = [(w, f) for w, f in load(whl, "small_ko") if HANGUL.match(w) and f >= 1]
        write("ko", ko)
        # 영어: 상위 60,000 단어 (소문자, 아포스트로피 하나까지)
        en = []
        seen = set()
        for w, f in load(whl, "large_en"):
            if ENGLISH.match(w) and w not in seen and f >= 1:
                seen.add(w)
                en.append((w, f))
            if len(en) >= 60000:
                break
        write("en", en)


if __name__ == "__main__":
    main(sys.argv[1])
