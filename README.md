# FraudShield AI 2.0
A React and FastAPI simulation of a bank's fraud review workflow. SQLite stores synthetic accounts, transfers, reviews, risk explanations and audit events. A single Python process serves the frontend and API together.

## Screenshot gallery

[Sign-in page](https://raw.githubusercontent.com/sudheersms/FraudShield-AI/main/FraudShield-Screenshots/Main-Index.webp) · [Customer portal](FraudShield-Screenshots/Customer/) · [Analyst portal](FraudShield-Screenshots/Analyst/) · [Admin portal](FraudShield-Screenshots/Admin/) · [All 19 screenshots](FraudShield-Screenshots/)

## Run on Windows
Extract into a fresh folder, open that folder in VS Code, and run in PowerShell

    .\START_WINDOWS.bat

Python 3.12 and an internet connection for the initial pip install are required. Keep the window open until you finish. The launcher checks /health and opens the browser on http://127.0.0.1:8501 or another free port. Use the address printed by the launcher. No separate Streamlit process, Node installation or API key is required. Stop the app with Ctrl+C.

Manual Windows setup if the batch file fails

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe launch.py

Linux or macOS with Python 3.12

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python launch.py

## Demonstration
- Choose Admin. The dashboard loads 212 payments from the last seven UTC dates on the first run. Click any payment to inspect the score. Admin / Analyst / Customer shortcuts use the public demo credentials below.
- Choose Review queue. Open a payment, compare models and check history. Submit a reason before approving or declining. Held payments do not debit a balance until staff approval.
- Explore Risk map. Red indicates at least one flagged payment in that city. City centres are illustrative. The map uses the latest 1,000 records and shows up to 30 matching rows. The main ledger also shows the latest 1,000. Full exports include every row.
- Choose Simulator to add more payments. Dashboard data refreshes every five seconds. The live indicator controls polling only.
- Under Reports download either a PDF or CSV. The PDF uses Latin-1 text with shortened merchant names. CSV retains full names.
- Sign out, choose Customer, and open Send money. Send INR 500 to priya. Enter the six-digit code displayed in the local email preview. Sign in as priya to see incoming funds under Send money. Use Pay merchant for an ordinary simulated purchase.
- Simulate a large payment on a new device with many recent attempts to see risk review. You can also register a new demo customer.

| Username | Demo password |
|---|---|
| admin | AdminDemo@123 |
| analyst | AnalystDemo@123 |
| customer, priya, arjun | CustomerDemo@123 |

These credentials are public. Keep this demo local. The new project creates its own data/fraudshield.db. It does not import the older Streamlit database.

## Engineering
See docs/ARCHITECTURE.md, docs/DEPLOYMENT.md and /docs on the running app. Python code is in fraudshield/. Editable React and CSS are in web/. The compiled bundle and offline geographic data are included in static/. To edit the UI, use Node.js 24 and run npm ci followed by npm run build inside web/. Reload the browser after rebuilding.

Run the backend tests from the project root with the installed Python interpreter

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

For optional browser testing, install the Playwright Python package and Chromium in a development environment. Start a disposable demo on port 8501 and run python tests/browser_smoke.py. The test creates a payment. No personal data or real transactions should be used.

## Limits
This academic demo uses generated labels and user-supplied risk signals. Its performance does not predict real banking results. The local investigation assistant offers three guided analyses using trained models and account history. It does not use a hosted chatbot. The local email preview is a demonstration and provides no second-factor security. Passwords and tokens should be treated as disposable. No production-grade authentication, bank integration or public hosting is included.
