import { Link } from "react-router";
import { useMemo } from "react";

import { day, number, percent, reason, useApi, type Alert, type Card, type Overview as Data } from "../api";
import { Bar, Sparkline, WeekBars } from "../parts/charts";
import { ComplaintTable, Urgency } from "../parts/ComplaintTable";
import { Lens } from "../parts/Lens";

export const alertAddress = (a: Alert) => (a.kind === "problem" ? `/problems/${a.key}` : `/complaints?company=${encodeURIComponent(a.key)}`);

export function Overview() {
  const { data: d, error } = useApi<Data>("/overview");
  const urgent = useApi<{ items: Card[] }>("/complaints?size=8");
  const texts = useMemo(() => urgent.data?.items.map((c) => c.text) ?? [], [urgent.data]);
  if (error) return <p className="notice bad" role="alert">{error}</p>;
  if (!d) return <p className="notice">Loading…</p>;
  const weeks = d.problems[0].weeks.map((_, i) => d.problems.reduce((sum, p) => sum + p.weeks[i], 0));
  const most = Math.max(...d.categories.map((c) => c.count));

  return (
    <>
      <section className="banner">
        <Lens texts={texts} />
        <div>
          <h1>Customer complaints</h1>
          <p>{number(d.companies - 1)} banks and lenders, {day(d.first)} to {day(d.last)} 2026. Read, sorted and grouped automatically.</p>
          <Link className="button" to="/analyze">Analyze a complaint</Link>
        </div>
      </section>

      <dl className="figures">
        <div><dt>Complaints</dt><dd>{number(d.complaints)}</dd></div>
        <div><dt>High urgency</dt><dd>{number(d.levels.High)} <small>{percent(d.levels.High / d.complaints)}</small></dd></div>
        <div><dt>Recurring problems</dt><dd>{d.problems.length}</dd></div>
        <div><dt>Alerts in 8 weeks</dt><dd>{d.alerts.length}</dd></div>
      </dl>

      <section className="panel">
        <h2>Alerts</h2>
        <p className="lead">Companies and problems whose share of the complaints suddenly rose above the four previous weeks. Causes are hints, not proof.</p>
        <table>
          <thead><tr><th>Name</th><th className="wide">Week of</th><th className="num">Received</th><th className="num">Expected</th><th className="wide">Most unusual sign</th></tr></thead>
          <tbody>
            {d.alerts.slice(0, 8).map((a) => (
              <tr key={`${a.key}-${a.week}`}>
                <td><Link to={alertAddress(a)}>{a.name}</Link><small>{a.kind === "problem" ? "Problem" : "Company"}</small></td>
                <td className="wide">{day(a.week_start)}</td>
                <td className="num warn">{a.count}</td><td className="num">{Math.max(1, Math.round(a.expected))}</td>
                <td className="wide">{a.causes[0] ? reason(a.causes[0]) : "None found"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <div className="two">
        <section className="panel">
          <h2>Complaints per week</h2>
          <p className="lead">Complaints published with a text, by first day of the week.</p>
          <WeekBars values={weeks} />
        </section>
        <section className="panel">
          <h2>Urgency</h2>
          <p className="lead">Computed from visible rules, with reasons on every complaint.</p>
          <ul className="shares">
            {(["High", "Medium", "Low"] as const).map((l) => (
              <li key={l}><Link to={`/complaints?level=${l}`}><Urgency level={l} /><Bar share={d.levels[l] / d.complaints} tone={l} /><b>{percent(d.levels[l] / d.complaints)}</b></Link></li>
            ))}
          </ul>
        </section>
      </div>

      <div className="two even">
        <section className="panel">
          <h2>Products</h2>
          <table>
            <thead><tr><th>Product</th><th aria-label="Bar" className="wide" /><th className="num">Complaints</th><th className="num">High urgency</th></tr></thead>
            <tbody>
              {d.categories.map((c) => (
                <tr key={c.name}><td><Link to={`/complaints?category=${encodeURIComponent(c.name)}`}>{c.name}</Link></td><td className="wide grow"><Bar share={c.count / most} /></td>
                  <td className="num">{number(c.count)}</td><td className="num">{percent(c.high / c.count)}</td></tr>
              ))}
            </tbody>
          </table>
        </section>
        <section className="panel">
          <h2>Largest problems</h2>
          <table>
            <thead><tr><th>Problem</th><th className="wide">Share, 8 weeks</th><th className="num">Complaints</th></tr></thead>
            <tbody>
              {d.problems.slice(0, 11).map((p) => (
                <tr key={p.id}><td><Link to={`/problems/${p.id}`}>{p.name}</Link></td><td className="wide"><Sparkline values={p.weeks.map((n, i) => n / Math.max(weeks[i], 1))} /></td><td className="num">{number(p.size)}</td></tr>
              ))}
            </tbody>
          </table>
          <p className="more"><Link className="link" to="/problems">See all {d.problems.length} problems</Link></p>
        </section>
      </div>

      <section className="panel">
        <h2>Most urgent complaints</h2>
        <ComplaintTable items={urgent.data?.items ?? []} />
      </section>
    </>
  );
}
