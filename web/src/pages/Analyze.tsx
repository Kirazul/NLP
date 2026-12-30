import { useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router";

import { call, percent, type Analysis } from "../api";
import { Bar } from "../parts/charts";
import { ComplaintTable, Urgency } from "../parts/ComplaintTable";
import { FactList, Fingerprint, Marked, Reasons } from "../parts/evidence";

const EXAMPLES: Record<string, string> = {
  "Stolen money (English)": "On January 12, 2026 I noticed three transfers of $1,450.00 from my Chase checking account that I never authorized. I called several times and sent emails to the fraud team, but nobody answered. My rent is due on Friday and I can't pay it. Please call me back at (415) 555-0134 or write to maria.lopez@example.com.",
  "Double payment (French)": "Bonjour, ma carte de crédit a été débitée deux fois de 89,90 € pour le même achat le 3 février 2026. J'ai déjà contacté votre service client plusieurs fois, toujours sans réponse. Je demande le remboursement immédiat. Vous pouvez m'appeler au 06 12 34 56 78. Cordialement, Karim Trabelsi",
  "Unknown debt (English)": "A collection agency keeps calling me about a debt that is not mine. I asked them in writing to prove it and they never sent anything. Now they say they will take me to court.",
};

const STEPS: { key: string; name: string; what: string; show: (a: Analysis) => ReactNode }[] = [
  {
    key: "language", name: "Clean", what: "Find the language and hide personal data. Only this masked text can be saved.",
    show: (a) => (
      <>
        <p>{a.language.name}. {a.hidden.length ? `Hidden: ${[...new Set(a.hidden)].join(", ").toLowerCase()}.` : "No personal data found."}</p>
        <Marked text={a.text} reasons={a.priority.reasons} because={a.category.because} />
        <p className="key"><mark className="hidden">personal data</mark> <mark className="urgent">urgent words</mark> <mark className="because">sentence that decided the product</mark></p>
      </>
    ),
  },
  { key: "facts", name: "Facts", what: "Find amounts, dates, organisations and places.", show: (a) => <FactList facts={a.facts} /> },
  {
    key: "meaning", name: "Meaning", what: "Turn the text into 384 numbers. Texts with a similar meaning get similar numbers, in both languages.",
    show: (a) => <Fingerprint values={a.fingerprint} />,
  },
  {
    key: "category", name: "Product", what: "Compare 11 products and say how sure the model is.",
    show: (a) => (
      <ul className="shares">
        {[a.category, ...a.category.others].map((c, i) => <li key={c.name}><span>{c.name}</span><Bar share={c.probability} tone={i ? "quiet" : undefined} /><b>{percent(c.probability)}</b></li>)}
      </ul>
    ),
  },
  { key: "urgency", name: "Urgency", what: "Add the points of each signal. High starts at 50, Medium at 25.", show: (a) => <Reasons reasons={a.priority.reasons} /> },
  {
    key: "similar", name: "Similar complaints", what: "Find the closest known complaints and the recurring problem.",
    show: (a) => <><p>Closest problem: <Link className="link" to={`/problems/${a.problem}`}>{a.problem_name}</Link></p><ComplaintTable items={a.similar} short /></>,
  },
];

export function Analyze() {
  const [, setParams] = useSearchParams();
  const [text, setText] = useState("");
  const [state, setState] = useState<{ busy?: "reading" | "saving"; error?: string; done?: Analysis; from?: string; saved?: string }>({});
  const a = state.done;

  async function read() {
    setState({ busy: "reading" });
    try { setState({ done: await call<Analysis>("/analyze", { text }), from: text }); }
    catch (e) { setState({ error: (e as Error).message }); }
  }
  async function save() {
    const before = state;
    setState({ ...before, busy: "saving", error: undefined });
    try { setState({ ...before, busy: undefined, saved: (await call<{ id: string }>("/complaints", { text: before.from })).id }); }
    catch (e) { setState({ ...before, busy: undefined, error: (e as Error).message }); }
  }

  return (
    <>
      <h1>Analyze a complaint</h1>
      <div className="analyze">
        <section className="panel write">
          <h2>Complaint</h2>
          <textarea value={text} onChange={(e) => setText(e.target.value)} rows={12} maxLength={20000} placeholder="Paste an email, a ticket or a review, in English or in French." aria-label="Complaint text" />
          <p className="actions">
            <button className="button" onClick={read} disabled={Boolean(state.busy) || !text.trim()}>{state.busy === "reading" ? "Analyzing…" : "Analyze"}</button>
            {a && !state.saved && <button className="button quiet" onClick={save} disabled={Boolean(state.busy)}>{state.busy === "saving" ? "Saving…" : "Save complaint"}</button>}
          </p>
          <div aria-live="polite">
            {state.error && <p className="notice bad">{state.error}</p>}
            {state.saved && <p className="notice">Saved without the personal data. <button className="link" onClick={() => setParams({ open: state.saved! }, { preventScrollReset: true })}>Open {state.saved}</button></p>}
          </div>
          <p className="ideas">Examples: {Object.entries(EXAMPLES).map(([name, t]) => <button className="link" key={name} onClick={() => setText(t)}>{name}</button>)}</p>
        </section>

        <section className="panel" aria-label="Result">
          {a ? (
            <dl className="answer">
              <div><dt>Product</dt><dd>{a.category.name}</dd><small>{percent(a.category.probability)} sure</small></div>
              <div><dt>Urgency</dt><dd><Urgency level={a.priority.level} /></dd><small>{a.priority.score} of 100</small></div>
              <div><dt>Read in</dt><dd>{(a.times.reduce((sum, t) => sum + t.ms, 0) / 1000).toFixed(1)} s</dd><small>on this computer</small></div>
            </dl>
          ) : <h2>What happens to the text</h2>}
          <ol className="steps">
            {STEPS.map((s) => {
              const ms = a?.times.find((t) => t.step === s.key)?.ms;
              return <li key={s.key}><h3>{s.name}{ms !== undefined && <small>{ms} ms</small>}</h3><p className="lead">{s.what}</p>{a && s.show(a)}</li>;
            })}
          </ol>
        </section>
      </div>
    </>
  );
}
