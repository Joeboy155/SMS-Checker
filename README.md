# SMS Scam Checker

A local Streamlit app that uses the supplied `spam_model.joblib` and
`vectorizer.joblib` to classify SMS messages and save each check in SQLite.

## Run

From this folder, install the requirements and start the interface:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address printed by Streamlit. Keep `app.py`, `sms_store.py`,
`spam_model.joblib`, and `vectorizer.joblib` together.

The app creates `data/sms_records.sqlite3` automatically. SMS content is
stored locally and is not sent to an external service. The database is not
encrypted, so protect the computer and database file accordingly.
