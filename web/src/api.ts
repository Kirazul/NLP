// Everything the screen asks the Python server, with the exact shape of the answers.
import { useEffect, useState } from "react";

export type Level = "High" | "Medium" | "Low";
export interface Reason { name: string; points: number; words: string; evidence: string }
export interface Facts { amounts: string[]; dates: string[]; organisations: string[]; places: string[] }
export interface Card {
  id: string; date: string; category: string; issue: string; company: string; state: string;
  text: string; language: string; level: Level; score: number; problem: number; similarity?: number;
}
export interface Complaint extends Card {
  reasons: Reason[]; facts: Facts; similar: Card[]; problem_name: string; fingerprint: number[];
}
export interface Analysis {
  text: string; language: { code: string; name: string; sure: number }; hidden: string[]; facts: Facts;
  category: { name: string; probability: number; others: { name: string; probability: number }[]; because: string | null };
  priority: { level: Level; score: number; reasons: Reason[] };
  similar: Card[]; problem: number; problem_name: string; fingerprint: number[];
  times: { step: string; ms: number }[];
}
export interface Problem {
  id: number; name: string; words: string[]; size: number; main_issue: string; weeks: number[];
  category: string;
}
export interface Cause { field: string; value: string; share: number; usual_share: number; lift: number; count: number }
export interface Alert {
  kind: "problem" | "company"; key: string; name: string; problem: number; causes: Cause[];
  week: number; week_start: string; count: number; expected: number; z: number; weeks: number[];
}
export interface Named { name: string; count: number }
export interface ProblemPage extends Problem { all_weeks: number[]; alerts: Alert[]; companies: Named[]; issues: Named[]; categories: Named[] }
export interface Overview {
  complaints: number; companies: number; first: string; last: string; levels: Record<Level, number>;
  categories: { name: string; count: number; high: number }[]; alerts: Alert[]; problems: Problem[];
}

export async function call<T>(path: string, body?: unknown): Promise<T> {
  const answer = await fetch(`/api${path}`, body === undefined ? undefined : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  }).catch(() => { throw new Error("The server is not answering. Start it, then try again."); });
  const json = await answer.json().catch(() => null);
  if (!answer.ok) throw new Error(typeof json?.detail === "string" ? json.detail : "Something went wrong on the server.");
  return json as T;
}

/** Load `path` when the page opens, and again when `path` changes. `null` = nothing to load yet. */
export function useApi<T>(path: string | null) {
  const [state, set] = useState<{ path: string | null; data?: T; error?: string }>({ path: null });
  useEffect(() => {
    if (path === null) return;
    let current = true; // an old, slower answer must not replace a newer one
    call<T>(path).then(
      (data) => current && set({ path, data }),
      (e: Error) => current && set({ path, error: e.message }),
    );
    return () => { current = false; };
  }, [path]);
  const fresh = state.path === path;
  return { data: state.data, error: fresh ? state.error : undefined, loading: path !== null && !fresh };
}

export const number = (n: number) => n.toLocaleString("en-US").replace(/,/g, " ");
export const percent = (x: number, digits = 0) => `${(100 * x).toFixed(digits)}%`;
export const day = (iso: string) =>
  new Date(`${iso}T12:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });

/** Why an alert: "Fraud or scam: 40% of them, 5% usually". */
export const reason = (c: Cause) => `${c.field === "state" ? `State ${c.value}` : c.value}: ${percent(c.share)} of them, ${percent(c.usual_share)} usually`;
