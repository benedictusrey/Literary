# Full-Paper Benchmark: Wood Density and Moisture from Images

This benchmark runs Literary's `rewrite` mode on a complete research article instead of a short test draft. The target is the article format of *Nature Communications*.

The source is Hartanto et al., *Information Processing in Agriculture* 13 (2026) 358-372, [doi:10.1016/j.inpa.2025.11.008](https://doi.org/10.1016/j.inpa.2025.11.008). It is open access under [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/), which does not allow sharing adapted versions. This folder therefore holds the measurements and scripts only.

## Results

| Measure | Before | After |
| :--- | :---: | :---: |
| Writing dimensions that pass, of 5 | 0 | 4 |
| Passages flagged for revision | 45 | 0 |
| Passages with long dashes, which Literary avoids | 8 | 0 |
| Open requests to the authors | 0 | 2 |
| Words | 8,273 | 3,628 |
| Variation in sentence length (standard deviation, words) | 10.3 | 8.19 |
| Word overlap between neighboring sentences | 0.68 | 0.6 |

Word counts cover the abstract through the closing statements, without captions, tables, or references. The last two measures fell: the rewrite varies sentence length less, and neighboring sentences share fewer words.

## Fit to the journal's guidelines

| Item | Before | After | Guideline |
| :--- | :---: | :---: | :---: |
| Title, words | 20 | 12 | 15 |
| Abstract, words | 165 | 189 | 200 |
| Main text, words | 5,191 | 2,183 | 5,000 |
| Methods, words | 2,732 | 1,105 | 3,000 |
| Figures and tables | 12 | 10 | 10 |
| References | 28 | 28 | 70 |

The guidelines come from the [journal's article page](https://www.nature.com/ncomms/submit/article), checked on January 1, 2027. The rewrite also moves Methods to the end, separates Results from Discussion, and places two tables in the supplement.

## What was kept

- **References and tables:** identical in both versions, and all 28 references are still cited.
- **Numbers:** none was added. The scorer allows for one change of number format and one rounded range that the rewrite gives as exact values.
- **Cautious wording:** the rewrite uses fewer hedges because it repeats itself less. This needs a human check, because the scorer does not test it.

## What stays open

Two `[DATA NEEDED]` requests remain in the rewrite. They mark information that the target format calls for and only the authors can supply, so the evidence dimension does not pass until the authors answer them.

## Use it before a release

You need the two manuscripts, `before.md` and `after.md`, in `benchmarks/wood-imaging/local/`. Git ignores that folder. Ask the new version of Literary to rewrite `before.md` for *Nature Communications*, save the result, and score it:

```bash
python benchmarks/wood-imaging/score.py path/to/candidate.md
```

The command fails if a number or citation is lost or invented, if a table or reference changes, if a request for missing data disappears, if a guideline is exceeded, or if the draft scores below the results above. The test suite repeats the check on the stored rewrite and skips it when the manuscripts are absent.

A pass does not prove that the meaning survived. Read the candidate against the original before you release.

To build the before, after, and tracked-changes Word files in the article's two-column layout, run `python benchmarks/wood-imaging/build_docx.py`. It needs pandoc and the lxml package, and the tracked-changes file also needs Microsoft Word.

## Limits

This is one paper in one field, and the rewrite was written and checked during development of the skill. No independent reviewer has assessed it. The published article was not written with Literary, and the rewrite has not been submitted to *Nature Communications* or any other journal.
