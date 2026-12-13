import base64
import io
import re
import zipfile
from xml.sax.saxutils import escape

import httpx
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

DISCLAIMER = (
    "Orientation only, not legal advice, certification or a finding of compliance."
)
SAMPLE = {
    "scope": "yes",
    "prohibited": "no",
    "product": "no",
    "annex": "no",
    "profiling": "no",
    "exception": "no",
    "interactive": "yes",
    "gpai": "no",
}


def scan(slug, client=None):
    if not re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_.-]{1,100}", slug
    ) or slug.split("/")[1] in (".", ".."):
        raise ValueError("Enter a public GitHub owner/repo, not a URL or local path.")
    if client is None:
        with httpx.Client(
            timeout=12,
            headers={"User-Agent": "aiact-check/0.1"},
            follow_redirects=False,
        ) as http:
            return scan(slug, http)
    evidence = []
    for file in (
        "README.md",
        "pyproject.toml",
        "requirements.txt",
        "package.json",
        "app.py",
        "main.py",
    ):
        # GitHub resolves the preferred README regardless of filename casing.
        endpoint = "readme" if file == "README.md" else f"contents/{file}"
        r = client.get(f"https://api.github.com/repos/{slug}/{endpoint}")
        if r.status_code == 404:
            continue
        if r.status_code != 200:
            raise ValueError(
                f"GitHub returned HTTP {r.status_code}. No complete scan is available."
            )
        data = r.json()
        if endpoint == "readme":
            file = data["name"]
        if data.get("type") != "file" or data.get("size", 0) > 100000:
            evidence.append((file, "Skipped: not a small regular file."))
            continue
        text = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        markers = sorted(
            set(
                re.findall(
                    r"\b(?:transformers|torch|scikit-learn|openai|anthropic|ollama|litellm|tensorflow|from_pretrained)\b",
                    text.lower(),
                )
            )
        )
        evidence.append(
            (file, ", ".join(markers) or "No recognized model/dependency marker.")
        )
    if not evidence:
        raise ValueError(
            "No supported public files found. Confirm the repository or use the questionnaire."
        )
    return evidence


def evaluate(rules, answers, role):
    if (
        role not in {"provider", "deployer", "both", "unknown"}
        or set(answers) != set(rules["questions"])
        or set(answers.values()) - {"yes", "no", "unknown"}
    ):
        raise ValueError("Invalid questionnaire answers or role.")
    rule = next(
        (
            r
            for r in rules["classes"]
            if all(answers[k] == v for k, v in r["if"].items())
        ),
        rules["fallback"],
    )
    tasks = [(rule["next"], rule["refs"])]
    high = (
        answers["scope"] != "no"
        and answers["prohibited"] != "yes"
        and (answers["annex"] == "yes" or answers["product"] == "yes")
    )
    if high:
        if role in {"unknown", "both", "provider"}:
            r = rules["high_provider"]
            tasks.append(("If provider: " + r["next"], r["refs"]))
        if role in {"unknown", "both", "deployer"}:
            r = rules["high_deployer"]
            tasks.append(("If deployer: " + r["next"], r["refs"]))
    for key, track in [("interactive", "transparency"), ("gpai", "gpai_track")]:
        if answers[key] == "yes" and answers["scope"] != "no":
            r = rules[track]
            tasks.append((r["next"], r["refs"]))
    tasks.append(
        (
            "Check current applicability dates, transitional provisions, guidance and other applicable law.",
            [111, 113],
        )
    )
    return rule["label"], tasks


def pack(rules, answers, role, evidence):
    label, tasks = evaluate(rules, answers, role)

    def article(n):
        return f"https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-{n}"

    lines = [
        "# AI Act Field Guide",
        DISCLAIMER,
        "## " + label,
        f"Rule set: {rules['version']}. Actor: {role}.",
        "## Review checklist",
    ]
    for text, refs in tasks:
        lines.append(
            "- [ ] " + text + " " + ", ".join(f"[Art. {n}]({article(n)})" for n in refs)
        )
    lines += ["## Answers"] + [
        f"- {rules['questions'][k]}: {v}" for k, v in answers.items()
    ]
    lines += ["## Repository evidence (not a legal classification)"] + (
        [f"- {f}: {m}" for f, m in evidence] or ["No repository scan requested."]
    )
    lines += [
        "## Sources",
        rules["authority"],
        "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
    ]
    md = "\n\n".join(lines) + "\n"
    buf = io.BytesIO()
    styles = getSampleStyleSheet()
    story = []
    for line in lines:
        text = re.sub(r"\[(Art\. \d+)\]\(([^)]+)\)", r"\1: \2", line)
        story.extend(
            [
                Paragraph(
                    escape(text.lstrip("# ")),
                    styles["Heading2" if line.startswith("#") else "BodyText"],
                ),
                Spacer(1, 5),
            ]
        )
    SimpleDocTemplate(buf).build(story)
    templates = {
        "model-card.md": [
            "Intended purpose and responsible actor",
            "Model and version",
            "Performance by relevant groups",
            "Limits and oversight",
        ],
        "data-sheet.md": [
            "Sources and lawful access",
            "Representativeness and gaps",
            "Retention and governance",
            "Known limitations",
        ],
        "transparency-notice.md": [
            "Who is providing the system",
            "Where a person interacts with AI",
            "How to reach a human",
            "Review and publication date",
        ],
    }
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("assessment.md", md)
        z.writestr("assessment.pdf", buf.getvalue())
        for name, sections in templates.items():
            z.writestr(
                name,
                "# Draft: "
                + name.split(".")[0]
                + "\n\n"
                + DISCLAIMER
                + "\n\nScreening result: "
                + label
                + "\n\n"
                + "\n\n".join(
                    "## " + s + "\n\n[Owner to complete with evidence.]"
                    for s in sections
                ),
            )
    return label, md, buf.getvalue(), archive.getvalue()
