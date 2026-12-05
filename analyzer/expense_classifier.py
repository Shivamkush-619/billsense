"""
Expense auto-categorization.

Strategy (hybrid, deterministic-first):
1. A small set of keyword rules catches the obvious cases
   ("electricity bill" -> Utilities). This is fast and explainable.
2. Anything the rules cannot classify falls through to a
   TF-IDF + Logistic Regression model trained on a tiny built-in
   dataset. In production you would retrain on the owner's own
   corrected history (active learning loop).
"""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# ------------------------------------------------------------------
# 1. Keyword rules
# ------------------------------------------------------------------
RULES = {
    "Rent": ["rent", "lease", "landlord", "office space"],
    "Utilities": ["electric", "water", "internet", "wifi", "broadband",
                  "telephone", "gas bill", "utility"],
    "Supplies": ["stationery", "paper", "ink", "toner", "office supplies",
                 "raw material", "packaging"],
    "Marketing": ["ad", "ads", "advert", "facebook", "instagram", "google ads",
                  "campaign", "hoarding", "sponsorship", "seo"],
    "Salaries": ["salary", "salaries", "payroll", "wages", "stipend"],
    "Software": ["software", "subscription", "saas", "license", "aws",
                 "hosting", "domain", "dropbox", "zoom", "notion"],
    "Travel": ["uber", "ola", "taxi", "flight", "air ticket", "hotel",
               "travel", "fuel", "petrol", "train"],
    "Food": ["restaurant", "canteen", "lunch", "dinner", "coffee",
             "snacks", "catering", "swiggy", "zomato"],
    "Maintenance": ["repair", "maintenance", "plumber", "electrician",
                    "ac service", "cleaning", "pest control"],
}

# ------------------------------------------------------------------
# 2. Tiny training set for the ML fallback
# ------------------------------------------------------------------
TRAINING_DATA = [
    ("Monthly office rent payment", "Rent"),
    ("Landlord lease instalment", "Rent"),
    ("Electricity bill for June", "Utilities"),
    ("Broadband and wifi charges", "Utilities"),
    ("Bulk purchase of A4 paper and pens", "Supplies"),
    ("Packaging material for shipments", "Supplies"),
    ("Instagram ad campaign spend", "Marketing"),
    ("Google ads monthly invoice", "Marketing"),
    ("Team payroll transfer", "Salaries"),
    ("Part-time staff wages", "Salaries"),
    ("AWS cloud hosting invoice", "Software"),
    ("Zoom and Notion subscriptions", "Software"),
    ("Client visit flight tickets", "Travel"),
    ("Fuel reimbursement for delivery van", "Travel"),
    ("Team lunch at conference", "Food"),
    ("Pantry coffee and snacks restock", "Food"),
    ("AC servicing and repairs", "Maintenance"),
    ("Office deep cleaning service", "Maintenance"),
    ("Bank transaction charges", "Banking"),
    ("Payment gateway fees", "Banking"),
    ("Loan EMI payment", "Loan"),
    ("Business loan interest", "Loan"),
]


class ExpenseClassifier:
    """Rule-first classifier with an ML fallback."""

    def __init__(self):
        self._compile_rules()
        self._train_model()

    # -- setup ----------------------------------------------------
    def _compile_rules(self):
        self._rules = [
            (re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE), cat)
            for cat, keywords in RULES.items()
            for kw in keywords
        ]

    def _train_model(self):
        texts = [t for t, _ in TRAINING_DATA]
        labels = [c for _, c in TRAINING_DATA]
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
        X = self._vectorizer.fit_transform(texts)
        self._model = LogisticRegression(max_iter=1000)
        self._model.fit(X, labels)

    # -- inference -------------------------------------------------
    def predict(self, description: str) -> str:
        if not description or not description.strip():
            return "Other"
        for pattern, category in self._rules:
            if pattern.search(description):
                return category
        vector = self._vectorizer.transform([description])
        return self._model.predict(vector)[0]

    def predict_confident(self, description: str):
        """Return (category, confidence). Rules count as confidence 1.0."""
        if not description or not description.strip():
            return "Other", 1.0
        for pattern, category in self._rules:
            if pattern.search(description):
                return category, 1.0
        vector = self._vectorizer.transform([description])
        probs = self._model.predict_proba(vector)[0]
        best = probs.argmax()
        return self._model.classes_[best], float(probs[best])


if __name__ == "__main__":
    # Quick smoke test when run directly.
    clf = ExpenseClassifier()
    samples = [
        "Paid the landlord for July rent",
        "Uber ride to client office",
        "Dropbox business plan",
        "Mystery purchase of widgets",
    ]
    for s in samples:
        cat, conf = clf.predict_confident(s)
        print(f"{s!r:45} -> {cat} ({conf:.2f})")