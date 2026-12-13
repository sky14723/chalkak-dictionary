#!/usr/bin/env python3
"""extract_opendict.py 결과(opendict-words.tsv)로 키보드 사전 파일 두 개를 만든다.

- ko-opendict.tsv : 후보로 추천할 단어 (명사·부사 등, 2~5글자, 뜻 갈래 2개 이상, 기본 사전에 없는 말).
                    빈도 자료가 없으므로 기본 사전 최저 빈도보다 낮게 둔다 (흔한 말이 늘 앞에 오게).
- ko-known.bin    : 우리말샘 모든 단어의 64비트 해시(FNV-1a, UTF-8) 정렬 배열 (리틀 엔디언).
                    추천에는 안 쓰고 "있는 말이니 자동 교정으로 바꾸지 않기"에만 쓴다. 단어 하나에 8바이트.

출처: 국립국어원 우리말샘 (CC BY-SA 2.0 KR). 만든 파일도 CC BY-SA 로 배포한다.

사용법: python3 tools/opendict/build_resources.py opendict-words.tsv
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "../../ios/ChalkakCore/Sources/ChalkakCore/Resources")
CANDIDATE_POS = {"명사", "부사", "감탄사", "대명사", "관형사", "수사", "관·명", "감·명", "수·관", "명·부", "관·감", "의존 명사"}


def fnv1a64(s):
    h = 0xCBF29CE484222325
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def main(path):
    base = {}
    with open(os.path.join(RES, "ko.tsv"), encoding="utf-8") as f:
        for line in f:
            w, freq = line.rstrip("\n").split("\t")
            base[w] = float(freq)
    min_base = min(base.values())

    words, candidates = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            w, pos, senses = line.rstrip("\n").split("\t")
            words.append(w)
            senses = int(senses)
            if pos in CANDIDATE_POS and 2 <= len(w) <= 5 and senses >= 2 and w not in base:
                # 뜻 갈래가 많을수록 조금 더 (최대도 기본 사전 최저 빈도의 절반)
                freq = round(min_base * 0.5 * min(senses, 6) / 6)
                candidates.append((w, freq))

    with open(os.path.join(RES, "ko-opendict.tsv"), "w", encoding="utf-8") as out:
        for w, freq in sorted(candidates):
            out.write(f"{w}\t{freq}\n")
    hashes = sorted(set(fnv1a64(w) for w in words))
    with open(os.path.join(RES, "ko-known.bin"), "wb") as out:
        out.write(struct.pack(f"<{len(hashes)}Q", *hashes))
    print(f"후보 {len(candidates):,}개 → ko-opendict.tsv, 있는 말 {len(hashes):,}개 → ko-known.bin ({len(hashes) * 8 / 1e6:.1f}MB)")


if __name__ == "__main__":
    main(sys.argv[1])
