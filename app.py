import json
from pathlib import Path

import httpx
import streamlit as st

from aiactcheck.guide import DISCLAIMER, SAMPLE, pack, scan

rules = json.loads(Path("config/rules-2026-12.json").read_text())
st.set_page_config(page_title="AI Act Field Guide")
st.title("AI Act Field Guide")
st.warning(DISCLAIMER)
st.write(
    "Start with intended use and your role. A dependency list alone cannot classify an AI system."
)
if st.button("Run example"):
    st.session_state["result"] = pack(rules, SAMPLE, "provider", [])
with st.expander("Assess your system"):
    with st.form("questions"):
        repo = st.text_input("Optional public GitHub owner/repo (metadata only)")
        role = st.selectbox("Your role", ["unknown", "provider", "deployer", "both"])
        answers = {
            k: st.selectbox(q, ["unknown", "yes", "no"])
            for k, q in rules["questions"].items()
        }
        if st.form_submit_button("Prepare orientation report"):
            try:
                st.session_state["result"] = pack(
                    rules, answers, role, scan(repo.strip()) if repo.strip() else []
                )
            except (ValueError, httpx.RequestError) as exc:
                st.session_state.pop("result", None)
                st.error(str(exc))
if "result" in st.session_state:
    label, md, pdf, archive = st.session_state["result"]
    st.subheader(label)
    a, b, c = st.columns(3)
    a.download_button("Markdown", md, "assessment.md")
    b.download_button("PDF", pdf, "assessment.pdf")
    c.download_button("Documentation pack", archive, "orientation.zip")
    st.markdown(md.split("## Review checklist", 1)[1].split("## Answers", 1)[0])
