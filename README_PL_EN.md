# Flood Crisis Lab — Research Game V3 (PL/EN)

**For first-year undergraduate Data and Society students.** Streamlit game with 4 evidence-led reading/research chapters followed by 6 interactive missions. Bilingual language selection via sidebar.

## What's new in V3

1. **Reading / Theory:** substantive bilingual introduction to sociological attitude research, survey design, qualitative interviews, observation, sentiment/emotion/stance detection, TF-IDF, logistic regression, BERT, and social network analysis; explicit ties to Dyczek's 2025 book chapter.
2. **Real surveys:** published aggregate Pew Research Center U.S. abortion-attitudes results from 2026, sliced by age and gender, plus selected time points. They are **reported aggregate percentages, not fake individual records**. A separate hypothetical *question wording* experiment explicitly does not claim to predict responses.
3. **Real online comments:** the official human-annotated Google Research **GoEmotions** test split, loaded via public `test.tsv` and `emotions.txt` **on first visit**. Needs internet. If unavailable, the application gives a transparent error rather than showing invented comments.
4. **Published methods:** side-by-side choices of the **published TextBlob (3 labels) and BERT (5 labels)** findings from Dyczek (2025), plus a clearly marked independent hypothetical threshold simulation. **Do not compare unlike class systems as if equivalent.**
5. **Existing six missions:** communication functions, simulated interaction networks, leadership, crisis response, lexicon/TF-IDF/threshold/Jaccard/F1, research report. The game uses synthetic roles and messages; the private WhatsApp export is NOT included.

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Streamlit Community Cloud: create a **new private or public repo** for the files here; select `app.py` as the entry point. Both `engine.py` and `research_modules.py`, `data/`, `.streamlit/config.toml` and `requirements.txt` must be included. Publishing is optional; the project can run locally. Neither this package nor the assistant has deployed it to the user's existing app.

## Sources and traceability

| Source | Used for | Exact nature |
|---|---|---|
| B. Dyczek (2025), *Analiza sentymentu w sytuacjach kryzysowych*, in *Bad AI. Nauka w erze sztucznej inteligencji*, pp. 141–166 | theory of traditional methods vs text analytics; historical empirical TextBlob/BERT distributions and research method | Published research results, **not recomputed** in app |
| https://www.pewresearch.org/religion/fact-sheet/public-opinion-on-abortion/ | official 2026 aggregated US adult survey results; years 2019–2026 | Published percentages; not respondent-level data |
| https://github.com/google-research/google-research/tree/master/goemotions | 58,009 Reddit comments (27 emotions + neutral); 5,427 in test split | Public real comments and human-labeled data fetched at runtime |
| https://ess.sikt.no/en/ | further real survey data | Linked resource; data **not bundled** |
| https://www.worldvaluessurvey.org/WVSContents.jsp?CMSID=Documentation | further real international survey data | Linked resource; most downloaded data subject to free registration and use conditions |
| UWr Senate Resolution No. 123/2025 | first-year Data and Society curriculum: data identification, collection and basic analysis | Curriculum alignment |

### Important limitations and ethics

- **Pew U.S. adult attitudes** cannot be generalized to Poland. Pew percentage estimates should not be conflated with text-sentiment classes.
- **GoEmotions** is Reddit text, not a population survey and not private WhatsApp material. A human label does not establish a commenter's subjective internal feelings.
- **Published WhatsApp study** is referenced through numbers and descriptions, **not through private texts or identities**. The aggregate daily message activity in `data/` is derived from the supplied export and has no names or message contents. It is an exploratory approximate count, NOT a gold-standard validated time series.
- Synthetic examples and game network measures are labeled as synthetic; actual survey and dataset provenance appears beside each visualization.
- The code uses live online download on the GoEmotions page and may fail if offline or the upstream source changes. The app does not secretly substitute fake source data.
- Student written answers are kept in the current Streamlit session unless explicitly downloaded. No persistent student tracking.

## Tests performed

- Python AST compile (app + modules)
- Existing calculation tests for the simulation engine (3 tests)
- Static checks for sources and menu integration

**Not performed:** end-to-end rendering in a running Streamlit GUI. This execution environment has no `streamlit` package and no network access to the raw GitHub dataset. Deploy and verify both languages before using in class.
