# BillSense — Smart Invoice & Expense Analyzer for Small Business Owners

BillSense helps small business owners see where their money goes.
Upload a CSV of expenses and BillSense auto-categorizes every
transaction, builds a visual spending dashboard, raises overspend
alerts, and generates a shareable monthly report.

## Features

- CSV upload (columns: `date, description, amount`)
- Auto-categorization: keyword rules + TF-IDF / Logistic Regression
- Monthly spend trend (line chart)
- Category breakdown (doughnut chart)
- Top vendors table
- Overspend alerts (category grew >40% month-over-month)
- One-click monthly report for your accountant

## Quick Start

```bash
git clone https://github.com/Shivamkush-619/billsense.git
cd billsense
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000 and upload `data/sample_expenses.csv`.

## The AI/ML Inside

| Component | Technique |
|-----------|-----------|
| Categorization | regex rules, then TF-IDF + Logistic Regression |
| Vendor extraction | heuristic on description text |
| Overspend detection | month-over-month change thresholding |
| Analytics | pandas groupby / pivot tables |

See [docs/architecture.md](docs/architecture.md) for the full design.

## Future Enhancements

- PDF/OCR invoice parsing (Tesseract)
- Login + per-user saved history (SQLite)
- Retrain on owner corrections (active learning)
- Deploy to Render / Railway

## Author

Shivam Kush — 2nd-year AI & Data Science student
GitHub: [@Shivamkush-619](https://github.com/Shivamkush-619)

## License

MIT