# flaky-hunter benchmarks

Produced by `python benchmarks/run.py` on Windows 11 / Python 3.12.13; generated 2026-12-23T06:18:07Z.

| corpus | runs | results | tests | flaky | analyse (s) | results/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| example-40x25 | 40 | 1,000 | 25 | 4 | 0.0182 | 54,892 |
| medium-200x25 | 200 | 5,000 | 25 | 4 | 0.0831 | 60,200 |
| large-1000x25 | 1000 | 25,000 | 25 | 3 | 0.4660 | 53,648 |

## Raw CI log fallback

| result lines | file (MB) | tests | analyse (s) | results/s |
| ---: | ---: | ---: | ---: | ---: |
| 50,000 | 2.6 | 120 | 0.3133 | 159,583 |
| 100,000 | 5.2 | 120 | 0.6617 | 151,136 |

## Report rendering (25-test example corpus)

| format | seconds |
| --- | ---: |
| JSON | 0.0010 |
| Markdown | 0.0001 |
| HTML | 0.0006 |

Analyse time includes reading the files from disk, parsing, scoring, signature clustering and correlation detection. Reports render from an already-computed analysis.
