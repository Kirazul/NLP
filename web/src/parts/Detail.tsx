// One complaint, on the right of any page: what it says, how urgent it is and why, what looks like it.
import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import { Link, useSearchParams } from "react-router";

import { day, useApi, type Complaint } from "../api";
import { ComplaintTable, Urgency } from "./ComplaintTable";
import { FactList, Marked, Reasons } from "./evidence";

const LANGUAGES: Record<string, string> = { en: "English", fr: "French" };

export function Detail({ id }: { id: string }) {
  const [, setParams] = useSearchParams();
  const { data: c, error } = useApi<Complaint>(`/complaints/${encodeURIComponent(id)}`);
  const closing = useRef<HTMLButtonElement>(null);
  const close = () => setParams((p) => { p.delete("open"); return p; }, { preventScrollReset: true });
  useEffect(() => {
    closing.current?.focus({ preventScroll: true });
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);

  return (
    <aside className="detail" aria-label="Complaint">
      <header>
        <h2>{c ? c.issue || "Added from the application" : "Complaint"}</h2>
        <button ref={closing} className="icon" onClick={close} aria-label="Close"><X size={20} /></button>
      </header>
      {error && <p className="notice bad" role="alert">{error}</p>}
      {!c && !error && <p className="notice">Loading…</p>}
      {c && (
        <>
          <dl>
            <div><dt>Product</dt><dd>{c.category}</dd></div>
            <div><dt>Company</dt><dd>{c.company || "Not given"}</dd></div>
            <div><dt>Received</dt><dd>{day(c.date)} 2026{c.state && `, ${c.state}`}</dd></div>
            <div><dt>Language</dt><dd>{LANGUAGES[c.language] ?? c.language}</dd></div>
            <div><dt>Problem</dt><dd><Link className="link" to={`/problems/${c.problem}`}>{c.problem_name}</Link></dd></div>
            <div><dt>Number</dt><dd>{c.id}</dd></div>
          </dl>
          <section><h3>Urgency <Urgency level={c.level} /> <small>{c.score} of 100</small></h3><Reasons reasons={c.reasons} /></section>
          <section><h3>What the customer wrote</h3><Marked text={c.text} reasons={c.reasons} /></section>
          <section><h3>Facts found</h3><FactList facts={c.facts} /></section>
          <section><h3>Similar complaints</h3><ComplaintTable items={c.similar} short /></section>
        </>
      )}
    </aside>
  );
}
