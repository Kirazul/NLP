import { number } from "../api";

export function Pager({ page, size, total, go }: { page: number; size: number; total: number; go: (page: number) => void }) {
  if (total <= size) return null;
  return (
    <p className="pager">
      <button onClick={() => go(page - 1)} disabled={page === 0}>Previous</button>
      <span>{number(page * size + 1)} to {number(Math.min(total, (page + 1) * size))} of {number(total)}</span>
      <button onClick={() => go(page + 1)} disabled={(page + 1) * size >= total}>Next</button>
    </p>
  );
}
