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

  useEffect(() => {
    fetch(`${API}/evaluation`)
      .then((r) => r.json())
      .then(setEvaluation)
      .catch(() => setError("Backend band hai. Pehle chalao: cd backend && uvicorn main:app --port 8000"));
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
      <header>
        <h1>🛡️ CODShield AI</h1>
        <p>
          Har COD order ko ship karne se pehle score karo — RTO ka risk,
          uski wajah, aur sahi action: ship, call-verify, partial prepaid, ya hold.
        </p>
      </header>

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

              <h3>Next step</h3>
              <p className="next-step">{result.next_step}</p>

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

          <p className="muted">
            ₹ simulation (400 orders): ship-all ₹{sim.ship_all_net_inr.toLocaleString("en-IN")} ·
            flagged block karne par ₹{sim.block_flagged_net_inr.toLocaleString("en-IN")} ·
            CODShield ₹{sim.codshield_net_inr.toLocaleString("en-IN")}.
            Matlab: risky order ko reject karne se zyada fayda use verify/prepaid se convert karne me hai.
          </p>
        </section>
      )}
    </div>
  );
}
