# 찰칵 키보드 사전 데이터

[찰칵](https://github.com/sky14723/chalkak) 키보드 앱에 들어 있는 사전 파일과, 그 파일을 만든 방법입니다.
CC BY-SA 라이선스 조건에 따라 앱에 넣은 사전 데이터를 누구나 받을 수 있게 여기 공개합니다.

## 파일

| 파일 | 내용 | 원본 | 라이선스 |
|---|---|---|---|
| `ko/ko.tsv` | 한국어 단어와 빈도 (단어 `\t` 10억 단어당 빈도) | [wordfreq](https://github.com/rspeer/wordfreq) 3.1.1 `small_ko` | CC BY-SA 4.0 |
| `en/en.tsv` | 영어 단어와 빈도, 상위 6만 개 | wordfreq 3.1.1 `large_en` | CC BY-SA 4.0 |
| `ko/opendict-words.tsv` | 우리말샘 표제어 중 단어 419,210개 (단어 `\t` 품사 `\t` 뜻 갈래 수) | [국립국어원 우리말샘](https://opendict.korean.go.kr) (2026-12-13 내려받음) | CC BY-SA 2.0 KR |
| `ko/ko-opendict.tsv` | 위 목록 중 추천용 45,343개 (명사·부사 등, 2~5글자, 뜻 갈래 2개 이상, `ko.tsv`에 없는 말)와 앱에서 쓰는 빈도 | 우리말샘 | CC BY-SA 2.0 KR |
| `ko/ko-known.bin` | `opendict-words.tsv` 모든 단어의 64비트 FNV-1a 해시(UTF-8), 정렬된 리틀 엔디언 UInt64 배열 | 우리말샘 | CC BY-SA 2.0 KR |

- 우리말샘에서 뺀 것: 구·관용구·속담(띄어 쓴 말), 방언·옛말·북한어만 있는 말, 뜻풀이와 예문(단어만 씀).
- wordfreq 데이터는 Google Books Ngrams, Wikipedia, OpenSubtitles, Reddit 등 여러 출처를 모은 것입니다.

## 만드는 방법

`tools/` 의 스크립트는 찰칵 앱 저장소의 것과 같습니다 (경로는 앱 저장소 기준).

1. `tools/build_dictionaries.py` : wordfreq 에서 `ko.tsv`, `en.tsv`
2. 우리말샘 로그인 → 사전 내려받기 → 전체 내려받기(XML 또는 JSON)
3. `python3 tools/opendict/extract_opendict.py <내려받은 폴더나 zip> -o opendict-words.tsv`
4. `python3 tools/opendict/build_resources.py opendict-words.tsv` : `ko-opendict.tsv`, `ko-known.bin`

## 라이선스

이 저장소의 **데이터 파일**은 원본 조건을 그대로 따릅니다 (자세한 것은 `LICENSE`).

- wordfreq 파생(`ko.tsv`, `en.tsv`): CC BY-SA 4.0
- 우리말샘 파생(`opendict-words.tsv`, `ko-opendict.tsv`, `ko-known.bin`): CC BY-SA 2.0 KR

출처 표시: "국립국어원 우리말샘", "wordfreq by Robyn Speer and contributors".
