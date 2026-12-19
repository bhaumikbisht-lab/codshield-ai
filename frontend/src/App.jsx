import { useEffect, useState } from "react";

// Dev: Vite on :5173, API on :8000. Production: one service serves both.
const API =
  import.meta.env.VITE_API_URL ||
  (window.location.port === "5173" ? "http://localhost:8000" : "");

const SAMPLES = {
  genuine: {
    label: "Genuine order",
    order: {
      name: "Priya Sharma", phone: "9812345678",
      address: "Flat 402, Sai Heights, MG Road, near City Mall, Pune, 411001",
      pincode: "411001", city: "Pune", order_value: 1499,
      past_orders: 6, past_rto: 0, is_first_order: false,
    },
  },
  risky: {
    label: "Risky order",
    order: {
      name: "xkjqwrt", phone: "12345",
      address: "ghar ke paas aa jana, Mumbai, 110001",
      pincode: "110001", city: "Mumbai", order_value: 4999,
      past_orders: 3, past_rto: 3, is_first_order: false,
    },
  },
  hinglish: {
    label: "Messy Hinglish address",
    order: {
      name: "Rahul Verma", phone: "9812345678",
      address: "bhaiya mandir ke paas wala ghar hai, chowk se left lena, Nanded - 400001",
      pincode: "400001", city: "Nanded", order_value: 3499,
      past_orders: 0, past_rto: 0, is_first_order: true,
    },
  },
  prepaid: {
    label: "Partial-prepaid case",
    order: {
      name: "Amit Patel", phone: "12345",
      address: "Flat 402, Sai Heights, MG Road, Pune, 110001",
      pincode: "110001", city: "Pune", order_value: 2999,
      past_orders: 4, past_rto: 2, is_first_order: false,
    },
  },
};

const ACTION_COLOR = {
  ship: "#1a9e54", call_verify: "#d9930d",
  partial_prepaid: "#e05d1f", hold: "#d92d20",
};

