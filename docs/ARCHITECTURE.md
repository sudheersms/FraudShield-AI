# Application design

The browser loads a prebuilt React client from FastAPI and calls same-origin JSON endpoints with an eight-hour session token stored in sessionStorage. The API enforces staff and customer roles. SQLite uses WAL mode. Monetary amounts are stored as integer paise. Account balances and review decisions are updated within a single write transaction.

## Scoring
A fixed seed generates 12,000 synthetic records and probabilistic labels. A stratified split holds out 3,000 rows. Only the training set fits the scaler and classifiers. Logistic regression drives the policy. Random forest and gradient boosting supply alternative scores. The Model lab displays held-out metrics at a threshold of 0.40. Average precision summarizes precision and recall across thresholds.

The score is the rounded logistic model probability times 100. Below 40, a payment is approved if funds cover it. Scores of 40 to under 75 go to review, and 75 or above are held. The flagged count includes resolved payments meeting the threshold. Pending value sums unresolved payments. Neither measure proves fraud.

Each standardized feature multiplied by its fitted coefficient contributes to log-odds. The intercept plus all contributions reconstructs the unrounded logit. Contributions describe model behaviour only. Case assistance uses these coefficients, prior outgoing payments and predictions from all three classifiers. Training restarts on each API launch. Stored cases retain their original score.

## Transfers
POST /transfers/request binds the payload to the authenticated owner and a random reference. Only the latest challenge for an account is valid. The code expires after five minutes or five failed attempts. POST /transfers/confirm consumes it atomically. A low-risk transfer debits and credits together. Pending payments credit the receiver only after staff approval. Repeated approvals return HTTP 409. GET /incoming shows credited transfers. The demo OTP applies only to peer transfers.

## Reporting
The ledger uses synthetic customers. Some historical demo payments use randomly assigned locations. Markers indicate approximate city centres, not exact device locations. The map uses world-atlas data derived from Natural Earth. See THIRD_PARTY.txt for license information.
