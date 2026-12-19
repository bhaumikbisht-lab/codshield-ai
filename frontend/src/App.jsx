import { useEffect, useState } from "react";
import { STRINGS } from "./i18n.js";

// Dev: Vite on :5173, API on :8000. Production: one service serves both.
const API =
  import.meta.env.VITE_API_URL ||
  (window.location.port === "5173" ? "http://localhost:8000" : "");

const SAMPLES = {
  regular: {
    labelKey: "genuine",
    order: {
      name: "Priya Sharma", phone: "9822041736",
      address: "Flat 402, Sai Heights, MG Road, near City Mall, Pune, 411001",
      pincode: "411001", city: "Pune", order_value: 1499,
      past_orders: 6, past_rto: 0, is_first_order: false,
    },
  },
  addressFix: {
    labelKey: "messy",
    order: {
      name: "Rahul Verma", phone: "9823174605",
      address: "bhaiya mandir ke paas wala ghar hai, chowk se left lena, Nanded - 400001",
      pincode: "400001", city: "Nanded", order_value: 3499,
      past_orders: 0, past_rto: 0, is_first_order: true,
    },
  },
  prepaid: {
    labelKey: "prepaidCase",
    order: {
      name: "Amit Patel", phone: "989023176",
      address: "MG Road, Pune, 411001",
      pincode: "411001", city: "Pune", order_value: 2999,
      past_orders: 4, past_rto: 2, is_first_order: false,
    },
  },
  repeatReturns: {
    labelKey: "risky",
    order: {
      name: "Suresh Yadav", phone: "981204736",
      address: "Main Bazaar, Mumbai, 110001",
      pincode: "110001", city: "Mumbai", order_value: 4999,
      past_orders: 5, past_rto: 3, is_first_order: false,
    },
  },
};

const SAMPLE_CSV = [
  "name,phone,address,pincode,city,order_value,past_orders,past_rto,is_first_order",
  'Priya Sharma,9822041736,"Flat 402, Sai Heights, MG Road, near City Mall, Pune, 411001",411001,Pune,1499,6,0,false',
  'Suresh Yadav,981204736,"Main Bazaar, Mumbai, 110001",110001,Mumbai,4999,5,3,false',
  'Rahul Verma,9823174605,"bhaiya mandir ke paas wala ghar hai, chowk se left lena, Nanded - 400001",400001,Nanded,3499,0,0,true',
  'Amit Patel,989023176,"MG Road, Pune, 411001",411001,Pune,2999,4,2,false',
  'Sneha Rao,9822011223,"House No. 12, Station Road, near Railway Station, Nagpur, 440001",440001,Nagpur,899,2,0,false',
].join("\n");

const ACTION_COLOR = {
  ship: "#1a9e54", call_verify: "#d9930d",
  partial_prepaid: "#e05d1f", hold: "#d92d20",
};

