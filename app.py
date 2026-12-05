"""
BillSense — Smart Invoice & Expense Analyzer for Small Business Owners
Flask application entry point.

Routes
------
/            -> landing page (upload + dashboard)
/api/upload   -> POST a CSV of expenses; returns parsed summary
/api/analyze  -> GET insights (trends, top vendors, alerts)
/api/report   -> GET a plain-text monthly report the owner can share
"""

import os
import io
import json
from datetime import datetime

import pandas as pd
from flask import Flask, request, jsonify, render_template

from analyzer.expense_classifier import ExpenseClassifier
from analyzer.insights import build_insights, build_report

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB cap

# Singleton classifier — trained once at startup, reused for every request.
CLASSIFIER = ExpenseClassifier()


def _load_dataframe(file_storage) -> pd.DataFrame:
    """Read an uploaded CSV into a normalized DataFrame.

    Expected columns (case-insensitive): date, description/vendor, amount.
    Raises ValueError with a friendly message on bad input.
    """
    filename = file_storage.filename.lower()
    if not filename.endswith(".csv"):
        raise ValueError("Only .csv files are supported in this demo build.")

    stream = io.StringIO(file_storage.stream.read().decode("utf-8", errors="replace"))
    df = pd.read_csv(stream)

    cols = {c.strip().lower(): c for c in df.columns}
    date_col = cols.get("date")
    desc_col = cols.get("description") or cols.get("vendor") or cols.get("details")
    amount_col = cols.get("amount") or cols.get("total")

    missing = [name for name, col in
               (("date", date_col), ("description", desc_col), ("amount", amount_col))
               if col is None]
    if missing:
        raise ValueError(
            "CSV must contain these columns (any case): "
            + ", ".join(missing) + "."
        )

    df = df.rename(columns={date_col: "date", desc_col: "description",
                            amount_col: "amount"})
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "amount"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    return df


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected."}), 400

    try:
        df = _load_dataframe(file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    # Categorize every row with the trained classifier.
    df["category"] = [CLASSIFIER.predict(d) for d in df["description"].astype(str)]

    # Stash the latest dataset in memory for the /api/analyze route.
    app.config["LAST_DATAFRAME"] = df

    return jsonify({
        "rows": int(len(df)),
        "total_spend": round(float(df["amount"].sum()), 2),
        "categories": df["category"].value_counts().to_dict(),
        "period": {
            "from": df["date"].min().strftime("%Y-%m-%d"),
            "to": df["date"].max().strftime("%Y-%m-%d"),
        },
    })


@app.route("/api/analyze", methods=["GET"])
def analyze():
    df = app.config.get("LAST_DATAFRAME")
    if df is None:
        return jsonify({"error": "Upload a CSV first via /api/upload."}), 404
    return jsonify(build_insights(df))


@app.route("/api/report", methods=["GET"])
def report():
    df = app.config.get("LAST_DATAFRAME")
    if df is None:
        return jsonify({"error": "Upload a CSV first via /api/upload."}), 404
    return jsonify({"report": build_report(df, as_of=datetime.utcnow().date())})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)