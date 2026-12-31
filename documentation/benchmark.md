# Benchmark

Written by `uv run scripts/benchmark.py --write`; the script says how each number is measured. Best in bold, `–`: the font has no such weight or letters.

## Vietnamese on screen

How much ink, in whole pixels, a letter differs from the one it is most like: `ấ` from `ắ`, `á` or `ẩ`. Mean over all letters; more is easier to read.

| | Vietnam UI Mono | JetBrains Mono | Fira Code | Roboto Mono | Source Code Pro | Geist Mono | IBM Plex Mono |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vietnamese, small letters, Regular, 11 px (pixels) | **2.33** | 1.67 | – | 1.59 | 1.55 | 1.29 | 1.40 |
| Vietnamese, small letters, Regular, 12 px (pixels) | **2.81** | 2.00 | – | 1.91 | 1.90 | 1.53 | 1.66 |
| Vietnamese, small letters, Regular, 13 px (pixels) | **3.65** | 2.46 | – | 2.16 | 2.36 | 1.84 | 2.02 |
| Vietnamese, small letters, Regular, 14 px (pixels) | **3.92** | 2.80 | – | 2.67 | 2.80 | 1.97 | 2.40 |
| Vietnamese, capitals, Regular, 11 px (pixels) | **2.19** | 1.64 | – | 1.62 | 1.38 | 1.28 | 1.41 |
| Vietnamese, capitals, Regular, 12 px (pixels) | **2.72** | 1.99 | – | 1.91 | 1.74 | 1.47 | 1.70 |
| Vietnamese, capitals, Regular, 13 px (pixels) | **3.31** | 2.46 | – | 2.17 | 2.04 | 1.89 | 2.03 |
| Vietnamese, capitals, Regular, 14 px (pixels) | **3.73** | 2.85 | – | 2.66 | 2.45 | 2.15 | 2.40 |
| Vietnamese, small letters, Bold, 11 px (pixels) | **3.13** | 2.18 | – | 2.19 | 2.62 | 1.82 | 2.49 |
| Vietnamese, small letters, Bold, 12 px (pixels) | **3.64** | 2.66 | – | 2.55 | 3.11 | 2.15 | 2.99 |
| Vietnamese, small letters, Bold, 13 px (pixels) | **4.55** | 3.08 | – | 2.99 | 3.70 | 2.60 | 3.54 |
| Vietnamese, small letters, Bold, 14 px (pixels) | **5.14** | 3.69 | – | 3.74 | 4.30 | 3.02 | 4.19 |
| Vietnamese, capitals, Bold, 11 px (pixels) | **2.79** | 2.07 | – | 2.22 | 2.24 | 1.84 | 2.52 |
| Vietnamese, capitals, Bold, 12 px (pixels) | **3.28** | 2.56 | – | 2.62 | 2.70 | 2.14 | 3.04 |
| Vietnamese, capitals, Bold, 13 px (pixels) | **4.17** | 2.96 | – | 3.17 | 3.18 | 2.64 | 3.58 |
| Vietnamese, capitals, Bold, 14 px (pixels) | **4.64** | 3.55 | – | 3.72 | 3.77 | 3.13 | 4.27 |

## Code on screen

The same for the 94 characters of ASCII, then for pairs that are often confused.