export default function App() {
  const [lang, setLang] = useState("en");
  const t = STRINGS[lang];
  const [order, setOrder] = useState(SAMPLES.addressFix.order);
  const [result, setResult] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState("single");
  const [batchText, setBatchText] = useState("");
  const [batch, setBatch] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [threshold, setThreshold] = useState(35);
  const [activeSample, setActiveSample] = useState("addressFix");

  useEffect(() => {
    score(SAMPLES.addressFix.order, "en");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    fetch(`${API}/evaluation`)
      .then((r) => r.json())
      .then(setEvaluation)
      .catch(() => setError(STRINGS.en.backendDown));
  }, []);

  useEffect(() => {
    fetch(`${API}/dashboard?lang=${lang}`)
      .then((r) => r.json()).then(setDashboard).catch(() => {});
    if (result) score(order, lang);
    if (batch) scoreBatch(lang);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  async function score(nextOrder = order, useLang = lang) {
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
          lang: useLang,
        }),
      });
      if (!res.ok) throw new Error("API error");
      setResult(await res.json());
    } catch {
      setError(t.backendDown);
    } finally {
      setLoading(false);
    }
  }

  function parseCsv(text) {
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

  async function scoreBatch(useLang = lang) {
    setError("");
    try {
      const orders = parseCsv(batchText || SAMPLE_CSV);
      const res = await fetch(`${API}/score-batch`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ orders, lang: useLang }),
      });
      if (!res.ok) throw new Error("API error");
      setBatch(await res.json());
    } catch {
      setError(t.batchError);
    }
  }

  function loadSample(key) {
    const sample = SAMPLES[key].order;
    setActiveSample(key);
    setOrder(sample);
    score(sample);
  }

  const set = (field) => (e) =>
    setOrder({ ...order, [field]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  function download(filename, text) {
    const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
    const a = document.createElement("a");
    a.href = url; a.download = filename; a.click();
    URL.revokeObjectURL(url);
  }
  function resultsCsv(b) {
    const esc = (v) => `"${String(v).replaceAll('"', '""')}"`;
    return [
      "order_id,name,city,order_value,score,action,top_reason",
      ...b.results.map((r) => [r.order_id, esc(r.name), r.city, r.order_value, r.score, r.action, esc(r.top_reason)].join(",")),
    ].join("\n");
  }

  const sim = evaluation?.rupee_simulation;
  const metrics = evaluation?.metrics;
  const inr = (n) => n.toLocaleString("en-IN");

  return (
    <div className="page">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">₹</div>
          <div>
            <h1>CODShield AI</h1>
            <p>{t.desk}</p>
          </div>
        </div>
        <div className="lang-switch">
          {[["en", "English"], ["hi", "हिंदी"], ["mr", "मराठी"]].map(([code, label]) => (
            <button key={code} className={lang === code ? "lang active" : "lang"}
              onClick={() => setLang(code)}>{label}</button>
          ))}
        </div>
        <p className="side-note">{t.sideNote}</p>
        <div className="side-stats">
          <span>{t.statLangs} <b>EN · हिंदी · मराठी</b></span>
          <span>{t.statActions} <b>4</b></span>
          <span>{t.statOrders} <b>400</b></span>
        </div>
        <p className="side-note" style={{ fontSize: 12, marginTop: 14 }}>{t.demoNote}</p>
        <div className="side-foot">
          <a href="https://github.com/bhaumikbisht-lab/codshield-ai" target="_blank" rel="noreferrer">
            {t.codeOnGithub} ↗
          </a>
          <span>{t.builtWith}</span>
          <span>{t.byline}</span>
        </div>
      </aside>

      <div className="content">
        <header className="hero">
          <h2>{t.heroTitle}</h2>
          <p>{t.heroSub}</p>
          <div className="legend">
            <span><i style={{ background: ACTION_COLOR.ship }} />0–34 {t.ship}</span>
            <span><i style={{ background: ACTION_COLOR.call_verify }} />35–59 {t.callVerify}</span>
            <span><i style={{ background: ACTION_COLOR.partial_prepaid }} />60–79 {t.prepaid}</span>
            <span><i style={{ background: ACTION_COLOR.hold }} />80+ {t.hold}</span>
          </div>
          <p className="hero-by">
            {t.byline} ·{" "}
            <a href="https://github.com/bhaumikbisht-lab/codshield-ai" target="_blank" rel="noreferrer">{t.codeOnGithub} ↗</a>
            {" · "}<a href="#evaluation">{t.evalTitle} ↓</a>
          </p>
        </header>
        <div className="tabs">
          {[["single", t.tabSingle], ["batch", t.tabBatch], ["dashboard", t.tabDashboard]].map(
            ([key, label]) => (
              <button key={key} className={tab === key ? "tab active" : "tab"}
                onClick={() => setTab(key)}>{label}</button>
            )
          )}
        </div>

        {tab === "batch" && (
          <section className="card">
            <h2>{t.batchTitle}</h2>
            <p className="muted">{t.batchNote}</p>
            <textarea rows={7} value={batchText} placeholder={SAMPLE_CSV}
              onChange={(e) => setBatchText(e.target.value)} />
            <div className="samples" style={{ marginTop: 12 }}>
              <label className="action-link" style={{ cursor: "pointer" }}>
                {t.uploadCsv}
                <input type="file" accept=".csv,text/csv" style={{ display: "none" }}
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) f.text().then(setBatchText);
                  }} />
              </label>
              <button onClick={() => download("codshield-template.csv", SAMPLE_CSV)}>
                {t.downloadTemplate}
              </button>
              {batch && (
                <button onClick={() => download("codshield-results.csv", resultsCsv(batch))}>
                  {t.exportResults}
                </button>
              )}
            </div>
            <button className="primary" onClick={() => scoreBatch()}>{t.batchBtn}</button>
            {error && <p className="error">{error}</p>}
            {batch && (
              <>
                <div className="stats" style={{ marginTop: 18 }}>
                  <div><b>{batch.total_orders}</b><span>{t.totalOrders} · ₹{inr(batch.total_order_value_inr)}</span></div>
                  <div><b>{batch.action_counts.ship} {t.ship}</b><span>{batch.action_counts.call_verify} {t.callVerify} · {batch.action_counts.partial_prepaid} {t.prepaid} · {batch.action_counts.hold} {t.hold}</span></div>
                  <div><b>₹{inr(batch.expected_rto_loss_inr)}</b><span>{t.batchLoss} (~{batch.expected_rto_orders} {t.ordersWord})</span></div>
                  <div><b>₹{inr(batch.prepaid_to_collect_inr)}</b><span>{t.prepaidCollect}</span></div>
                </div>
                <h3>{t.riskiest}</h3>
                <div className="table-wrap">
                  <table>
                    <thead><tr>
                      <th>{t.colScore}</th><th>{t.colCustomer}</th><th>{t.colValue}</th>
                      <th>{t.colAction}</th><th>{t.colReason}</th>
                    </tr></thead>
                    <tbody>
                      {batch.results.map((r) => (
                        <tr key={r.order_id}>
                          <td><b style={{ color: ACTION_COLOR[r.action] }}>{r.score}</b></td>
                          <td>{r.name} ({r.city})</td>
                          <td>₹{inr(r.order_value)}</td>
                          <td>{r.action_label}</td>
                          <td>{r.top_reason}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </section>
        )}

        {tab === "dashboard" && dashboard && (
          <section className="card">
            <h2>{t.dashTitle} — {dashboard.total_orders} {t.ordersWord}</h2>
            <div className="stats">
              <div><b>₹{inr(dashboard.total_order_value_inr)}</b><span>{t.totalCod}</span></div>
              <div><b>{dashboard.flagged_orders}</b><span>{t.flagged}</span></div>
              <div><b>₹{inr(dashboard.expected_rto_loss_inr)}</b><span>{t.dashLoss}</span></div>
              <div><b>₹{inr(dashboard.prepaid_to_collect_inr)}</b><span>{t.prepaidCollect}</span></div>
            </div>
            <h3>{t.actionSplit}</h3>
            {Object.entries(dashboard.action_counts).map(([action, count]) => (
              <div className="band" key={action}>
                <span>{{ ship: t.ship, call_verify: t.callVerify, partial_prepaid: t.prepaid, hold: t.hold }[action]}</span>
                <div className="bar small">
                  <div style={{ width: `${(count / dashboard.total_orders) * 100}%`, background: ACTION_COLOR[action] }} />
                </div>
                <b>{count}</b>
              </div>
            ))}
            <h3>{t.riskiest10}</h3>
            <div className="table-wrap">
              <table>
                <thead><tr>
                  <th>{t.colScore}</th><th>{t.colOrder}</th><th>{t.colValue}</th>
                  <th>{t.colAction}</th><th>{t.colReason}</th>
                </tr></thead>
                <tbody>
                  {dashboard.riskiest_orders.map((r) => (
                    <tr key={r.order_id}>
                      <td><b style={{ color: ACTION_COLOR[r.action] }}>{r.score}</b></td>
                      <td>#{r.order_id} · {r.city}</td>
                      <td>₹{inr(r.order_value)}</td>
                      <td>{r.action_label}</td>
                      <td>{r.top_reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {tab === "single" && (
          <>
            <p className="samples-label">{t.trySamples}</p>
            <div className="samples">
              {Object.entries(SAMPLES).map(([key, s]) => (
                <button key={key} onClick={() => loadSample(key)}
                  className={activeSample === key ? "sample active" : "sample"}>
                  {t[s.labelKey]}
                </button>
              ))}
            </div>

            <main>
              <section className="card">
                <h2>{t.orderDetails}</h2>
                <label>{t.name}<input value={order.name} onChange={set("name")} /></label>
                <label>{t.phone}<input value={order.phone} onChange={set("phone")} /></label>
                <label>{t.address}<textarea rows={3} value={order.address} onChange={set("address")} /></label>
                <div className="row">
                  <label>{t.city}<input value={order.city} onChange={set("city")} /></label>
                  <label>{t.pincode}<input value={order.pincode} onChange={set("pincode")} /></label>
                </div>
                <div className="row">
                  <label>{t.orderValue}<input type="number" value={order.order_value} onChange={set("order_value")} /></label>
                  <label>{t.pastOrders}<input type="number" value={order.past_orders} onChange={set("past_orders")} /></label>
                  <label>{t.pastRto}<input type="number" value={order.past_rto} onChange={set("past_rto")} /></label>
                </div>
                <label className="check">
                  <input type="checkbox" checked={order.is_first_order} onChange={set("is_first_order")} />
                  {t.firstOrder}
                </label>
                <button className="primary" onClick={() => score()} disabled={loading}>
                  {loading ? t.scoring : t.scoreBtn}
                </button>
                {error && <p className="error">{error}</p>}
              </section>

              <section className="card result">
                <h2>{t.riskResult}</h2>
                {!result && <p className="muted">{t.pickSample}</p>}
                {result && (
                  <>
                    <div className="score-wrap">
                      <div className="score" style={{ color: ACTION_COLOR[result.action] }}>
                        <span>{result.score}<small>/100</small></span>
                      </div>
                      <div>
                        <div className="action" style={{ color: ACTION_COLOR[result.action] }}>
                          {result.action_label}
                        </div>
                        <div className="muted">
                          {t.estChance} {(result.estimated_rto_probability * 100).toFixed(0)}%
                          {" · "}₹{result.expected_loss_inr} {t.expectedLoss} ({t.lossBasis})
                        </div>
                        {result.prepaid_amount > 0 && (
                          <div className="prepaid">
                            {t.prepaidAsk} <b>₹{inr(result.prepaid_amount)}</b>
                            {" "}· {t.restCod} ₹{inr(result.cod_amount_remaining)}
                          </div>
                        )}
                      </div>
                    </div>
                    <div className="bar">
                      <div style={{ width: `${result.score}%`, background: ACTION_COLOR[result.action] }} />
                    </div>

                    <h3>{t.whyScore}</h3>
                    {result.reasons.length === 0 && <p>{t.noSignal}</p>}
                    <ul>
                      {result.reasons.map((r) => <li key={r}>{r}</li>)}
                    </ul>

                    {result.counterfactuals.length > 0 && (
                      <>
                        <h3>{t.fixTitle}</h3>
                        <ul>
                          {result.counterfactuals.map((f) => (
                            <li key={f.fix}>{f.fix} → {t.scoreBecomes} <b>{f.score_after_fix}</b></li>
                          ))}
                        </ul>
                      </>
                    )}

                    <p className="muted">{t.numbersNote}</p>
                    {result.ml_rto_probability !== undefined && (
                      <p className="muted">
                        {t.mlOpinion}{" "}
                        <b>{Math.round(result.ml_rto_probability * 100)}%</b>{" "}
                        {t.mlNote}
                      </p>
                    )}

                    <h3>{t.nextStep}</h3>
                    <p className="next-step">{result.next_step}</p>
                    <div className="samples">
                      <a className="action-link" target="_blank" rel="noreferrer"
                        href={`https://wa.me/91${String(order.phone).replace(/\D/g, "").slice(-10)}?text=${encodeURIComponent(
                          result.action === "partial_prepaid" ? t.waPrepaid(order, result) : t.waVerify(order)
                        )}`}>
                        {t.whatsapp}
                      </a>
                      {result.prepaid_amount > 0 && (
                        <button onClick={() => navigator.clipboard?.writeText(t.prepaidCopy(result))}>
                          {t.copyPrepaid}
                        </button>
                      )}
                    </div>

                    <h3>{t.parsedTitle} ({result.parsed_address.source})</h3>
                    <p className="muted">
                      {t.house}: {result.parsed_address.house_no || "—"} · {t.street}:{" "}
                      {result.parsed_address.street || "—"} · {t.landmark}:{" "}
                      {result.parsed_address.landmark || "—"} · {t.city}:{" "}
                      {result.parsed_address.city || "—"} · {t.pincode}:{" "}
                      {result.parsed_address.pincode || "—"}
                    </p>
                  </>
                )}
              </section>
            </main>
          </>
        )}

        {evaluation && (
          <section className="card evaluation" id="evaluation">
            <h2>{t.evalTitle} — {evaluation.evaluation_method}</h2>
            <div className="stats">
              <div><b>{(metrics.precision * 100).toFixed(1)}%</b><span>{t.precisionSub}</span></div>
              <div><b>{(metrics.recall * 100).toFixed(1)}%</b><span>{t.recallSub}</span></div>
              <div><b>{evaluation.auc}</b><span>{t.aucSub}</span></div>
              <div><b>₹{inr(sim.per_1000_orders_gain_vs_ship_all_inr)}</b><span>{t.gainSub}</span></div>
            </div>

            <h3>{t.calibration}</h3>
            {evaluation.score_bands.map((b) => (
              <div className="band" key={b.band}>
                <span>{b.band} (n={b.orders})</span>
                <div className="bar small">
                  <div style={{ width: `${(b.rto_rate || 0) * 100}%` }} />
                </div>
                <b>{b.rto_rate === null ? "—" : `${Math.round(b.rto_rate * 100)}% ${t.rtoWord}`}{b.orders < 10 ? ` (${t.smallSample})` : ""}</b>
              </div>
            ))}

            {evaluation.ml_benchmark && (
              <>
                <h3>{t.ruleVsMl}</h3>
                <div className="stats">
                  <div><b>{evaluation.auc}</b><span>{t.ruleSub} · {t.precision} {(metrics.precision * 100).toFixed(1)}% · recall {(metrics.recall * 100).toFixed(1)}%</span></div>
                  <div><b>{evaluation.ml_benchmark.auc}</b><span>{t.mlSub} · {t.precision} {(evaluation.ml_benchmark.metrics_at_0_5.precision * 100).toFixed(1)}% · recall {(evaluation.ml_benchmark.metrics_at_0_5.recall * 100).toFixed(1)}%</span></div>
                </div>
                <p className="muted">
                  {t.mlNoteText} {t.mlLearned}{" "}
                  {evaluation.ml_benchmark.feature_importance.slice(0, 3).map((f) => f.feature.replaceAll("_", " ")).join(", ")}.
                </p>
              </>
            )}

            <h3>{t.thresholdTitle}</h3>
            <div className="samples">
              {evaluation.threshold_sweep.map((th) => (
                <button key={th.threshold} onClick={() => setThreshold(th.threshold)}
                  className={threshold === th.threshold ? "tab active" : "tab"}>
                  {t.flagAt} {th.threshold}
                </button>
              ))}
            </div>
            {evaluation.threshold_sweep.filter((th) => th.threshold === threshold).map((th) => (
              <p className="muted" key={th.threshold}>
                {t.precision} {(th.precision * 100).toFixed(1)}% ·
                recall {(th.recall * 100).toFixed(1)}% · F1 {th.f1} ·
                TP {th.tp} / FP {th.fp} / FN {th.fn} / TN {th.tn}. {t.thresholdNote}
              </p>
            ))}

            <p className="muted">{t.simText(sim)}</p>
            <p className="muted">{t.dataNote}</p>
          </section>
        )}
        <footer className="foot">{t.footerNote}</footer>
      </div>
    </div>
  );
}
