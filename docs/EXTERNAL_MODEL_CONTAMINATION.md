# Training-data overlap: Cellpose "nuclei" model vs BBBC039

_Investigated 2026-11-28, before any Cellpose output was evaluated._

## Finding
The Cellpose preprint states that its nuclear training dataset **included BBBC039v1**:

> "We used image set BBBC039v1 [14], which consists of 200 fluorescent images of U2OS with the Hoechst stain.
> Some of these images overlap with the BBBC038v1, so we only used the unique images, which were 157 images in total."
> — Stringer, Michaelos, Pachitariu. *Cellpose: a generalist algorithm for cellular segmentation.* bioRxiv
> 10.1101/2020.02.02.931238 v1 (2020), Methods → "Nucleus data".
> https://www.biorxiv.org/content/10.1101/2020.02.02.931238v1.full-text

The same Methods section says the nuclear dataset (1,139 images) also contains BBBC038v1 (2018 Data Science Bowl),
and the BBBC039 page itself says "A small fraction of the images in this dataset overlap with the BBBC038 collection".
Only 111 of the 1,139 images were held out for testing, and the preprint doesn't say which ones.

## What could not be verified
- The published version (Nature Methods 18, 100–106, 2021; doi:10.1038/s41592-020-01018-x) was not accessible
  (paywalled; not open access in Europe PMC), so it could not be confirmed that it says the same thing.
- It could not be confirmed whether the built-in `nuclei` model shipped in Cellpose 3 (the version used here) was trained on
  exactly this dataset. Current Cellpose documentation describes only the newer SAM-based models.

## Consequence for CytoQuant
- **Algorithm D (Cellpose) must be treated as a possibly contaminated reference.** Some or all of the BBBC039 test
  images may have been in its training data, so its score on this test split is likely optimistic. It does **not**
  measure generalization to unseen images.
- Algorithms A–C never saw test images: A has no parameters, B uses fixed defaults, and C was tuned on the training split only.
- Fair claims: "Cellpose, a pretrained deep-learning model whose published training data included BBBC039, reached X."
  Not fair: "the deep-learning model outperforms classical methods on unseen data."
- A clean comparison would require a nuclear dataset that is not in Cellpose's training set. This is listed as future work.

## Related citation (verified from the PubMed listing)
Caicedo JC, Roth J, Goodman A, Becker T, Karhohs KW, Broisin M, Molnar C, McQuin C, Singh S, Theis FJ, Carpenter AE.
Evaluation of Deep Learning Strategies for Nucleus Segmentation in Fluorescence Images. *Cytometry A.* 2019;95(9):952–965.
doi:10.1002/cyto.a.23863. PMID 31313519.
