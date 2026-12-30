# Improvement report: What can machines learn, and what does it mean for occupations and the economy?

| | |
|---|---|
| Study | What Can Machines Learn, and What Does It Mean for Occupations and the Economy? |
| Authors | Erik Brynjolfsson, Tom Mitchell and Daniel Rock, 2018 |
| Version used | AEA Papers and Proceedings 108, pp. 43-47, https://doi.org/10.1257/pandp.20181019 |
| Census score before | 3 of 6: a data table that the script reads is not in the package, and the O*NET release is not named |
| Census score after | 4 of 6: code written by the census project runs from the published answers and public tables, and the main numbers do not come out; mark "our code" |
| Date | 25 December 2026 |
| Done by | Claude Opus 5.6 (search, code, checks, report, and a second check by a separate agent), under the census project's improvement protocol |
| Cost | 3.49 dollars at API list prices: 1.58 for the searches, the code and its checks and 1.91 for the second check and this repository |

## 1. Summary
The published package holds the raw answers of the raters, but its script needs a data table that is not there, and the O*NET release is not named. We wrote new code, identified the release and ran
the whole chain. The scores of activities, tasks and occupations agree with the paper (40 of 43 checks), but the main output does not: the correlation of an occupation's score with its wage percentile is
-0.04 here and -0.14 in the paper, and with its wage bill percentile 0.17 here and 0.10 in the paper. The paper calls its two numbers "very low", and ours are low too.
The gap comes at least in part from which occupations enter: the printed Figure 2 shows about 520 to 540 of them, and the join gives 761. The paper and the package do not say which ones enter.

