// A table of complaints. A click on a row opens the complaint on the right.
import { Link, useSearchParams } from "react-router";

import { day, percent, type Card, type Level } from "../api";

export const Urgency = ({ level }: { level: Level }) => <span className={`urgency ${level}`}>{level}</span>;

export function ComplaintTable({ items, similarity = false, short = false }: { items: Card[]; similarity?: boolean; short?: boolean }) {
  const [params] = useSearchParams();
  const address = (id: string) => { const next = new URLSearchParams(params); next.set("open", id); return `?${next}`; };
  return (
    <table className={short ? "complaints short" : "complaints"}>
      <thead><tr>
        <th>Complaint</th>{!short && <th className="wide">Product</th>}{!short && <th className="wide">Company</th>}
        {!short && <th className="num wide">{similarity ? "Similarity" : "Received"}</th>}<th>Urgency</th>
      </tr></thead>
      <tbody>
        {items.map((c) => (
          <tr key={c.id} className={params.get("open") === c.id ? "chosen" : undefined}>
            <td><Link to={address(c.id)} preventScrollReset>{c.text.slice(0, 220)}</Link><small>{c.issue || "Added from the application"}</small></td>
            {!short && <td className="wide">{c.category}</td>}
            {!short && <td className="wide">{c.company || "Not given"}</td>}
            {!short && <td className="num wide">{similarity && c.similarity ? percent(c.similarity) : day(c.date)}</td>}
            <td><Urgency level={c.level} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
