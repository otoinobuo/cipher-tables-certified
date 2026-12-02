# Published values compared against

## Ballet (Bellini et al., "More Brisés in Ballet: Extending Differential and Linear Cryptanalysis", SAC 2026)

Source used for the tables: SAC 2026 pre-proceedings version,
https://sacworkshop.org/SAC26/preproceedings/SAC2026_1-final53.pdf (retrieved 2026-11-27).
Table 5 (Ballet-128/128, single-key differential) is on page 24 and Table 6 (Ballet-256/256) on page 25 of that PDF.
The same paper is ePrint 2026/501, which has three revisions; we did not compare against each revision.

| Cipher | Rounds | Published weight | Status in the table | Ours |
|---|---|---|---|---|
| 128/128 | 3, 4, 5, 6, 7 | 2, 6, 10, 19, 26 | optimal | the window bounds B3..B7 we use; each proved again (window lemmas) |
| 128/128 | 8 | 37 | optimal | 37, certified |
| 128/128 | 10, 11 | 57, 64 | upper bound | unchanged |
| 128/128 | 12, 13, 14 | 75, 84, 91 | upper bound | 73, 78, 90 |
| 128/128 | 15 | 105 (pre-proceedings); 100 in the authors' SAC 2026 slides | upper bound | 98 |
| 128/128 | 16 | 127 | upper bound | 106 |
| 256/256 | 3, 4, 5, 6, 7 | 2, 6, 10, 19, 26 | optimal | the same window bounds, proved again in the 256-bit model |
| 256/256 | 8 | 38 | optimal | 38, certified |
| 256/256 | 9, 10 | 48, 58 | upper bound | unchanged |
| 256/256 | 11–16 | 66, 79, 89, 102, 141, 153 | upper bound | 65, 78, 88, 100, 114, 130 |

Slides: https://sacworkshop.org/SAC26/talks/53-1.pdf, slide 10 ("Differential distinguishers Ballet-128"):
15 rounds "≥2^-100, time cutoff = 3.5d". The other 128/128 rows on that slide match Table 5.
The authors' repository https://github.com/Crypto-TII/claasping_ballet (last push 2026-04-20) contains
further characteristics, some of which our upper bounds are built from (see `ballet/upper-bounds/provenance.txt`).

## SPEEDY-192 (Yu, Zhang, Zhang, Zhou, "Differential Cryptanalysis of SPEEDY: Revised Security Evaluation and Improved Key Recovery Attack", ePrint 2026/2746)

| Quantity | Published | Where | Ours |
|---|---|---|---|
| min. active S-boxes, 2 rounds | 13 | Table 1 | 13, certified |
| min. active S-boxes, 3 rounds | 23 | Table 1; characteristic in Table 15 | 23, certified |
| min. active S-boxes, 4 rounds | [33, 34] | Table 1 and text of Section 1; characteristic with 34 in Table 16 | 34, certified |
| min. active S-boxes, 5 rounds | 45 | Table 1 | in progress, no claim |
| best 3-round characteristic | 2^-76.15 (P_BEST), upper bound P_UB = 2^-75 | Table 1; characteristic in Table 18; P_UB defined in Section 3 (Algorithm 3) | 2^-76.15 is optimal |
