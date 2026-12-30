import { useState } from "react";
import { Link, useParams } from "react-router";

import { day, number, percent, useApi, type Card, type ProblemPage } from "../api";
import { WeekBars } from "../parts/charts";
import { ComplaintTable } from "../parts/ComplaintTable";
import { Pager } from "../parts/Pager";

export function ProblemView() {
  const { id } = useParams();
  const { data: p, error } = useApi<ProblemPage>(`/problems/${id}`);
  const [view, setView] = useState({ id, order: "urgent", page: 0 });
  const now = view.id === id ? view : { id, order: "urgent", page: 0 }; // another problem: start again
  const list = useApi<{ total: number; items: Card[] }>(`/complaints?problem=${id}&order=${now.order}&page=${now.page}&size=25`);
  if (error) return <p className="notice bad" role="alert">{error}</p>;
  if (!p) return <p className="notice">Loading…</p>;
  const alert = p.alerts[0], hot = new Set(p.alerts.map((a) => a.week));

  return (
    <>
      <p className="path"><Link className="link" to="/problems">Recurring problems</Link></p>
      <h1>{p.name}</h1>
      <p className="lead">{number(p.size)} complaints, mostly about: {p.main_issue.toLowerCase()}. Typical words: {p.words.join(", ")}.</p>

      <div className="two">
        <section className="panel">
          <h2>Share of all complaints, per week</h2>
          <p className="lead">{hot.size ? "Amber: far above what the four previous weeks predict." : "No unusual week."}</p>
          <WeekBars values={p.weeks.map((n, i) => n / Math.max(p.all_weeks[i], 1))} show={(x) => percent(x, 1)} hot={hot} />
        </section>
        <section className="panel">
          <h2>Products</h2>
          <table><tbody>{p.categories.map((c) => <tr key={c.name}><td>{c.name}</td><td className="num">{percent(c.count / p.size)}</td></tr>)}</tbody></table>
        </section>
      </div>

      <div className="two even">
        {alert?.causes.length > 0 && (
          <section className="panel">
            <h2>Where to look first</h2>
            <p className="lead">Unusually frequent in the week of {day(alert.week_start)}. Hints, not proof.</p>
            <table><thead><tr><th>Found in the alert</th><th className="num">Share</th><th className="num">Usually</th></tr></thead>
              <tbody>{alert.causes.map((c) => <tr key={c.field + c.value}><td>{c.field === "state" ? `State ${c.value}` : c.value}</td><td className="num warn">{percent(c.share)}</td><td className="num">{percent(c.usual_share)}</td></tr>)}</tbody></table>
          </section>
        )}
        <section className="panel">
          <h2>Companies named most</h2>
          <p className="lead">Large companies receive more complaints: this does not rank quality.</p>
          <table><tbody>{p.companies.map((c) => <tr key={c.name}><td><Link to={`/complaints?company=${encodeURIComponent(c.name)}`}>{c.name}</Link></td><td className="num">{number(c.count)}</td></tr>)}</tbody></table>
        </section>
        {!alert?.causes.length && (
          <section className="panel">
            <h2>Issues chosen by consumers</h2>
            <p className="lead">The official labels. The computer did not use them to build the group.</p>
            <table><tbody>{p.issues.map((c) => <tr key={c.name}><td>{c.name}</td><td className="num">{number(c.count)}</td></tr>)}</tbody></table>
          </section>
        )}
      </div>

      <section className="panel">
        <div className="title">
          <h2>Complaints</h2>
          <div className="choice" role="group" aria-label="Order">
            {[["urgent", "Most urgent"], ["recent", "Most recent"]].map(([key, name]) => (
              <button key={key} aria-pressed={now.order === key} onClick={() => setView({ id, order: key, page: 0 })}>{name}</button>
            ))}
          </div>
        </div>
        <ComplaintTable items={list.data?.items ?? []} />
        <Pager page={now.page} size={25} total={list.data?.total ?? 0} go={(page) => setView({ ...now, page })} />
      </section>
    </>
  );
}
