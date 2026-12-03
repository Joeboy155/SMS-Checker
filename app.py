import string
from pathlib import Path

import joblib
import streamlit as st

from sms_store import DB_PATH, get_counts, get_messages, initialize_database, save_message


APP_DIR = Path(__file__).resolve().parent
MODEL_PATH = APP_DIR / "spam_model.joblib"
VECTORIZER_PATH = APP_DIR / "vectorizer.joblib"


@st.cache_resource
def load_classifier():
    if not MODEL_PATH.is_file() or not VECTORIZER_PATH.is_file():
        raise FileNotFoundError(
            "The classifier files spam_model.joblib and vectorizer.joblib "
            "must be beside app.py."
        )
    return joblib.load(MODEL_PATH), joblib.load(VECTORIZER_PATH)


def normalize_sms(message: str) -> str:
    return message.lower().translate(str.maketrans("", "", string.punctuation))


st.set_page_config(page_title="SMS Checker", page_icon="📨", layout="wide")
initialize_database()

st.title("SMS Scam Checker")
st.caption("Check SMS messages and review previous checks. Messages are stored locally.")

model, vectorizer = load_classifier()
counts = get_counts()
metric_columns = st.columns(3)
metric_columns[0].metric("Messages checked", counts["total"])
metric_columns[1].metric("Flagged as scam", counts["scam"])
metric_columns[2].metric("Classified as trust", counts["trust"])

st.subheader("Check a message")
with st.form("sms_form"):
    message = st.text_area(
        "SMS message",
        placeholder="Paste or type the message to check",
        max_chars=10000,
        height=150,
    )
    submitted = st.form_submit_button("Check and save", type="primary")

if submitted:
    sms = message.strip()
    if not sms:
        st.error("Enter an SMS message before checking.")
    else:
        features = vectorizer.transform([normalize_sms(sms)])
        prediction = model.predict(features)[0]
        label = "scam" if prediction == 1 else "trust"
        class_index = list(model.classes_).index(prediction)
        confidence = float(model.predict_proba(features)[0][class_index])
        save_message(sms, label, confidence)
        st.session_state["last_result"] = (label, confidence)

if "last_result" in st.session_state:
    label, confidence = st.session_state["last_result"]
    if label == "scam":
        st.error(f"Likely scam — model confidence: {confidence:.1%}")
    else:
        st.warning(f"Classified as trust — model confidence: {confidence:.1%}")

st.divider()
st.subheader("Saved messages")
filter_column, search_column = st.columns([1, 2])
with filter_column:
    selected_label = st.selectbox("Classification", ["All", "Scam", "Trust"])
with search_column:
    search_text = st.text_input("Search saved messages")

label_filter = None if selected_label == "All" else selected_label.lower()
records = get_messages(label=label_filter, search=search_text.strip(), limit=100)
if records:
    st.dataframe(records, use_container_width=True, hide_index=True)
    st.caption("Showing up to 100 newest matching messages.")
else:
    st.info("No saved messages match these filters.")

with st.expander("Storage details"):
    st.write(f"Local database: `{DB_PATH}`")
    st.caption(
        "SMS text is saved on this computer in an SQLite database. "
        "This app does not send messages to an external service."
    )