export default function App() {
  const [order, setOrder] = useState(SAMPLES.hinglish.order);
  const [result, setResult] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState("single");
  const [batchText, setBatchText] = useState("");
  const [batch, setBatch] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [threshold, setThreshold] = useState(35);

  useEffect(() => {
    fetch(`${API}/evaluation`)
      .then((r) => r.json())
      .then(setEvaluation)
      .catch(() => setError("Backend band hai. Pehle chalao: cd backend && uvicorn main:app --port 8000"));
    fetch(`${API}/dashboard`).then((r) => r.json()).then(setDashboard).catch(() => {});
  }, []);

  async function score(nextOrder = order) {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API}/score`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...nextOrder,
          order_value: Number(nextOrder.order_value),
          past_orders: Number(nextOrder.past_orders),
          past_rto: Number(nextOrder.past_rto),
        }),
      });
      if (!res.ok) throw new Error("API error");
      setResult(await res.json());
    } catch {
      setError("Backend se connect nahi hua. Chalao: cd backend && uvicorn main:app --port 8000");
    } finally {
      setLoading(false);
    }
  }

  const SAMPLE_CSV = [
    "name,phone,address,pincode,city,order_value,past_orders,past_rto,is_first_order",
    'Priya Sharma,9812345678,"Flat 402, Sai Heights, MG Road, near City Mall, Pune, 411001",411001,Pune,1499,6,0,false',
    'xkjqwrt,12345,"ghar ke paas aa jana, Mumbai, 110001",110001,Mumbai,4999,3,3,false',
    'Rahul Verma,9812345678,"bhaiya mandir ke paas wala ghar hai, chowk se left lena, Nanded - 400001",400001,Nanded,3499,0,0,true',
    'Amit Patel,12345,"Flat 402, Sai Heights, MG Road, Pune, 110001",110001,Pune,2999,4,2,false',
    'Sneha Rao,9822011223,"House No. 12, Station Road, near Railway Station, Nagpur, 440001",440001,Nagpur,899,2,0,false',
  ].join("\n");

  function parseCsv(text) {
    // Small CSV parser handling quoted fields with commas.
    const rows = [];
    let row = [], field = "", inQuotes = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (inQuotes) {
        if (c === '"' && text[i + 1] === '"') { field += '"'; i++; }
        else if (c === '"') inQuotes = false;
        else field += c;
      } else if (c === '"') inQuotes = true;
      else if (c === ",") { row.push(field); field = ""; }
      else if (c === "\n") { row.push(field); rows.push(row); row = []; field = ""; }
      else if (c !== "\r") field += c;
    }
    if (field || row.length) { row.push(field); rows.push(row); }
    const [header, ...lines] = rows.filter((r) => r.length > 1);
    return lines.map((cols) => {
      const o = {};
      header.forEach((h, i) => { o[h.trim()] = (cols[i] || "").trim(); });
      return {
        name: o.name, phone: o.phone, address: o.address,
        pincode: o.pincode, city: o.city,
        order_value: Number(o.order_value), past_orders: Number(o.past_orders || 0),
        past_rto: Number(o.past_rto || 0),
        is_first_order: o.is_first_order === "true" || o.is_first_order === "1",
      };
    });
  }

  async function scoreBatch() {
    setError("");
    try {
      const orders = parseCsv(batchText || SAMPLE_CSV);
      const res = await fetch(`${API}/score-batch`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ orders }),
      });
      if (!res.ok) throw new Error("API error");
      setBatch(await res.json());
    } catch {
      setError("Batch score nahi hua — CSV format check karo (header waisa hi rakho jaisa sample me hai).");
    }
  }

  function loadSample(key) {
    const sample = SAMPLES[key].order;
    setOrder(sample);
    score(sample);
  }

  const set = (field) => (e) =>
    setOrder({ ...order, [field]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  const sim = evaluation?.rupee_simulation;
  const metrics = evaluation?.metrics;

  return (
    <div className="page">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">₹</div>
          <div>
            <h1>CODShield AI</h1>
            <p>Merchant dispatch desk</p>
          </div>
        </div>
        <p className="side-note">
          Har COD order ko ship karne se pehle score karo — RTO ka risk,
          uski wajah, aur sahi action: ship, call-verify, partial prepaid, ya hold.
        </p>
        <div className="side-stats">
          <span>Precision <b>53.7%</b></span>
          <span>ML precision <b>60.3%</b></span>
          <span>AUC <b>0.708</b></span>
        </div>
      </aside>
      <div className="content">

      <div className="tabs">
        {[["single", "Single order"], ["batch", "Batch CSV"], ["dashboard", "Merchant dashboard"]].map(
          ([key, label]) => (
            <button key={key} className={tab === key ? "tab active" : "tab"}
              onClick={() => setTab(key)}>{label}</button>
          )
        )}
      </div>

      {tab === "batch" && (
        <section className="card">
          <h2>Batch scoring — aaj ke saare COD orders ek saath</h2>
          <p className="muted">
            CSV paste karo (ya khali chhodo, sample chalega). Merchant subah
            dispatch se pehle yahi karta hai: kaun ship, kisko call, kisko prepaid link.
          </p>
          <textarea rows={7} value={batchText} placeholder={SAMPLE_CSV}
            onChange={(e) => setBatchText(e.target.value)} />
          <button className="primary" onClick={scoreBatch}>Batch score karo</button>
          {batch && (
            <>
              <div className="stats" style={{ marginTop: 18 }}>
                <div><b>{batch.total_orders}</b><span>Total orders · ₹{batch.total_order_value_inr.toLocaleString("en-IN")}</span></div>
                <div><b>{batch.action_counts.ship} ship</b><span>{batch.action_counts.call_verify} call-verify · {batch.action_counts.partial_prepaid} prepaid · {batch.action_counts.hold} hold</span></div>
                <div><b>₹{batch.expected_rto_loss_inr.toLocaleString("en-IN")}</b><span>Expected RTO loss is batch me (~{batch.expected_rto_orders} orders)</span></div>
                <div><b>₹{batch.prepaid_to_collect_inr.toLocaleString("en-IN")}</b><span>Partial prepaid collect karna hai</span></div>
              </div>
              <h3>Sabse risky orders pehle</h3>
              <ul>
                {batch.results.map((r, i) => (
                  <li key={i}>
                    <b>{r.score}</b> · {r.name} ({r.city}) · ₹{r.order_value.toLocaleString("en-IN")} ·{" "}
                    {r.action_label} — {r.top_reason}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}

      {tab === "dashboard" && dashboard && (
        <section className="card">
          <h2>Merchant dashboard — demo dataset ke {dashboard.total_orders} orders</h2>
          <div className="stats">
            <div><b>₹{dashboard.total_order_value_inr.toLocaleString("en-IN")}</b><span>Total COD value</span></div>
            <div><b>{dashboard.flagged_orders}</b><span>Flagged orders (score 35+)</span></div>
            <div><b>₹{dashboard.expected_rto_loss_inr.toLocaleString("en-IN")}</b><span>Expected RTO loss bina action ke</span></div>
            <div><b>₹{dashboard.prepaid_to_collect_inr.toLocaleString("en-IN")}</b><span>Partial prepaid se collect hoga</span></div>
          </div>
          <h3>Action split</h3>
          {Object.entries(dashboard.action_counts).map(([action, count]) => (
            <div className="band" key={action}>
              <span>{action.replace("_", " ")}</span>
              <div className="bar small">
                <div style={{ width: `${(count / dashboard.total_orders) * 100}%`, background: ACTION_COLOR[action] }} />
              </div>
              <b>{count}</b>
            </div>
          ))}
          <h3>Sabse risky 10 orders</h3>
          <ul>
            {dashboard.riskiest_orders.map((r, i) => (
              <li key={i}><b>{r.score}</b> · {r.name} ({r.city}) · {r.action_label} — {r.top_reason}</li>
            ))}
          </ul>
        </section>
      )}

      {tab === "single" && (<>
      <div className="samples">
        {Object.entries(SAMPLES).map(([key, s]) => (
          <button key={key} onClick={() => loadSample(key)}>{s.label}</button>
        ))}
      </div>

      <main>
        <section className="card">
          <h2>Order details</h2>
          <label>Customer name<input value={order.name} onChange={set("name")} /></label>
          <label>Phone<input value={order.phone} onChange={set("phone")} /></label>
          <label>Address<textarea rows={3} value={order.address} onChange={set("address")} /></label>
          <div className="row">
            <label>City<input value={order.city} onChange={set("city")} /></label>
            <label>Pincode<input value={order.pincode} onChange={set("pincode")} /></label>
          </div>
          <div className="row">
            <label>Order value (₹)<input type="number" value={order.order_value} onChange={set("order_value")} /></label>
            <label>Past orders<input type="number" value={order.past_orders} onChange={set("past_orders")} /></label>
            <label>Past RTO<input type="number" value={order.past_rto} onChange={set("past_rto")} /></label>
          </div>
          <label className="check">
            <input type="checkbox" checked={order.is_first_order} onChange={set("is_first_order")} />
            First order hai
          </label>
          <button className="primary" onClick={() => score()} disabled={loading}>
            {loading ? "Score kar raha hai…" : "Score karo"}
          </button>
          {error && <p className="error">{error}</p>}
        </section>

        <section className="card result">
          <h2>Risk result</h2>
          {!result && <p className="muted">Upar se ek sample chuno ya order bhar ke “Score karo” dabao.</p>}
          {result && (
            <>
              <div className="score-wrap">
                <div className="score" style={{ color: ACTION_COLOR[result.action] }}>
                  {result.score}
                </div>
                <div>
                  <div className="action" style={{ color: ACTION_COLOR[result.action] }}>
                    {result.action_label}
                  </div>
                  <div className="muted">
                    Estimated RTO chance {(result.estimated_rto_probability * 100).toFixed(0)}%
                    {" · "}₹{result.expected_loss_inr} expected loss
                  </div>
                  {result.prepaid_amount > 0 && (
                    <div className="prepaid">
                      Prepaid mango: <b>₹{result.prepaid_amount.toLocaleString("en-IN")}</b>
                      {" "}· baaki COD ₹{result.cod_amount_remaining.toLocaleString("en-IN")}
                    </div>
                  )}
                </div>
              </div>
              <div className="bar">
                <div style={{ width: `${result.score}%`, background: ACTION_COLOR[result.action] }} />
              </div>

              <h3>Score kyun itna hai?</h3>
              {result.reasons.length === 0 && <p>✅ Koi risk signal nahi mila.</p>}
              <ul>
                {result.reasons.map((r) => <li key={r}>{r}</li>)}
              </ul>

              {result.counterfactuals.length > 0 && (
                <>
                  <h3>Ye fix karo, score gir jayega</h3>
                  <ul>
                    {result.counterfactuals.map((f) => (
                      <li key={f.fix}>{f.fix} → score <b>{f.score_after_fix}</b> ho jayega</li>
                    ))}
                  </ul>
                </>
              )}

              {result.ml_rto_probability !== undefined && (
                <p className="muted">
                  ML model ki second opinion: RTO probability{" "}
                  <b>{Math.round(result.ml_rto_probability * 100)}%</b>{" "}
                  (logistic regression, rule score se alag seekha hua)
                </p>
              )}

              <h3>Next step</h3>
              <p className="next-step">{result.next_step}</p>
              <div className="samples">
                <a className="action-link" target="_blank" rel="noreferrer"
                  href={`https://wa.me/91${String(order.phone).replace(/\D/g, "").slice(-10)}?text=${encodeURIComponent(
                    result.action === "partial_prepaid"
                      ? `Namaste ${order.name}, aapke COD order ke liye sirf Rs ${result.prepaid_amount} advance confirm karna hai, baaki Rs ${result.cod_amount_remaining} delivery par. Payment link bhej raha hu.`
                      : `Namaste ${order.name}, aapka Rs ${order.order_value} ka COD order confirm karna tha. Address aur delivery par payment ready rahega?`
                  )}`}>
                  WhatsApp par bhejo
                </a>
                {result.prepaid_amount > 0 && (
                  <button onClick={() => navigator.clipboard?.writeText(
                    `CODShield partial-prepaid: Rs ${result.prepaid_amount} advance, baaki Rs ${result.cod_amount_remaining} COD. (Demo link — production me Razorpay payment link yahan aayega)`
                  )}>
                    Prepaid link message copy karo
                  </button>
                )}
              </div>

              <h3>Address se jo samjha ({result.parsed_address.source})</h3>
              <p className="muted">
                House: {result.parsed_address.house_no || "—"} · Street:{" "}
                {result.parsed_address.street || "—"} · Landmark:{" "}
                {result.parsed_address.landmark || "—"} · City:{" "}
                {result.parsed_address.city || "—"} · Pincode:{" "}
                {result.parsed_address.pincode || "—"}
              </p>
            </>
          )}
        </section>
      </main>
      </>)}

      {evaluation && (
        <section className="card evaluation">
          <h2>Evaluation — {evaluation.evaluation_method}</h2>
          <div className="stats">
            <div><b>{(metrics.precision * 100).toFixed(1)}%</b><span>Precision (flag kiye orders me sach me RTO)</span></div>
            <div><b>{(metrics.recall * 100).toFixed(1)}%</b><span>Recall (saare RTO me se pakde gaye)</span></div>
            <div><b>{evaluation.auc}</b><span>AUC (ranking quality)</span></div>
            <div><b>₹{sim.per_1000_orders_gain_vs_ship_all_inr.toLocaleString("en-IN")}</b><span>Gain per 1,000 orders vs ship-all</span></div>
          </div>

          <h3>Score band vs asal RTO rate (calibration)</h3>
          {evaluation.score_bands.map((b) => (
            <div className="band" key={b.band}>
              <span>{b.band} (n={b.orders})</span>
              <div className="bar small">
                <div style={{ width: `${(b.rto_rate || 0) * 100}%` }} />
              </div>
              <b>{b.rto_rate === null ? "—" : `${Math.round(b.rto_rate * 100)}% RTO`}</b>
            </div>
          ))}

          {evaluation.ml_benchmark && (
            <>
              <h3>Rule scorer vs ML model (same held-out orders)</h3>
              <div className="stats">
                <div><b>{evaluation.auc}</b><span>Rule scorer AUC · precision {(metrics.precision * 100).toFixed(1)}% · recall {(metrics.recall * 100).toFixed(1)}%</span></div>
                <div><b>{evaluation.ml_benchmark.auc}</b><span>ML (logistic regression) AUC · precision {(evaluation.ml_benchmark.metrics_at_0_5.precision * 100).toFixed(1)}% · recall {(evaluation.ml_benchmark.metrics_at_0_5.recall * 100).toFixed(1)}%</span></div>
              </div>
              <p className="muted">{evaluation.ml_benchmark.note} ML ne sabse zyada weight diya:{" "}
                {evaluation.ml_benchmark.feature_importance.slice(0, 3).map((f) => f.feature.replaceAll("_", " ")).join(", ")}.</p>
            </>
          )}

          <h3>Threshold explorer — merchant apna tradeoff chune</h3>
          <div className="samples">
            {evaluation.threshold_sweep.map((t) => (
              <button key={t.threshold} onClick={() => setThreshold(t.threshold)}
                className={threshold === t.threshold ? "tab active" : "tab"}>
                Flag ≥ {t.threshold}
              </button>
            ))}
          </div>
          {evaluation.threshold_sweep.filter((t) => t.threshold === threshold).map((t) => (
            <p className="muted" key={t.threshold}>
              Threshold {t.threshold}: precision {(t.precision * 100).toFixed(1)}% ·
              recall {(t.recall * 100).toFixed(1)}% · F1 {t.f1} ·
              TP {t.tp} / FP {t.fp} / FN {t.fn} / TN {t.tn}.
              Threshold kam = zyada RTO pakde, zyada genuine disturb. Zyada = ulta.
            </p>
          ))}

          <p className="muted">
            ₹ simulation (400 orders): ship-all ₹{sim.ship_all_net_inr.toLocaleString("en-IN")} ·
            flagged block karne par ₹{sim.block_flagged_net_inr.toLocaleString("en-IN")} ·
            CODShield ₹{sim.codshield_net_inr.toLocaleString("en-IN")}.
            Matlab: risky order ko reject karne se zyada fayda use verify/prepaid se convert karne me hai.
          </p>
        </section>
      )}
      </div>
    </div>
  );
}
