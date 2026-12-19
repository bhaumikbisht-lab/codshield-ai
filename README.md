# CODShield AI — Explainable COD RTO Risk Scorer with Partial-Prepaid Conversion

**Live demo:** https://codshield-ai.onrender.com (free tier — first load after idle can take ~30–60s to wake)

Cash-on-delivery (COD) is how much of India shops, but it has a costly
failure mode: the parcel travels to the customer, nobody accepts/pays,
and it travels back. That is an **RTO (return to origin)**. The merchant
pays forward + return shipping and earns nothing.

CODShield AI scores every COD order **before dispatch** and answers three
questions a merchant actually has:

1. **How risky is this order?** — a 0–100 score.
2. **Why?** — every point is explained in plain language.
3. **What should I do?** — ship it, call-verify it, ask for a small
   partial prepaid (rest stays COD), or hold it.

The interface and every score explanation are available in **English
(default), Hindi and Marathi** — switch language in the sidebar; the
API takes a `lang` field (`en` | `hi` | `mr`) and returns reasons,
action labels and next-step messages in that language. The score itself
never changes with language.

The key idea is **conversion, not rejection**. Blocking every risky order
also blocks genuine customers. A small partial-prepaid ask
(max(₹99, 10% of order value)) filters fake orders while a genuine
customer still pays most of the amount on delivery.

## Demo

Sample orders in the UI are realistic merchant scenarios, one per
action band: a regular customer (score 0, ship), an address that needs
fixing — messy Hinglish text, house number missing, pincode of another
city (score 45, call-verify; the parser still extracts the landmark),
a partial-prepaid case (score 60, ask ₹300), and a repeat-returns
customer with a mistyped phone number (score 82, hold). Every result also shows **counterfactuals** —
"fix this one thing and the score drops to X" — so a risky order becomes
a repair conversation instead of a silent rejection.

## Architecture

```mermaid
flowchart LR
    A[Checkout order] --> B[Address parser<br/>Gemini if key present,<br/>rule fallback always]
    B --> C[Explainable scorer<br/>weighted signals + reasons]
    C --> D{Action band}
    D -->|0-34| E[Ship]
    D -->|35-59| F[Call / WhatsApp verify]
    D -->|60-79| G[Partial prepaid link<br/>rest COD]
    D -->|80+| H[Hold]
    I[Synthetic orders<br/>hidden-segment generator] --> J[Evaluation<br/>4-fold CV + ₹ simulation]
    C -.same scorer.-> J
```

- `backend/main.py` — FastAPI routes only: `POST /score`,
  `POST /parse-address`, `GET /evaluation`, `GET /health`
- `backend/scorer.py` — weighted scoring, reasons, actions,
  expected-loss-in-₹ and counterfactual fixes
- `backend/address_parser.py` — Gemini parsing of messy Hinglish
  addresses with a deterministic regex/rule fallback (no key, no
  network, still works; the response says which layer answered)
- `backend/generate_data.py` — 400 synthetic orders (see methodology)
- `backend/evaluate.py` — cross-validated metrics + rupee simulation
- `backend/ml_model.py` — logistic-regression benchmark (from scratch)
- `backend/batch.py` — batch scoring: a day of orders in, dispatch
  action plan + rupees at risk out (`POST /score-batch`, `GET /dashboard`)
- `frontend/` — React app with three tabs: single order (with WhatsApp
  verify / prepaid-link actions), batch CSV scoring, and a merchant
  dashboard; evaluation panel includes rule-vs-ML comparison and a
  threshold explorer

## Scoring logic

Weights are set **a priori** from domain logic — past behaviour is the
strongest signal, address/phone problems are fixable signals,
name/landmark are weak ones — and are not fitted on the evaluation data.

| Signal | Points |
|---|---:|
| Past RTO ≥ 2 | +25 |
| Past RTO = 1 | +12 |
| Pincode–city mismatch | +20 |
| Address incomplete (house no./street missing) | +15 |
| Phone invalid or repeat-cancelled number | +15 |
| First order + value > ₹3,000 | +10 |
| Gibberish/random-letter name | +8 |
| Landmark missing | +7 |

Score is capped at 100. Action bands:

| Score | Action |
|---|---|
| 0–34 | Ship |
| 35–59 | Call-verify before dispatch |
| 60–79 | Partial prepaid: max(₹99, 10% of value), rest COD |
| 80+ | Hold — do not ship without verification |

Why a weighted score and not only an ML model? We benchmarked one:
a logistic regression written from scratch (`backend/ml_model.py`,
gradient descent + L2, no sklearn) trained on the same CV folds.
Result below. The rule scorer stays the default because every point is
auditable by the merchant who has to act on it; the ML probability is
shown in the UI as a second opinion. Once real labelled orders exist,
gradient boosting joins the same benchmark.

## Synthetic data — methodology and honesty note

There is no public dataset of Indian COD orders with RTO labels, so the
400 orders here are synthetic. The generator is designed to avoid the
classic trap of **circular evaluation** (label made from the same rules
the scorer uses, so accuracy looks perfect for a useless reason):

- Each order starts from a **hidden customer segment** (genuine /
  careless / fake-impulsive) and hidden traits (intent, reachability,
  cash-readiness) that are never written to the CSV.
