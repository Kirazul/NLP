// The small charts of the application, drawn by hand in HTML and SVG.
import { day, number, percent } from "../api";

const WEEK_ONE = new Date("2026-01-04T12:00:00Z").getTime();
export const weekStart = (i: number) => new Date(WEEK_ONE + i * 7 * 864e5).toISOString().slice(0, 10);

/** One bar per week. Weeks with an alert are amber. */
export function WeekBars({ values, show = number, hot }: { values: number[]; show?: (x: number) => string; hot?: Set<number> }) {
  const most = Math.max(...values, 1e-9);
  return (
    <div className="weeks" role="img" aria-label={`Per week: ${values.map((v, i) => `${day(weekStart(i))} ${show(v)}`).join(", ")}`}>
      {values.map((v, i) => (
        <span key={i} className={hot?.has(i) ? "hot" : undefined}>
          <b>{show(v)}</b><i style={{ height: `${(v / most) * 100}%` }} /><small>{day(weekStart(i))}</small>
        </span>
      ))}
    </div>
  );
}

/** The shape of eight weeks in the space of a word. */
export function Sparkline({ values }: { values: number[] }) {
  const most = Math.max(...values, 1e-9), x = (i: number) => 2 + (i * 84) / (values.length - 1), y = (v: number) => 22 - (v / most) * 19;
  const last = values.length - 1;
  return (
    <svg className="spark" viewBox="0 0 90 24" width="90" height="24" aria-hidden>
      <polyline points={values.map((v, i) => `${x(i)},${y(v)}`).join(" ")} />
      <circle cx={x(last)} cy={y(values[last])} r="2.6" />
    </svg>
  );
}

/** A horizontal bar for a share between 0 and 1. */
export function Bar({ share, tone }: { share: number; tone?: "High" | "Medium" | "Low" | "quiet" }) {
  return <span className={`bar ${tone ?? ""}`}><i style={{ width: percent(share, 1) }} /></span>;
}
