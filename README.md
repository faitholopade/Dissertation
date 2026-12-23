# A Reusable Semantic Web-based Framework Linking LLM Risks to Fundamental Rights Under the EU AI Act

[![License: CC BY 4.0](https://img.shields.io/badge/Data-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/) [![License: MIT](https://img.shields.io/badge/Code-MIT-green.svg)](https://mit-license.org/)

**MSc Computer Science Dissertation — Trinity College Dublin, 2026**

| | |
|---|---|
| **Author** | Faith Olopade ([olopadef@tcd.ie](mailto:olopadef@tcd.ie)) |
| **Supervisor** | Prof David Lewis |
| **Co-supervisor** | Dr Delaram Golpayegani |
| **Affiliation** | School of Computer Science and Statistics, Trinity College Dublin |
| **Programme** | MSc Computer Science |
| **Date** | April 2026 |

---
> **A condensed version of this dissertation was accepted for full presentation
> at the 5th European Conference on Algorithmic Fairness (ECAF '26)**, as
> *"A Reusable Semantic Web Framework for Evidence-Grounded Fundamental Rights
> Impact Assessments under the EU AI Act."*
> [[paper]](https://github.com/faitholopade/Dissertation/blob/main/docs/14_A_Reusable_Semantic_Web_Fra.pdf) · [[reviews]](https://openreview.net/forum?id=QouOwr3uQk)

## Abstract

The EU Artificial Intelligence Act (Regulation 2024/1689) imposes strict obligations on providers and deployers of high-risk AI systems listed in Annex III. However, a systematic, machine-readable mapping between large language model (LLM) risk evidence and fundamental rights protections remains absent from the compliance toolchain. This project addresses that gap by designing and populating a reusable Semantic web-based framework that connects application context, LLM usage patterns, risk and harm categories, and fundamental rights for high-risk public sector applications under Annex III categories 4 (employment) and 5a (essential public services).

The framework is operationalised through a reproducible 15 step annotation pipeline that ingests 150 records from three public sources, annotates them via keyword rules, LLM assisted classification, and hybrid merge, evaluates label quality against a manually annotated gold standard, and exports the results as a linked knowledge graph. A suite of Fundamental Rights Impact Assessment (FRIA) retrieval scenarios and a regulatory crosswalk demonstrate the practical utility of the framework for conformity assessment under the AI Act.

---

## Research Question

> How can a reusable Semantic web-based framework be designed and populated to link LLM related risk evidence with fundamental rights protections for high-risk public sector applications (Annex III/4 and Annex III/5a) under the EU AI Act?

---

## Finding follow-up evidence

What happens when a new report comes out about a case already in the graph? Two records in the corpus cover Australia's Robodebt scheme. The [Royal Commission's report](https://robodebt.royalcommission.gov.au/publications/report) is a separate document about that same scheme.

The optional [evidence search](src/discover_evidence.py) helps a reviewer make that distinction. It can search the web with Exa for each of the five assessment scenarios from Step 08, or replay a saved search offline. It runs separately from `run_all.py` and leaves the 150 records and published results unchanged.

Try the hand-picked example from the repository root with Python 3.12. It needs no API key or extra packages.

```bash
python src/discover_evidence.py --replay examples/evidence.json --out .evidence/demo
```

Open `.evidence/demo/review.csv`. The report points to two possible links, `AIAAIC0107` and `AIAAIC0350`. The reviewer decides which records it belongs with and what the report adds. See [the review guide](docs/evidence_review.md) for live searches, matching rules and tests.

---

## Data Sources

| Source | Records | Description | URL |
|--------|---------|-------------|-----|
| AIAAIC Repository | ~100 | Real world AI, algorithmic, and automation incidents | https://www.aiaaic.org |
| US Federal AI Use Case Inventory | 30 | Government AI use cases filtered to employment and essential public services | https://github.com/ombegov/2024-Federal-AI-Use-Case-Inventory |
| ECtHR Case Law (HUDOC) | 20 | European Court of Human Rights judgments on non-discrimination and social protection | https://hudoc.echr.coe.int |

---

## Semantic Vocabularies

| Vocabulary | Purpose | URI |
|------------|---------|-----|
| DPV | Data Privacy Vocabulary -  core data protection concepts | https://w3id.org/dpv/ |
| DPV Risk | Risk and harm categories | https://w3id.org/dpv/risk/ |
| VAIR | Vocabulary of AI Risks | https://w3id.org/vair/ |
| EU Rights | EU Charter of Fundamental Rights concepts | https://w3id.org/dpv/legal/eu/rights/ |

---

## Pipeline Architecture

The pipeline is organised as 15 sequential steps, each implemented as a standalone Python script in `src/`.

```
Step  Script                          Output
----  ------------------------------  ------------------------------------------
 01   01_expand_corpus.py             master_annotation_table_final.csv
 02   02_llm_annotate.py              master_annotation_table_llm_v2.csv
 03   03_compare_methods.py           method_comparison_results_v2.csv
 04   04_evaluate_gold.py             gold_evaluation_results.csv
 05   05_schema_definition.py         schema/*.ttl, *.jsonld
 06   06_export_semantic.py           risk_records_v2.jsonld
 07   07_generate_figures.py          figures/*.png
 07b  07b_alternative_figures.py      figures/*.png (alternative styles)
 08   08_fria_demo_scenarios.py       fria_scenario_results.csv
 09   09_error_analysis.py            error_analysis_*.csv, *.txt
 10   10_regulatory_crosswalk.py      regulatory_crosswalk.csv, .md
 11   11_chain_of_events.py           master_annotation_table_causal.csv
 12   12_knowledge_graph.py           knowledge_graph.ttl
 13   13_visualise_knowledge_graph.py  fig_knowledge_graph_full.html, .png
 14   14_sparql_demo.py               sparql_demo_results.txt
 15   15_multi_model_comparison.py    multi_model_comparison.csv, figures
```

```
data/aiaaic/ ──┐
data/usfed/  ──┤──> 01_expand_corpus ──> 02_llm_annotate ──> 03_compare_methods
data/ecthr/  ──┘         |                                          |
                         v                                          v
                   04_evaluate_gold                          05_schema_definition
                         |                                          |
                         v                                          v
                   07_generate_figures                       06_export_semantic
                         |                                          |
                         v                                          v
                   08_fria_demo_scenarios                    09_error_analysis
                         |                                          |
                         v                                          v
                   10_regulatory_crosswalk               11_chain_of_events
                                                                    |
                                                                    v
                                                         12_knowledge_graph
                                                                    |
                                                                    v
                                                      13_visualise_knowledge_graph
                                                                    |
                                                                    v
                                                         14_sparql_demo
                                                                    |
                                                                    v
                                                      15_multi_model_comparison
```

---

## Repository Structure

```
.
├── README.md
├── LICENSE_DATA                      # CC BY 4.0 (schema artefacts and annotated data)
├── LICENSE_CODE                      # MIT Licence (pipeline source code)
├── requirements.txt
├── run_all.py                        # Orchestrate steps 01-15
│
├── data/
│   ├── aiaaic/                       # AIAAIC incident data and processing
│   ├── ecthr/                        # ECtHR case law data and processing
│   ├── usfed/                        # US Federal AI inventory and processing
│   ├── master_annotation_table_v01.csv
│   └── master_annotation_table_v05.csv
│
├── src/                              # Pipeline scripts and optional tools
│   ├── 01_expand_corpus.py
│   ├── ...
│   ├── 13_visualise_knowledge_graph.py
│   ├── 14_sparql_demo.py
│   ├── 15_multi_model_comparison.py
│   └── discover_evidence.py          # Optional source review outside the pipeline
│
├── schema/                           # Semantic schema definitions
│   ├── fria_risk_schema.ttl          # Turtle format
│   ├── fria_risk_schema.jsonld       # JSON-LD format
│   ├── example_risk_record.jsonld
│   ├── crosswalk_glossary.json
│   └── schema_documentation.md
│
├── output/                           # Pipeline outputs
│   ├── master_annotation_table_final.csv
│   ├── master_annotation_table_causal.csv
│   ├── knowledge_graph.ttl
│   ├── risk_records_v2.jsonld
│   ├── regulatory_crosswalk.csv
│   └── ...
│
├── app/                              # Flask query interface prototype
│   ├── app.py
│   ├── templates/
│   └── requirements.txt
│
├── figures/                          # Generated visualisations (22 PNGs)
│   ├── fig_knowledge_graph_full.html # Interactive knowledge graph
│   └── *.png
│
├── docs/                             # Supplementary documentation
│   ├── selection_criteria.md
│   └── source_selection_criteria.md
│
└── archive/                          # Superseded v1 scripts and outputs
```

---

## Key Outputs

| Output | Description |
|--------|-------------|
| `master_annotation_table_final.csv` | 150 records with keyword, LLM, and hybrid labels across domain, pattern, rights, and harms |
| `master_annotation_table_causal.csv` | Extended with root cause, mitigation status, and source type |
| `knowledge_graph.ttl` | RDF/Turtle knowledge graph (193 nodes, 965 edges, 1,351 triples) |
| `fig_knowledge_graph_full.html` | Interactive, zoomable knowledge graph visualisation |
| `fria_scenario_results.csv` | FRIA evidence retrieval results across five deployer scenarios |
| `schema/fria_risk_schema.ttl` | Reusable Semantic Web-based schema in Turtle (RDF) |
| `schema/fria_risk_schema.jsonld` | Reusable Semantic Web-based schema in JSON-LD |
| `regulatory_crosswalk.csv` | Mapping between fundamental rights and AI Act obligations |
| `sparql_demo_results.txt` | SPARQL query demonstration results (4 queries) |
| `multi_model_comparison.csv` | GPT-4o-mini vs Claude Sonnet annotation comparison |
| `fig_multi_model_kappa.png` | Multi-model kappa agreement chart |
| `fig_multi_model_unknown_rates.png` | Unknown rate comparison across methods |

---

## Evaluation Summary

| Metric | Keyword | LLM (Claude Sonnet) | LLM (GPT-4o-mini) | Hybrid |
|--------|---------|---------------------|-------------------|--------|
| Domain kappa (vs gold) | 0.246 | 0.176 | 0.196 | 0.234 |
| Domain unknown rate | 26.0% | 38.7% | 56.7% | 22.0% |
| Pattern unknown rate | 61.3% | 28.0% | 34.7% | 14.0% |
| Essential services kappa | — | 0.525 | — | — |
| Employment kappa | — | 0.045 | — | — |
| FRIA coverage | — | — | — | 68.7% (103/150) |

Detailed evaluation results are generated by `04_evaluate_gold.py` and `03_compare_methods.py`. Confusion matrices and inter-annotator agreement figures are available in `figures/` and `output/`.

---

## Reproducibility

| Aspect | Detail |
|--------|--------|
| **LLM (primary)** | Claude Sonnet (claude-sonnet-4-20250514) via Anthropic API |
| **LLM (comparison)** | OpenAI GPT-4o-mini via OpenAI API |
| **Temperature** | 0 (deterministic) |
| **Prompt logs** | `output/llm_predictions_cache_v2.jsonl`, `output/causal_annotation_log.jsonl` |
| **Cache layer** | Prevents duplicate API calls across re-runs |
| **Gold standard** | Manually annotated via Label Studio (`data/aiaaic/label_studio_export.json`) |
| **Python** | 3.12+ |
| **Dependencies** | Pinned in `requirements.txt` |

---

## Setup and Execution

### 1. Create a virtual environment

```bash
cd Dissertation
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set environment variables

```bash
# Windows PowerShell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
$env:OPENAI_API_KEY = "sk-..."        # Optional: for multi-model comparison (Step 15)

# macOS / Linux
export ANTHROPIC_API_KEY="sk-ant-..."
export OPENAI_API_KEY="sk-..."         # Optional: for multi-model comparison (Step 15)
```

### 4. Run the pipeline

```bash
# Steps 01-15
python run_all.py

# Flask query interface (optional)
cd app && pip install -r requirements.txt && python app.py
```

### 5. View the interactive knowledge graph

```bash
# Windows
start figures/fig_knowledge_graph_full.html

# macOS
open figures/fig_knowledge_graph_full.html
```

---

## Citation

If you use this framework, pipeline, or dataset in your research, please cite:

```bibtex
@mastersthesis{olopade2026semantic,
  author       = {Faith Olopade},
  title        = {A Reusable {Semantic Web}-based Framework Linking {LLM} Risks to Fundamental Rights Under the {EU AI Act}},
  school       = {Trinity College Dublin},
  year         = {2026},
  type         = {{MSc} Dissertation},
  department   = {School of Computer Science and Statistics},
  url          = {https://github.com/faitholopade/Dissertation}
}
```

```bibtex
@inproceedings{olopade2026fria,
  author    = {Faith Olopade},
  title     = {A Reusable {Semantic Web} Framework for Evidence-Grounded
               Fundamental Rights Impact Assessments under the {EU AI Act}},
  booktitle = {Proceedings of the 5th European Conference on Algorithmic Fairness (ECAF '26)},
  year      = {2026}
}
```
---

## Contact

| | |
|---|---|
| **Faith Olopade** | [olopadef@tcd.ie](mailto:olopadef@tcd.ie) |
| **GitHub** | [github.com/faitholopade](https://github.com/faitholopade) |

For questions about the framework, dataset, or pipeline, please open an [issue](https://github.com/faitholopade/Dissertation/issues) or contact the author by email.

---

## License

Schema artefacts and annotated data are licensed under the [Creative Commons Attribution 4.0 International License](http://creativecommons.org/licenses/by/4.0/) (see [LICENSE_DATA](LICENSE_DATA)).

The pipeline source code (`src/`, `app/`, `run_all.py`) is licensed under the [MIT License](https://mit-license.org/) (see [LICENSE_CODE](LICENSE_CODE)).

---

## Acknowledgements

- **Dr David Lewis** and **Dr Delaram Golpayegani** (ADAPT Centre, Trinity College Dublin) for supervision and guidance
- **AIAAIC** for maintaining the public AI incident repository
- **W3C Data Privacy Vocabularies and Controls Community Group** for the Data Privacy Vocabulary (DPV)
- **ADAPT Centre** for the VAIR ontology and FRIA framework