- Observable features (past RTOs, address quality, phone validity,
  pincode mismatch, name, order value) are sampled *noisily* from those
  traits. One sloppy checkout session produces several sloppy fields at
  once, the way real fake orders look.
- The label is drawn from a hidden RTO probability built from the
  traits plus delivery-day luck. The scorer's weights play no part in
  generating labels.

So the numbers below show the scorer's signals carry real information
about the hidden traits — the same situation as production, where the
true reason for an RTO is never fully observed. They do **not** prove
real-world accuracy; that needs a merchant's actual order history.
Overall synthetic RTO rate: 31.8%.

## Evaluation results

4-fold stratified cross-validation (100 orders held out per fold, every
order scored once as held-out data, metrics pooled). A single 300/100
split was replaced because with 100 orders one unlucky split swings
precision by 15+ points. Flag = score ≥ 35.

- **Precision 53.7%** — of flagged orders, over half truly RTO
- **Recall 34.6%** — of all RTO orders, a third are caught before dispatch
- **F1 0.421, AUC 0.708**
- Confusion: TP 44, FP 38, FN 83, TN 235

Calibration — does a higher score actually mean more RTO?

| Score band | Orders | Actual RTO rate |
|---|---:|---:|
| 0–34 ship | 318 | 26% |
| 35–59 call-verify | 65 | 48% |
| 60–79 partial prepaid | 15 | 73% |
| 80+ hold | 2 | 100% (n=2, treat with care) |

The bands rise monotonically: a partial-prepaid-band order is roughly
**3× as likely to RTO** as a ship-band order. That separation — not any
single accuracy number — is what makes the action bands worth acting on.

**Rule scorer vs ML benchmark (identical held-out orders):** rule scorer
AUC 0.708, precision 53.7% at recall 34.6%. Logistic regression AUC
0.697, precision **60.3% at the same 34.6% recall**. So the ML model
ranks about as well and is more precise at that operating point, while
the rule scorer wins on auditability — which is why the product shows
both: rule score + reasons for the decision, ML probability as a second
opinion. The ML model's largest learned weights are address-incomplete
and landmark-missing, agreeing with the domain logic.

### Rupee simulation (assumptions stated, argue with them)

Assumptions: RTO cost ₹120/order (forward + return shipping), gross
margin 25% of order value, call-verify costs ₹10 and prevents 50% of
would-be RTOs, partial prepaid prevents 60% of would-be RTOs but 15% of
genuine customers in that band abandon, hold = not shipped.

Net per 400 held-out orders:

| Policy | Net |
|---|---:|
| Ship everything | ₹120,692 |
| Block every flagged order | ₹107,928 |
| **CODShield (verify / prepaid / hold by band)** | **₹122,601** |

CODShield gains **₹1,908 per 400 orders (₹4,771 per 1,000)** over
shipping everything, and **₹14,673 per 400** over blocking flagged
orders — because blocking throws away genuine customers' margin.
Converting risky orders beats rejecting them; that is the product.

## Run it

Backend (Python 3.10+):

```bash
cd backend
python generate_data.py        # regenerates data/orders.csv (seed 42)
python evaluate.py             # prints metrics + ₹ simulation
python -m unittest test_codshield -v
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Optional: set `GEMINI_API_KEY` in the environment to enable Gemini
address parsing. Without it, the rule parser is used and everything
still works. Never commit a key.

Frontend (Node 18+):

```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

API example:

```bash
curl -X POST http://localhost:8000/score -H "Content-Type: application/json" -d '{
  "name": "Rahul Verma", "phone": "9812345678",
  "address": "bhaiya mandir ke paas wala ghar hai, chowk se left lena, Nanded - 400001",
  "pincode": "400001", "city": "Nanded", "order_value": 3499,
  "past_orders": 0, "past_rto": 0, "is_first_order": true
}'
# -> score 45, call_verify, reasons: pincode mismatch +20,
#    address incomplete +15, first-order high value +10
```

## Deploy (one URL, free tier)

The Dockerfile builds the React frontend and lets FastAPI serve the page
and the API from a single service, so the whole demo is one link:

```bash
docker build -t codshield-ai .
docker run -p 8000:8000 codshield-ai   # http://localhost:8000
```

On Render: New → Blueprint → connect this repo (`render.yaml` is included,
free plan, Singapore region, health check on `/health`). Note the free
tier sleeps when idle, so the first load after a break can take ~30–60s —
open the link once before showing it to anyone.

## Limitations

- Synthetic data: signal strengths and the ₹ simulation assumptions
  need validation on a real merchant's orders before any production claim.
- Recall is modest by design — the threshold favours not disturbing
  genuine customers; a merchant can trade precision/recall by moving it
  (the evaluation includes a threshold sweep).
- City–pincode map covers 12 cities by prefix; production needs the
  full India Post pincode directory.
- Phone/name checks are heuristics and must be monitored for false
  positives across regions and naming conventions.
- Partial-prepaid prevention/abandonment rates are assumptions, not
  measured conversion data.

## Future work

- Pilot on real merchant data; benchmark ML models against this baseline
- Razorpay payment-link integration for the partial-prepaid ask, with
  webhook confirmation before dispatch
- WhatsApp verification flow for the call-verify band
- Checkout-time address assistance (pincode autocomplete, landmark
  prompt) — fix the address before it becomes a risk signal
- Feedback loop: learn from actual delivery outcomes, with label-delay
  handling, and per-merchant threshold tuning
