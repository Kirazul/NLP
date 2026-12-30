import { useState } from "react";
import { Link } from "react-router";

import { day, number, percent, useApi, type Overview } from "../api";
import { Sparkline, weekStart } from "../parts/charts";

type Order = "size" | "growth" | "name";

export function Problems() {
  const { data: d, error } = useApi<Overview>("/overview");
  const [filter, setFilter] = useState("");
  const [order, setOrder] = useState<Order>("size");
  if (error) return <p className="notice bad" role="alert">{error}</p>;
  if (!d) return <p className="notice">Loading…</p>;
  const total = d.problems[0].weeks.map((_, i) => d.problems.reduce((sum, p) => sum + p.weeks[i], 0));
  const last = total.length - 1;
  const rows = d.problems.map((p) => {
    const shares = p.weeks.map((n, i) => n / Math.max(total[i], 1));
    const before = shares.slice(last - 4, last).reduce((a, b) => a + b, 0) / 4;
    return { ...p, shares, growth: before ? shares[last] / before - 1 : 0, alert: d.alerts.find((a) => a.kind === "problem" && a.key === String(p.id)) };
  }).filter((p) => `${p.name} ${p.words.join(" ")} ${p.category}`.toLowerCase().includes(filter.trim().toLowerCase()))
    .sort((a, b) => (order === "size" ? b.size - a.size : order === "growth" ? b.growth - a.growth : a.name.localeCompare(b.name)));

  return (
    <>
      <h1>Recurring problems</h1>
      <p className="lead">The computer grouped similar texts into {d.problems.length} problems, without being told what to look for. We wrote the titles after reading typical complaints.</p>
      <div className="filters">
        <input type="search" value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="Filter by title, word or product" aria-label="Filter the problems" />
        <select value={order} onChange={(e) => setOrder(e.target.value as Order)} aria-label="Order">
          <option value="size">Largest first</option><option value="growth">Growing first</option><option value="name">By title</option>
        </select>
      </div>
      <section className="panel">
        <table>
          <thead><tr><th>Problem</th><th className="wide">Main product</th><th className="wide">Share, 8 weeks</th><th className="num wide">Last week</th><th className="num">Complaints</th></tr></thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.id}>
                <td><Link to={`/problems/${p.id}`}>{p.name}</Link><small>{p.words.join(", ")}</small>{p.alert && <span className="flag">Alert, week of {day(weekStart(p.alert.week))}</span>}</td>
                <td className="wide">{p.category}</td><td className="wide"><Sparkline values={p.shares} /></td>
                <td className="num wide">{p.growth >= 0 ? "+" : "−"}{percent(Math.abs(p.growth))}</td><td className="num">{number(p.size)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && <p className="notice">No problem matches this filter.</p>}
      </section>
      <p className="lead">Last week: change of the share of complaints compared with the average of the four weeks before. Small changes are usually chance; only an alert is unusual.</p>
    </>
  );
}