| | Vietnam UI Mono | JetBrains Mono | Fira Code | Roboto Mono | Source Code Pro | Geist Mono | IBM Plex Mono |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Code characters, Regular, 11 px (pixels) | **7.01** | 6.72 | 6.54 | 6.42 | 5.90 | 6.64 | 6.09 |
| Code characters, Regular, 12 px (pixels) | **8.52** | 8.16 | 7.96 | 7.82 | 7.31 | 8.02 | 7.44 |
| Code characters, Regular, 13 px (pixels) | **10.15** | 9.78 | 9.60 | 9.33 | 8.73 | 9.73 | 8.93 |
| Code characters, Regular, 14 px (pixels) | **11.95** | 11.44 | 11.23 | 11.08 | 10.34 | 11.31 | 10.52 |
| Look-alikes such as 0O 1lI, Regular, 11 px (pixels) | **7.89** | 7.49 | 7.45 | 7.48 | 6.59 | 7.27 | 6.48 |
| Look-alikes such as 0O 1lI, Regular, 12 px (pixels) | **9.58** | 9.05 | 9.03 | 9.17 | 8.06 | 8.87 | 7.95 |
| Look-alikes such as 0O 1lI, Regular, 13 px (pixels) | **11.38** | 10.88 | 10.96 | 10.84 | 9.73 | 10.67 | 9.58 |
| Look-alikes such as 0O 1lI, Regular, 14 px (pixels) | **13.47** | 12.71 | 12.96 | 12.92 | 11.48 | 12.53 | 11.31 |
| Code characters, Bold, 11 px (pixels) | 8.05 | 7.88 | **8.43** | 7.40 | 7.44 | 7.56 | 7.90 |
| Code characters, Bold, 12 px (pixels) | 9.66 | 9.43 | **10.03** | 8.95 | 8.95 | 9.05 | 9.54 |
| Code characters, Bold, 13 px (pixels) | 11.41 | 11.21 | **11.89** | 10.62 | 10.55 | 10.71 | 11.33 |
| Code characters, Bold, 14 px (pixels) | 13.39 | 13.07 | **13.88** | 12.36 | 12.28 | 12.54 | 13.22 |
| Look-alikes such as 0O 1lI, Bold, 11 px (pixels) | 9.21 | 8.71 | **10.07** | 9.15 | 8.80 | 8.58 | 8.91 |
| Look-alikes such as 0O 1lI, Bold, 12 px (pixels) | 10.98 | 10.42 | **12.01** | 11.07 | 10.61 | 10.34 | 10.74 |
| Look-alikes such as 0O 1lI, Bold, 13 px (pixels) | 13.00 | 12.49 | **14.14** | 13.05 | 12.50 | 12.23 | 12.80 |
| Look-alikes such as 0O 1lI, Bold, 14 px (pixels) | 15.09 | 14.59 | **16.65** | 15.25 | 14.57 | 14.25 | 14.90 |

## An even page

How much the darkness of characters varies: standard deviation over mean. Less is calmer.

| | Vietnam UI Mono | JetBrains Mono | Fira Code | Roboto Mono | Source Code Pro | Geist Mono | IBM Plex Mono |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Spread of darkness, small letters, Light | **0.151** | 0.155 | 0.211 | 0.185 | 0.236 | 0.184 | – |
| Spread of darkness, capitals, Light | **0.177** | 0.186 | 0.243 | 0.205 | 0.211 | 0.213 | – |
| Spread of darkness, figures, Light | **0.124** | 0.139 | 0.227 | 0.213 | 0.180 | 0.199 | – |
| Spread of darkness, small letters, Regular | **0.144** | 0.150 | 0.194 | 0.185 | 0.213 | 0.177 | 0.174 |
| Spread of darkness, capitals, Regular | **0.172** | 0.182 | 0.210 | 0.198 | 0.195 | 0.209 | 0.178 |
| Spread of darkness, figures, Regular | **0.116** | 0.132 | 0.203 | 0.196 | 0.153 | 0.189 | 0.132 |
| Spread of darkness, small letters, Medium | **0.142** | 0.145 | 0.184 | 0.176 | 0.203 | 0.169 | – |
| Spread of darkness, capitals, Medium | **0.168** | 0.169 | 0.186 | 0.182 | 0.182 | 0.190 | – |
| Spread of darkness, figures, Medium | **0.110** | 0.127 | 0.180 | 0.183 | 0.143 | 0.175 | – |
| Spread of darkness, small letters, Bold | **0.139** | 0.141 | 0.171 | 0.171 | 0.183 | 0.157 | 0.158 |
| Spread of darkness, capitals, Bold | 0.160 | 0.161 | 0.166 | 0.174 | **0.156** | 0.169 | 0.157 |
| Spread of darkness, figures, Bold | **0.096** | 0.121 | 0.150 | 0.174 | 0.124 | 0.155 | 0.104 |

## What is in the font

Box drawing is stacked as a terminal does, with cells of whole pixels, at 1x and 2x.

| | Vietnam UI Mono | JetBrains Mono | Fira Code | Roboto Mono | Source Code Pro | Geist Mono | IBM Plex Mono |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vietnamese letters in the font, of 147 | **147** | **147** | 54 | **147** | **147** | 146 | **147** |
| Characters in the font | 1034 | 976 | **1551** | 876 | 1334 | 889 | 930 |
| Code ligatures, of the 139 of JetBrains Mono | **139** | 138 | 131 | 0 | 0 | 0 | 0 |
| Weights | 8 | 8 | 5 | 7 | 8 | **9** | 7 |
| Height of small letters (‰ of the size) | **550** | **550** | 525 | 528 | 478 | 530 | 516 |
| Height of capitals (‰ of the size) | **730** | **730** | 687 | 711 | 660 | 710 | 698 |
| Variable web font, upright (KB) | **69.4** | 69.9 | 103.7 | 102.7 | 87.4 | **69.4** | – |
| Box drawing without a gap, 11 to 18 px, of 16 | **16** | 8 | **16** | 0 | **16** | 11 | 8 |
