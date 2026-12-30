import { Search, X } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";

import { number, useApi, type Card, type Overview } from "../api";
import { ComplaintTable } from "../parts/ComplaintTable";
import { Pager } from "../parts/Pager";

const IDEAS = ["someone emptied my account while I was asleep", "they keep calling my mother about my debt", "je n'ai jamais reçu l'argent que mon ami m'a envoyé, et l'application ne répond pas à mes messages"];

export function Complaints() {
  const [params, setParams] = useSearchParams();
  const get = (key: string) => params.get(key) ?? "";
  const q = get("q"), mode = get("mode") || "meaning", category = get("category"), level = get("level"), company = get("company"), page = Number(get("page"));
  const [draft, setDraft] = useState({ q, text: q });
  const text = draft.q === q ? draft.text : q; // the address changed (a link, "back"): follow it
  const overview = useApi<Overview>("/overview");
  const update = (change: Record<string, string>) => {
    const next = new URLSearchParams(params);
    next.delete("page"); next.delete("open");
    for (const [k, v] of Object.entries(change)) if (v) next.set(k, v); else next.delete(k);
    setParams(next);
  };
  const searching = q.length > 1;
  const found = useApi<Card[]>(searching ? `/search?mode=${mode}&q=${encodeURIComponent(q)}` : null);
  const filter = new URLSearchParams({ size: "50", page: String(page), ...(category && { category }), ...(level && { level }), ...(company && { company, order: "recent" }) });
  const all = useApi<{ total: number; items: Card[] }>(searching ? null : `/complaints?${filter}`);
  const items = searching ? found.data?.filter((c) => (!category || c.category === category) && (!level || c.level === level) && (!company || c.company === company)) : all.data?.items;
  const error = found.error ?? all.error;

  return (
    <>
      <h1>Complaints</h1>
      <form className="search" role="search" onSubmit={(e) => { e.preventDefault(); update({ q: text.trim() }); }}>
        <Search size={20} aria-hidden />
        <input value={text} onChange={(e) => setDraft({ q, text: e.target.value })} placeholder="Describe a problem, in English or in French" aria-label="Describe a problem" />
        <button className="button">Search</button>
      </form>
      <div className="filters">
        <div className="choice" role="group" aria-label="How to search">
          {[["meaning", "By meaning"], ["words", "By exact words"]].map(([key, name]) => <button key={key} aria-pressed={mode === key} onClick={() => update({ mode: key })}>{name}</button>)}
        </div>
        <select value={category} onChange={(e) => update({ category: e.target.value })} aria-label="Product">
          <option value="">All products</option>{overview.data?.categories.map((c) => <option key={c.name}>{c.name}</option>)}
        </select>
        <select value={level} onChange={(e) => update({ level: e.target.value })} aria-label="Urgency">
          <option value="">Any urgency</option>{["High", "Medium", "Low"].map((l) => <option key={l}>{l}</option>)}
        </select>
        {company && <button className="chip" onClick={() => update({ company: "" })} aria-label={`Remove the filter ${company}`}>{company}<X size={14} aria-hidden /></button>}
      </div>
      {!q && !company && !category && !level && <p className="ideas">Examples: {IDEAS.map((i) => <button className="link" key={i} onClick={() => update({ q: i })}>{i}</button>)}</p>}
      {error && <p className="notice bad" role="alert">{error}</p>}
      {items && items.length === 0 && !found.loading && <p className="notice">{!searching ? "No complaint matches these filters." : mode === "words" && !found.data?.length ? "No complaint contains these words. Try searching by meaning." : "None of the 30 closest complaints match these filters. Remove a filter to see them."}</p>}
      {items && items.length > 0 && (
        <section className="panel" aria-busy={found.loading || all.loading}>
          <p className="lead">{searching ? (mode === "meaning" ? "The closest complaints in meaning, best first." : "Complaints that contain these words, best first.") : `${number(all.data!.total)} complaints, most ${company ? "recent" : "urgent"} first.`}</p>
          <ComplaintTable items={items} similarity={searching && mode === "meaning"} />
          {!searching && <Pager page={page} size={50} total={all.data?.total ?? 0} go={(p) => update({ page: String(p || "") })} />}
        </section>
      )}
    </>
  );
}