## 2. What the authors published
- openICPSR 114436 (https://doi.org/10.3886/E114436V1): two files with the answers of the raters, the rubric, a readme and one Python 2 script. A download needs a free sign-in.
- The script reads a table with job descriptions and growth projections that is not in the package. The readme names the O*NET file "Task Statements" for it, and that file has no such columns.
- As downloaded, the script also stops at its indentation, before any computation. It holds no command that computes the correlations.
- Searched on 25 December 2026: GitHub repositories and code (no repository of the authors; other researchers' projects cite the script), and DataCite (only the same package).

## 3. What was improved
- `code/sml.py` and `code/run_all.py`: new Python 3 code, written from the readme and the script. It goes from the raters' answers to the scores and on to the correlations.
- The O*NET release. Releases 20.1 to 22.2 were compared on counts, before any score was computed. Only 22.0, 22.1 and 22.2 give the paper's 18,156 tasks and 964 occupations, and only they hold every
  task text of the authors' files word for word. The files used are identical in these three releases.
- The missing job data file is not needed. It only adds columns that enter none of the results checked here.
- `test/test_wage_step.py`: a test of the last step on a made-up wage table. It says nothing about the result of the paper.

## 4. How it was checked
All choices and match rules were written down before any score was computed (`log/frozen.txt`). Results are in `out/checks.txt`.

| Check | Ours | Paper | Result |
|---|---|---|---|
| Mean score of occupations | 3.4656 | 3.466 | passed |
| Mean within-occupation standard deviation | 0.5960 | 0.596 | passed |
| Task percentiles 90, 75, 50 (written in the authors' script) | 3.85, 3.675, 3.45 | 3.85, 3.675, 3.45 | passed, exact |
| Table 2, five lowest and five highest occupations | same names, order and scores | | passed, 10 of 10 |
| Table 1, 21 values | 18 equal at the printed digits | | 3 misses, below |
| Counts in the text: activities, tasks, occupations | 2,069, 18,156, 964 | 2,069, 18,156, 964 | passed |
| Correlation of the score with the wage percentile (main) | -0.044 | -0.14 | falls short |
| Correlation of the score with the wage bill percentile (main) | 0.166 | 0.10 | falls short |
| Correlation of the within-occupation spread with the wage percentile | 0.189 | 0.17 | falls short |
| Correlation of the within-occupation spread with the wage bill percentile | 0.111 | 0.002 | falls short |

The match rule for the correlations was that they round to the two printed digits. They rest on 761 occupations that have a score and a median wage.

**What we know about the miss.** A second code, written by another agent before it saw ours, gives the same four correlations and the same 964 occupation scores. The last step follows the authors' script line by
line. After the result was known we tried five other readings of the last step (`out/diagnostics.tsv`): rank correlations, logs in place of percentiles, weights by employment, one point for each O*NET
occupation, and another measure of the spread. None gives the printed pair; the first correlation stays between -0.01 and -0.04.

The second check then compared our 761 occupations with the dots of the printed Figure 2 (`test/figure2.py`, `out/figure2.txt`), also after the result was known:
- The isolated dots lie at our scores within 0.002 (for example 3.134, 3.148, 3.203 and 3.897). As far as these dots show, the scores behind the figure are the ones we compute.
- The red area of the two panels is that of about 520 and 540 occupations, not 761. This is an estimate, since dots overlap.
- 34 of our occupations lie inside the axes with a score below 3.27 or above 3.73, where dots overlap little. For 18 of them there is no dot at their score within 7 percentile points, in one panel or both.
  For 11 of the 18 there is none at any percentile, for example stonemasons, historians and epidemiologists.
- The correlation over the red pixels is -0.11 and 0.10 in the printed panels, and -0.03 and 0.15 when our 761 occupations are drawn the same way.

So the printed figure, and most likely the printed numbers, rest on a smaller set of occupations. We could not find the rule that selects it, and we did not search for a selection that gives the printed numbers. The main result stays as it was.

**Table 1.** Three values miss. The 75th percentile of occupations is 3.54 against the printed 3.50. The table counts 966 occupations and 19,612 tasks, and the text of the paper 964 and 18,156, which is
what we find. The two counts were named as expected misses before the run. The percentile was not. The second code
gives 3.54 too, and no error was found in the occupation step: no task has a blank item, so no weight is lost. The gap in this value is not explained.

Five wrong variants were run on purpose (questions 22 and 23 not reversed, means for medians, no filter on understanding, four data questions for their maximum, O*NET 21.3). Each one breaks checks.
The run from a clean copy gives identical files. An error planted in the second check
(equal weights in place of O*NET importance) made nine more checks fail. A stop with a clear message follows when an input is missing.

## 5. What it does not do
- It does not give the printed correlations. It shows that fewer occupations enter the printed figure, but not which rule leaves the others out.
- It does not collect ratings again. The raters' answers are those that the authors published.
- It does not redraw Figures 1 and 2.
- It does not run the authors' script.

## 6. Choices the paper does not state
All are in `out/choices.tsv`. The ones that matter:
- The within-occupation standard deviation follows the script: the variance of each of the twenty items, averaged. The readme's words describe the spread of the finished task scores, which is 0.280, not 0.596.
- Correlations are Pearson and unweighted, over 6-digit occupations.

## 7. How to get the data
- Raters' answers and script: openICPSR 114436 V1, free sign-in, into `inputs/package/`.
- O*NET 22.1 and 21.3 (the second only for a test), text files, from https://www.onetcenter.org/db_releases.html, into `inputs/onet/` as `db_22_1_text.zip` and `db_21_3_text.zip`.
- BLS Occupational Employment Statistics, May 2016, national table: https://www.bls.gov/oes/special-requests/oesm16nat.zip. The site refuses scripts, so a person has to download it. Put `national_M2016_dl.xlsx` in `inputs/bls/`.
This repository holds no input data. Hashes are in `inputs/SOURCES.tsv`. The package states the licence CC BY 4.0 for its data, and O*NET is CC BY 4.0 too, so our table of occupation scores
(`out/occupation_scores.tsv`) is given here with this credit: derived from Brynjolfsson, Mitchell and Rock (2018), openICPSR 114436 V1, and O*NET 22.1.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and openpyxl 3.1. The last command also needs scipy, PyMuPDF and the PDF of the published paper.
From the folder `improved/`:

    python3 code/run_all.py inputs
    python3 test/diagnostics.py inputs out
    python3 test/test_wage_step.py inputs
    python3 test/figure2.py inputs paper.pdf out

The run takes under a minute.

## 9. Files
- `code/`: the code, and `targets.tsv` with the printed values and their place in the paper.
- `out/`: checks, choices, counts, the other readings, the comparison with Figure 2, and our occupation scores.
- `test/`: the test of the wage step, and the other readings and the comparison with Figure 2, both made after the result was known. `log/`: the choices written before the run.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 4 of 6, does not change.
