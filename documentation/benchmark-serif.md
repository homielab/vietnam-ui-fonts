# Benchmark of the serif

Written by `uv run scripts/benchmark_text.py serif --write`. Best in bold. In pixels: how much ink a letter differs from the one it is most like, mean over all letters.

| | Vietnam UI Serif | Literata | Source Serif 4 | Noto Serif | Newsreader | EB Garamond | Alegreya |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vietnamese letters in the font, of 147 | **147** | **147** | **147** | **147** | **147** | **147** | **147** |
| Characters in the font | 1203 | 1163 | 918 | **2965** | 564 | 2091 | 1254 |
| Weights | 8 | 8 | 8 | **9** | 7 | 5 | 6 |
| Drawn for small text and for titles | yes | yes | yes | no | yes | no | no |
| Height of small letters (‰ of the size) | 530 | 507 | 475 | **536** | 426 | 400 | 452 |
| Vietnamese pairs that touch, Regular, of 5976 | **0** | 7 | 6 | 11 | 6 | 67 | 73 |
| Vietnamese, small letters, Regular, 12 px (pixels) | **2.80** | 2.25 | 2.19 | 1.95 | 1.96 | 1.55 | 1.59 |
| Vietnamese, small letters, Regular, 13 px (pixels) | **3.27** | 2.76 | 2.58 | 2.25 | 2.26 | 1.81 | 1.93 |
| Vietnamese, small letters, Regular, 14 px (pixels) | **3.88** | 3.17 | 2.92 | 2.71 | 2.63 | 2.20 | 2.26 |
| Vietnamese, small letters, Regular, 16 px (pixels) | **5.16** | 4.33 | 3.75 | 3.55 | 3.43 | 2.93 | 2.98 |
| Vietnamese, small letters, Regular, 18 px (pixels) | **6.50** | 5.32 | 4.77 | 4.47 | 4.05 | 3.67 | 3.75 |
| Vietnamese, small letters, Regular, 20 px (pixels) | **8.36** | 6.57 | 5.53 | 5.62 | 5.01 | 4.72 | 4.76 |
| Vietnamese, capitals, Regular, 12 px (pixels) | **2.73** | 2.24 | 1.84 | 1.96 | 1.85 | 1.45 | 1.58 |
| Vietnamese, capitals, Regular, 13 px (pixels) | **3.08** | 2.77 | 2.24 | 2.32 | 2.13 | 1.71 | 1.89 |
| Vietnamese, capitals, Regular, 14 px (pixels) | **3.75** | 3.14 | 2.63 | 2.71 | 2.38 | 1.96 | 2.23 |
| Vietnamese, capitals, Regular, 16 px (pixels) | **4.91** | 4.23 | 3.30 | 3.59 | 2.86 | 2.79 | 3.03 |
| Vietnamese, capitals, Regular, 18 px (pixels) | **6.17** | 5.34 | 4.14 | 4.53 | 3.38 | 3.49 | 3.84 |
| Vietnamese, capitals, Regular, 20 px (pixels) | **7.80** | 6.42 | 4.99 | 5.78 | 4.24 | 4.47 | 4.73 |
| Vietnamese pairs that touch, Bold, of 5976 | **0** | 14 | 10 | 21 | 24 | 104 | 156 |
| Vietnamese, small letters, Bold, 12 px (pixels) | **4.54** | 3.67 | 2.95 | 2.66 | 2.70 | 2.38 | 2.65 |
| Vietnamese, small letters, Bold, 13 px (pixels) | **5.19** | 4.29 | 3.40 | 3.10 | 3.14 | 2.82 | 3.17 |
| Vietnamese, small letters, Bold, 14 px (pixels) | **6.11** | 4.98 | 3.99 | 3.67 | 3.53 | 3.35 | 3.71 |
| Vietnamese, small letters, Bold, 16 px (pixels) | **8.00** | 6.70 | 5.27 | 4.97 | 4.47 | 4.45 | 4.87 |
| Vietnamese, small letters, Bold, 18 px (pixels) | **10.44** | 8.28 | 6.72 | 6.44 | 5.32 | 5.73 | 6.29 |
| Vietnamese, small letters, Bold, 20 px (pixels) | **12.61** | 10.16 | 8.27 | 7.71 | 6.69 | 7.17 | 7.62 |
| Vietnamese, capitals, Bold, 12 px (pixels) | **4.39** | 3.72 | 2.86 | 2.69 | 2.48 | 2.23 | 2.66 |
| Vietnamese, capitals, Bold, 13 px (pixels) | **5.05** | 4.29 | 3.36 | 3.18 | 2.86 | 2.70 | 3.18 |
| Vietnamese, capitals, Bold, 14 px (pixels) | **5.86** | 4.97 | 3.97 | 3.82 | 3.16 | 3.14 | 3.69 |
| Vietnamese, capitals, Bold, 16 px (pixels) | **7.66** | 6.54 | 5.08 | 5.04 | 3.97 | 4.19 | 4.80 |
| Vietnamese, capitals, Bold, 18 px (pixels) | **9.79** | 8.29 | 6.36 | 6.51 | 4.43 | 5.38 | 6.06 |
| Vietnamese, capitals, Bold, 20 px (pixels) | **12.08** | 10.08 | 7.54 | 7.66 | 5.67 | 6.78 | 7.59 |
