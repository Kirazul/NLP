// What the computer found in a text, shown with its proof. Used by the panel and by Analyze.
import { percent, type Facts, type Reason } from "../api";

/** The text with the hidden data, the urgent words and the deciding sentence marked. */
export function Marked({ text, reasons, because = null }: { text: string; reasons: Reason[]; because?: string | null }) {
  const spots: { start: number; end: number; kind: string }[] = [];
  const add = (words: string, kind: string) => {
    const start = text.indexOf(words);
    if (start >= 0) spots.push({ start, end: start + words.length, kind });
  };
  for (const m of text.matchAll(/\[(EMAIL|PHONE|CARD|IBAN|SSN|NAME)\]/g)) spots.push({ start: m.index, end: m.index + m[0].length, kind: "hidden" });
  for (const r of reasons) if (r.words) add(r.words, "urgent");
  if (because) add(because, "because");
  const cuts = [...new Set([0, text.length, ...spots.flatMap((s) => [s.start, s.end])])].sort((a, b) => a - b);
  return (
    <p className="text">
      {cuts.slice(0, -1).map((start, i) => {
        const end = cuts[i + 1], kinds = spots.filter((s) => s.start <= start && s.end >= end).map((s) => s.kind);
        return kinds.length ? <mark key={start} className={kinds.join(" ")}>{text.slice(start, end)}</mark> : text.slice(start, end);
      })}
    </p>
  );
}

export function FactList({ facts }: { facts: Facts }) {
  const names = { amounts: "Amounts", dates: "Dates", organisations: "Organisations", places: "Places" } as const;
  const found = (Object.keys(names) as (keyof Facts)[]).filter((k) => facts[k].length);
  if (!found.length) return <p>No amount, date or name in this text.</p>;
  return <dl>{found.map((k) => <div key={k}><dt>{names[k]}</dt><dd>{facts[k].slice(0, 8).join(", ")}</dd></div>)}</dl>;
}

export function Reasons({ reasons }: { reasons: Reason[] }) {
  if (!reasons.length) return <p>No urgent signal in this text.</p>;
  return (
    <ul className="reasons">
      {reasons.map((r) => <li key={r.name}><b>+{r.points}</b><span>{r.name}<small>{!r.words ? `${r.evidence} or more` : `“…${r.evidence}…”`}</small></span></li>)}
    </ul>
  );
}

/** The 384 numbers of a complaint compared with the average one: green above, grey below. */
export function Fingerprint({ values }: { values: number[] }) {
  const top = Math.max(...values.map(Math.abs), 1);
  return (
    <svg className="fingerprint" viewBox="0 0 64 6" role="img" aria-label={`384 numbers, the strongest at ${percent(1)}`}>
      {values.map((v, i) => (
        <rect key={i} x={i % 64} y={Math.floor(i / 64)} width="0.84" height="0.84" rx="0.12"
          fill={v > 0 ? "#1ed760" : "#b3b3b3"} opacity={0.08 + 0.92 * (Math.abs(v) / top)} />
      ))}
    </svg>
  );
}
