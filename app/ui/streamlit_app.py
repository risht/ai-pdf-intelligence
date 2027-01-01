"""Web page for the project. Start the API first, then run:
python -m streamlit run app/ui/streamlit_app.py
"""
import os
import uuid

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def call_api(path, **options):
    """Call the API. Returns the data and an error message."""
    try:
        response = requests.post(f"{API_URL}{path}", timeout=600, **options)
    except requests.ConnectionError:
        return None, "The API is not running. Start it and try again."
    except requests.Timeout:
        return None, "The request took too long."

    if response.ok:
        return response.json(), None
    if response.status_code == 422 and path == "/chat":
        return None, "The question is empty or longer than 1000 characters."
    try:
        return None, str(response.json()["detail"])
    except (ValueError, KeyError):
        return None, "Something went wrong in the API."


def as_upload(file):
    return {"file": (file.name, file.getvalue(), "application/pdf")}


def show_message(message):
    with st.chat_message(message["role"]):
        # Two spaces before a new line keep the line break
        st.markdown(message["text"].replace("\n", "  \n"))
        if message.get("details"):
            st.caption(message["details"])


st.set_page_config(page_title="AI PDF Intelligence", page_icon="📄")
st.title("📄 AI PDF Intelligence")

# Streamlit runs this file again after every click, so keep the chat here
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []

with st.sidebar:
    st.header("Add a document")
    document = st.file_uploader("PDF, up to 10 MB", type="pdf", key="document")
    if st.button("Add document", disabled=document is None):
        with st.spinner("Reading the document..."):
            data, error = call_api("/documents", files=as_upload(document))
        if error:
            st.error(error)
        else:
            st.success(f"Added {data['file_name']} ({data['chunks']} chunks)")

chat_tab, invoice_tab = st.tabs(["Ask questions", "Check an invoice"])

with chat_tab:
    st.caption("Answers can be wrong. Check the page shown as the source.")
    for message in st.session_state.messages:
        show_message(message)

    if question := st.chat_input("Ask about your documents"):
        user_message = {"role": "user", "text": question}
        st.session_state.messages.append(user_message)
        show_message(user_message)

        with st.spinner("Thinking..."):
            data, error = call_api(
                "/chat",
                json={
                    "question": question,
                    "session_id": st.session_state.session_id,
                },
            )

        if error:
            st.error(error)
        else:
            details = f"Tool: {data['tool']}"
            if data["understood_as"] != question:
                details += f" | Understood as: {data['understood_as']}"
            reply = {"role": "assistant", "text": data["answer"], "details": details}
            st.session_state.messages.append(reply)
            st.rerun()  # draw the whole chat again, above the input box

with invoice_tab:
    invoice = st.file_uploader("Invoice PDF, up to 10 MB", type="pdf", key="invoice")
    if st.button("Check invoice", disabled=invoice is None):
        with st.spinner("Checking the invoice..."):
            data, error = call_api("/invoices/check", files=as_upload(invoice))

        if error:
            st.error(error)
        else:
            if data["validation"]["is_valid"]:
                st.success("The invoice is valid")
            else:
                st.error("The invoice is not valid")

            for issue in data["validation"]["issues"]:
                st.warning(f"{issue['field']}: {issue['message']}")

            st.subheader("Extracted fields")
            st.json(data["invoice"])
            if data["line_items"]:
                st.subheader("Line items")
                st.dataframe(data["line_items"])