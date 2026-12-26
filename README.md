# Improvement of "What Can Machines Learn, and What Does It Mean for Occupations and the Economy?" (Brynjolfsson, Mitchell and Rock)

AEA Papers and Proceedings 108, pp. 43-47, 2018.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written by the census project from
the paper and the authors' package, that goes from the raters' published answers to the suitability scores of 964 occupations and their correlations with
wages. The scores agree with the paper. The two main correlations do not: -0.04 and 0.17 here, -0.14 and 0.10 in the paper. Everything is in `improved/`.
It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1257/pandp.20181019.
- **The authors' package** (raters' answers, script, readme): openICPSR 114436 V1, https://doi.org/10.3886/E114436V1, free sign-in.
- **O*NET 22.1 and 21.3** (public, CC BY 4.0): https://www.onetcenter.org/dl_files/database/db_22_1_text.zip and
  https://www.onetcenter.org/dl_files/database/db_21_3_text.zip. The second is used only in a test that must fail.
- **BLS Occupational Employment Statistics, May 2016, national table** (public): https://www.bls.gov/oes/special-requests/oesm16nat.zip. The site
  refuses scripts, so download it in a browser.

## Running

Python 3 with pandas, numpy and openpyxl. From `improved/`, with the files placed as `improved/README.md` says:

    python3 code/run_all.py inputs                  # scores, checks and correlations, under a minute
    python3 test/diagnostics.py inputs out          # other readings of the last step
    python3 test/test_wage_step.py inputs           # the last step on a made-up wage table
    python3 test/figure2.py inputs paper.pdf out    # comparison with the printed Figure 2; also needs scipy, PyMuPDF and the paper

## Credit for the table of scores

`improved/out/occupation_scores.tsv` is computed by our code from Brynjolfsson, Mitchell and Rock (2018), openICPSR 114436 V1, whose data are under
CC BY 4.0, and from O*NET 22.1 of the U.S. Department of Labor, Employment and Training Administration, also CC BY 4.0. Both were changed: answers were
filtered and averaged into scores. The authors and the Department of Labor have not reviewed or endorsed it.
