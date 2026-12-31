# Benchmark of the sans

Written by `uv run scripts/benchmark_text.py sans --write`. Best in bold. In pixels: how much ink a letter differs from the one it is most like, mean over all letters.

| | Vietnam UI Sans | Be Vietnam Pro | Inter | Roboto | Open Sans | Noto Sans | Montserrat |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vietnamese letters in the font, of 147 | **147** | **147** | **147** | **147** | **147** | **147** | **147** |
| Characters in the font | 576 | 459 | 2849 | 927 | 1010 | **3094** | 1312 |
| Weights | **9** | **9** | **9** | **9** | 6 | **9** | **9** |
| Drawn for small text and for titles | no | no | yes | no | no | no | no |
| Height of small letters (‰ of the size) | 530 | 530 | **546** | 528 | 535 | 536 | 517 |
| Vietnamese pairs that touch, Regular, of 5976 | **0** | **0** | **0** | 116 | 44 | 58 | 35 |
| Vietnamese, small letters, Regular, 12 px (pixels) | 2.26 | **2.41** | 1.53 | 1.59 | 1.58 | 1.80 | 1.31 |
| Vietnamese, small letters, Regular, 13 px (pixels) | **2.81** | 2.72 | 1.89 | 1.89 | 1.86 | 2.13 | 1.58 |
| Vietnamese, small letters, Regular, 14 px (pixels) | **3.40** | 3.21 | 2.21 | 2.21 | 2.24 | 2.50 | 1.87 |
| Vietnamese, small letters, Regular, 16 px (pixels) | **4.50** | 4.30 | 2.84 | 2.97 | 2.99 | 3.47 | 2.51 |
| Vietnamese, small letters, Regular, 18 px (pixels) | **5.81** | 5.53 | 3.80 | 3.84 | 3.83 | 4.38 | 3.25 |
| Vietnamese, small letters, Regular, 20 px (pixels) | **7.28** | 6.90 | 4.45 | 4.83 | 4.83 | 5.37 | 4.09 |
| Vietnamese, capitals, Regular, 12 px (pixels) | **2.59** | 2.35 | 1.68 | 1.61 | 1.64 | 1.98 | 1.34 |
| Vietnamese, capitals, Regular, 13 px (pixels) | **2.91** | 2.79 | 1.91 | 1.92 | 1.96 | 2.41 | 1.59 |
| Vietnamese, capitals, Regular, 14 px (pixels) | **3.51** | 3.29 | 2.27 | 2.26 | 2.33 | 2.76 | 1.88 |
| Vietnamese, capitals, Regular, 16 px (pixels) | **4.76** | 4.39 | 3.07 | 3.02 | 3.12 | 3.79 | 2.52 |
| Vietnamese, capitals, Regular, 18 px (pixels) | **5.99** | 5.64 | 3.89 | 3.93 | 4.00 | 4.79 | 3.24 |
| Vietnamese, capitals, Regular, 20 px (pixels) | **7.45** | 7.03 | 4.87 | 4.93 | 5.00 | 5.90 | 4.06 |
| Vietnamese pairs that touch, Bold, of 5976 | **0** | 13 | 8 | 228 | 101 | 87 | 70 |
| Vietnamese, small letters, Bold, 12 px (pixels) | **3.23** | 3.14 | 2.16 | 2.27 | 2.84 | 2.91 | 2.87 |
| Vietnamese, small letters, Bold, 13 px (pixels) | **3.77** | 3.67 | 2.51 | 2.69 | 3.30 | 3.36 | 3.42 |
| Vietnamese, small letters, Bold, 14 px (pixels) | **4.46** | 4.29 | 3.12 | 3.13 | 3.89 | 4.06 | 4.01 |
| Vietnamese, small letters, Bold, 16 px (pixels) | **5.94** | 5.71 | 3.95 | 4.17 | 5.16 | 5.27 | 5.32 |
| Vietnamese, small letters, Bold, 18 px (pixels) | **7.56** | 7.31 | 5.10 | 5.38 | 6.65 | 6.67 | 6.81 |
| Vietnamese, small letters, Bold, 20 px (pixels) | **9.49** | 9.10 | 6.29 | 6.66 | 8.21 | 8.65 | 8.47 |
| Vietnamese, capitals, Bold, 12 px (pixels) | **3.49** | 3.16 | 2.28 | 2.37 | 2.84 | 3.07 | 2.94 |
| Vietnamese, capitals, Bold, 13 px (pixels) | **4.03** | 3.70 | 2.57 | 2.78 | 3.39 | 3.54 | 3.50 |
| Vietnamese, capitals, Bold, 14 px (pixels) | **4.59** | 4.33 | 3.16 | 3.30 | 4.01 | 4.24 | 4.09 |
| Vietnamese, capitals, Bold, 16 px (pixels) | **6.25** | 5.77 | 4.16 | 4.35 | 5.27 | 5.67 | 5.41 |
| Vietnamese, capitals, Bold, 18 px (pixels) | **7.80** | 7.37 | 5.17 | 5.60 | 6.77 | 7.05 | 6.90 |
| Vietnamese, capitals, Bold, 20 px (pixels) | **9.50** | 9.17 | 6.66 | 6.96 | 8.44 | 9.08 | 8.57 |
