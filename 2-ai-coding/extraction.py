import re
from datetime import datetime
from email import message_from_bytes, policy
from pathlib import Path

import streamlit as st

LOG_FILE = Path(__file__).parent / "log.md"

# Field name -> labels that may appear before the value
FIELDS = {
    "Customer ID": r"customer\s*id|cust\s*id|client\s*id",
    "Customer Name": r"customer\s*name|bill(?:ed)?\s*to|client\s*name",
    "Email": r"customer\s*email|e-?mail",
    "Phone": r"phone|mobile|contact\s*(?:no\.?|number)",
    "Address": r"billing\s*address|address",
    "Invoice Number": r"invoice\s*(?:no\.?|number|id|#)",
    "Invoice Date": r"invoice\s*date|date\s*of\s*issue",
    "Due Date": r"due\s*date",
    "Total Amount": r"total\s*amount|grand\s*total|amount\s*due",
}


def extract_details(text):
    details = {}
    for field, labels in FIELDS.items():
        pattern = rf"^[ \t]*(?:{labels})[ \t]*[:#=\-][ \t]*(.+)$"
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        details[field] = match.group(1).strip() if match else ""
    return details


def read_upload(file):
    data = file.getvalue()
    if file.name.lower().endswith(".eml"):
        body = message_from_bytes(data, policy=policy.default).get_body(("plain",))
        return body.get_content() if body else ""
    return data.decode("utf-8", errors="replace")


def save_to_log(details, source):
    lines = [f"\n## {datetime.now():%Y-%m-%d %H:%M:%S} ({source})\n",
             "| Field | Value |", "|---|---|"]
    for field, value in details.items():
        safe = value.replace("|", "\\|") or "Not found"
        lines.append(f"| {field} | {safe} |")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


st.title("Customer Details Extractor")

uploaded = st.file_uploader("Upload an email or invoice", type=["txt", "eml"])
if uploaded:
    text, source = read_upload(uploaded), uploaded.name
    st.text_area("File content", text, height=220, disabled=True)
else:
    text = st.text_area("Or paste the text here", height=220)
    source = "pasted text"

if text.strip():
    details = extract_details(text)
    if not any(details.values()):
        st.warning("No details found. Use lines like 'Customer ID: C123'.")

    st.subheader("Extracted details (edit if needed)")
    edited = {k: st.text_input(k, v, key=f"{k}-{hash(text)}")
              for k, v in details.items()}

    if st.button("Save to log.md"):
        save_to_log(edited, source)
        st.success("Saved to log.md")

if LOG_FILE.exists():
    with st.expander("View log.md"):
        st.markdown(LOG_FILE.read_text(encoding="utf-8"))
