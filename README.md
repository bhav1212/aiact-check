# AI Act Field Guide (`aiact-check`)

![Status: alpha](https://img.shields.io/badge/status-alpha-205782)

Turn an intended-use questionnaire and optional public repository evidence into a cited EU AI Act review checklist.

![A real example report offering Markdown, PDF and editable documentation templates](docs/demo.png)

**Orientation only, not legal advice.** This is a limited issue-spotting tool, not a compliance certificate, formal conformity assessment or substitute for qualified legal review.

## The problem

A model dependency does not tell you how an AI system will be used. The guide keeps technical signals separate from the facts needed to assess roles, intended purpose and possible obligations.

## Features

Questionnaire with explicit unknown answers; separate system and GPAI tracks; potential prohibited practices, high-risk criteria, derogation review and transparency cases. Role-specific checklists link directly to official articles. Read-only GitHub scanning recognizes dependency/model markers in common root files; it never installs packages, executes the repo, or infers compliance from a README. Export Markdown, PDF and a ZIP containing model-card, data-sheet and transparency-notice skeletons.

## Quickstart

```sh
git clone https://github.com/bhav1212/aiact-check.git
cd aiact-check
uv run --locked streamlit run app.py
```

With [uv](https://docs.astral.sh/uv/) installed, open <http://127.0.0.1:8501> and click **Run example** for an invented public-facing assistant. Expand **Assess your system** to change the use and role. A repository is optional; the questionnaire works offline.

## Configuration and sources

The versioned [rule data](config/rules-2026-12.json) contains questions, ordered conditions, obligations and article references. Source review dated 2026-12-13: [Commission AI Act Explorer](https://ai-act-service-desk.ec.europa.eu/en/ai-act-explorer) and [Regulation (EU) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng). Consult the current consolidated text, amendments, application dates and guidance. The guide does not calculate deadlines, exhaustively model exceptions, or evaluate other applicable law.

No model or API key. Public scans make at most six anonymous GitHub Contents API requests; rate limiting produces an error, not a “clean” result. Only filenames and recognized marker names enter the report. Nothing is submitted to a regulator.

## Architecture

```mermaid
flowchart LR
  Answers --> Rules[Versioned rule table]
  Rules --> Report[Cited review checklist]
  Repo[Optional static metadata scan] --> Report
  Report --> Pack[Markdown / PDF / documentation ZIP]
```

## Roadmap

Additional sector-specific questions, documented update history and human-reviewed multilingual wording. The current guide does not cover every role, exception or national enforcement rule.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Propose legal-rule changes with official citations and a regression example.

## License

[Apache-2.0](LICENSE).
