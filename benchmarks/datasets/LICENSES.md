# Dataset provenance and licenses

Verified 2026-11-23, before downloading data. `sources.json` pins upstream commit
URLs and SHA-256 bytes; downloaded files stay in gitignored `data/`. Cite authors
when sharing aggregate results. No dataset text is redistributed here.

| Dataset | Source and attribution | License evidence | Decision |
|---|---|---|---|
| Banking77 | [PolyAI, Casanueva et al. (2020), Efficient Intent Detection with Dual Sentence Encoders](https://github.com/PolyAI-LDN/task-specific-datasets) | [CC BY 4.0](https://github.com/PolyAI-LDN/task-specific-datasets/blob/57ec275d8078af65b7731c2a98be812d844a6d6b/LICENSE) | Enabled; retain attribution |
| CLINC150, including OOS | [Larson et al. (2019), An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction](https://github.com/clinc/oos-eval) | [CC BY 3.0](https://github.com/clinc/oos-eval/blob/828f8093932c8fe6ca7936c3d2e52903b1c523de/LICENSE) | Enabled; retain attribution |
| AG News | [Dataset card](https://huggingface.co/datasets/fancyzhx/ag_news) | Card explicitly says `unknown` | Skipped; loader fails closed pending explicit dataset rights |

Split policy: official train/test; CLINC validation unused; official OOS train
and test appended. Remove train inputs overlapping test after lowercase,
punctuation-to-spaces and whitespace normalization. Shuffle each split with a
fixed seed. This normalization is for benchmark leakage prevention; artifact
normalization is owned and versioned by the core library.

## Round two: SMS spam and sentiment (verified 2026-11-24)

- **SMS Spam Collection**: Almeida & Hidalgo (2011), UCI DOI
  [10.24432/C5CC84](https://doi.org/10.24432/C5CC84).
  [Official license](https://archive.ics.uci.edu/dataset/228/sms+spam+collection):
  CC BY 4.0, permits use/adaptation with attribution. Archive bytes pinned in
  sources.json (SHA-256 `1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3`).
- **Sentiment Labelled Sentences**: Dimitrios Kotzias (2015), UCI DOI
  [10.24432/C57604](https://doi.org/10.24432/C57604).
  [Official license](https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences):
  CC BY 4.0, attribution required. Includes Amazon cell-phone, IMDb and Yelp
  sentence subsets. Archive SHA-256
  `afc26626d710899948693e1a61405dce197f57ffa719fa1130d346b4cc095343`.

Neither has an official train/test split. We remove duplicate identical pairs
and all contradictory identical-text labels, shuffle with fixed seed 2718 and
use 80% train / 20% test; remove normalized train/test overlap using core
normalization. Compile seeds do not change this outer split. Labels are human
annotations, **dev only, label-as-teacher**. Archive reading uses named members
without extraction. No source sentences are redistributed in the repo.

AG News rechecked: [official HF dataset card](https://huggingface.co/datasets/fancyzhx/ag_news)
still lists unknown license and research/noncommercial terms; skipped.
Bitext's support dataset declares CDLA-Sharing-1.0, not a named-LLM annotation
provenance for intent labels. It must not receive a real-LLM-teacher tag. Further
support-priority, moderation, product taxonomy and multi-label loaders are pending
license/provenance verification and, for typed outputs, the core public schema API.
A repository's broad "LLM" tag is insufficient evidence that its intent labels
came from a named LLM. No unverified teacher tag is enabled.

## Product categories and complete emotion sets

- **Product Classification and Clustering**, Pricerunner aggregation, UCI 837:
  [official CC BY 4.0 declaration](https://archive.ics.uci.edu/dataset/837/product+classification+and+clustering).
  Attribute the creators/paper on that page. Archive SHA-256
  `31a79e8b25ef223759c75f6ebd3319a9a519a2aefa55802e3f90187c937c0dbe`.
  Classify Product Title to Category Label; 10 broad categories, **not** a
  large-taxonomy claim. Duplicate/contradictory strings are removed and a fixed
  80/20 seed-2718 split is used, followed by normalized train/test overlap removal.
- **GoEmotions**, Demszky et al. (2020), [official research README](https://github.com/google-research/google-research/tree/master/goemotions),
  [Google's dataset card](https://huggingface.co/datasets/google-research-datasets/go_emotions)
  declares Apache-2.0. Original TSVs are pinned to Google Research commit
  `2adf640a14f11025ae5a9d0ec493b78530d276d3`, with each checksum in sources.json.
  Keep official train/test membership; validation is unused. Within each split,
  deduplicate identical pairs and remove contradictory identical texts. Training
  overlaps with test are then removed. These filtering decisions change the
  evaluation population and must be reported, not described as an untouched test.

GoEmotions outputs are canonical sorted JSON arrays encoded as strings, treated
as **whole-set label powersets** by the current scalar classifier. There are 740
observed complete sets after filtering, not 740 individual emotions. This is an
exact-set baseline, not a native multi-label head or a per-tag guarantee. Generic
unseen-class stress omits whole-set combinations, not individual tags. All labels
are human annotations; both tasks remain **dev only, label-as-teacher**. No
original source text, annotations, vectors or weights are committed.

### Candidates excluded or still unproven

- Bitext support intent CSV at revision
  `430d1a89bd93bd1fa23c16f29dd53e73f0087443` returned **HTTP 401** on its pinned
  anonymous download, so it is skipped without credentials. The card declares
  CDLA-Sharing-1.0; the [license](https://cdla.dev/sharing-1-0/) was read (conditions
  apply to publishing modified data; computational results are distinct). Its
  synthetic response/LLM branding does not prove named-LLM intent annotations.
- HateXplain's [author dataset card](https://huggingface.co/datasets/Hate-speech-CNERG/hatexplain)
  says CC BY 4.0 in metadata but MIT in its licensing section. We skip the
  moderation run pending a consistent data license, rather than infer rights.
- A large product taxonomy, support priority/multi-field labels and provably
  named-LLM-prelabeled classification data are still unverified. No surrogate
  outcome or real-LLM tag is invented for these gaps.

Scoring status: **GoEmotions — multi-label not supported yet**. The historical whole-set/powerset encoding above is preserved for audit only and is excluded from scored benchmark results.
