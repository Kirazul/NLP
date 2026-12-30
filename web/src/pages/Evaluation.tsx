// Every number here is read from the files written by the experiments (results/*.json).
import { number, percent, useApi } from "../api";

type Interval = [number, number];
interface Scores { accuracy: number; macro_f1: number; macro_f1_95: Interval }
interface Files {
  data: { steps: Record<string, number>; split: Record<string, number> };
  category: { test: Record<string, Scores>; per_category_f1: Record<string, Record<string, number>>; accuracy_by_probability: { from: number; to: number; n: number; accuracy: number }[]; errors: number };
  french: { complaints: number; same_texts_in_both_languages: Record<string, Scores> };
  search: { A_same_problem: Record<string, { precision_at_10: number }>; A2_short_questions: Record<string, { same_product_at_10: number }>; B_find_the_original: Record<string, { recall_at_1: number; recall_at_10: number; mrr: number }> };
  problems: { comparison: { k: number; input: string; nmi: number; stability: number }[]; nmi_of_random_groups: number };
  alerts: { false_alerts_per_week: Record<string, number>; detection_rate: Record<string, Record<string, number>>; cause_found_first: Record<string, number> };
  text_checks: { privacy: { texts: number; hidden: Record<string, number> }; language: Record<string, number>; names: { texts: number; company_found: number }; sentiment: { texts: number; negative: number }; urgency: { signals_vs_issue: Record<string, { flagged_among_them: number; flagged_among_the_others: number }> } };
}

function Score({ name, value, ours = false, range, show = (x) => x.toFixed(3) }: { name: string; value: number; ours?: boolean; range?: Interval; show?: (x: number) => string }) {
  return (
    <div className={ours ? "score ours" : "score"}>
      <span>{name}</span>
      <span><i style={{ width: percent(value, 1) }} />{range && <u style={{ left: percent(range[0], 1), width: percent(range[1] - range[0], 1) }} />}</span>
      <b>{show(value)}</b>
    </div>
  );
}

const MODELS: [string, string][] = [["B0", "Always the most frequent"], ["B1", "Words (TF-IDF)"], ["E5", "Meaning (E5 vectors)"], ["B1+E5", "Average of the two"]];

export function Evaluation() {
  const { data: r, error } = useApi<Files>("/results");
  if (error) return <p className="notice bad" role="alert">{error}</p>;
  if (!r) return <p className="notice">Loading…</p>;
  const pct = (x: number) => percent(x);
  const best = r.category.per_category_f1.B1;
  const french = r.french.same_texts_in_both_languages;
  const [oldRule, ourRule] = Object.keys(r.alerts.false_alerts_per_week);
  const [simpleCause, ourCause] = Object.keys(r.alerts.cause_found_first);

  return (
    <>
      <h1>Evaluation</h1>
      <p className="lead">Each part was compared with a simpler solution, on complaints received after the ones it learned from. White lines are 95% confidence intervals.</p>

      <section className="panel">
        <h2>Finding the right product</h2>
        <p>{number(r.data.split.test)} complaints never seen before, 11 products. Score: macro-F1, from 0 to 1, where every product counts the same.</p>
        {MODELS.map(([key, name]) => <Score key={key} name={name} value={r.category.test[key].macro_f1} range={r.category.test[key].macro_f1_95} ours={key === "B1"} />)}
        <p className="takeaway">For English, the simple model that reads words wins. Averaging it with the other adds nothing we can measure. For French, where words fail, the application uses meaning.</p>
        <div className="columns">
          <div><h3>Score for each product</h3>{Object.entries(best).sort((a, b) => b[1] - a[1]).map(([name, f1]) => <Score key={name} name={name} value={f1} ours show={(x) => x.toFixed(2)} />)}</div>
          <div><h3>Can we trust its probability?</h3>{r.category.accuracy_by_probability.map((c) => <Score key={c.from} name={`Says ${pct(c.from)} to ${pct(Math.min(1, c.to))}`} value={c.accuracy} ours show={pct} />)}<p className="lead">Share of correct answers for each level of confidence.</p></div>
        </div>
      </section>

      <section className="panel">
        <h2>Reading French without learning French</h2>
        <p>The same {r.french.complaints} complaints, in English and translated into French by a machine. The models only learned from English. Score: macro-F1.</p>
        <Score name="Words, in English" value={french["B1, english"].macro_f1} range={french["B1, english"].macro_f1_95} />
        <Score name="Words, in French" value={french["B1, french"].macro_f1} range={french["B1, french"].macro_f1_95} />
        <Score name="Meaning, in English" value={french["E5, english"].macro_f1} range={french["E5, english"].macro_f1_95} ours />
        <Score name="Meaning, in French" value={french["E5, french"].macro_f1} range={french["E5, french"].macro_f1_95} ours />
      </section>

      <section className="panel">
        <h2>Finding similar complaints</h2>
        <p>Left: among the 10 closest complaints, the share about exactly the same issue. Right: from a French translation, how often the English original is among the first 10 of {number(r.data.split.test)}.</p>
        <div className="columns">
          <div><h3>Same issue in the first 10</h3>{(["random", "BM25 (words)", "E5 vectors (meaning)"] as const).map((n) => <Score key={n} name={n === "random" ? "Random" : n === "BM25 (words)" ? "Words (BM25)" : "Meaning (E5)"} value={r.search.A_same_problem[n].precision_at_10} ours={n.startsWith("E5")} show={pct} />)}</div>
          <div><h3>From French to English</h3>{(["BM25 (words)", "E5 vectors (meaning)"] as const).map((n) => <Score key={n} name={n.startsWith("BM") ? "Words (BM25)" : "Meaning (E5)"} value={r.search.B_find_the_original[`${n}, french query`].recall_at_10} ours={n.startsWith("E5")} show={pct} />)}</div>
        </div>
        <h3>A question of only 8 words: right product in the first 10</h3>
        <div className="columns">
          {["", "french, "].map((language) => (
            <div key={language}><p className="lead">{language ? "In French" : "In English"}</p>
              <Score name="Random" value={r.search.A2_short_questions[`${language}random`].same_product_at_10} show={pct} />
              <Score name="Words (BM25)" value={r.search.A2_short_questions[`${language}8 words, BM25 (words)`].same_product_at_10} show={pct} />
              <Score name="Meaning (E5)" value={r.search.A2_short_questions[`${language}8 words, E5, length removed`].same_product_at_10} ours show={pct} />
            </div>
          ))}
        </div>
        <p className="takeaway">Meaning works between languages, but a question of a few words is hard. A full sentence gives much better results.</p>
      </section>

      <section className="panel">
        <h2>Alerts</h2>
        <p>We hid artificial incidents in the real data. "+100%" means twice the usual number of complaints about one problem in one week.</p>
        <div className="columns">
          {([[oldRule, "Simple rule: +50% in a week", false], [ourRule, "Our rule: compare with 4 weeks", true]] as const).map(([key, name, ours]) => (
            <div key={key}><h3>{name}</h3>{Object.entries(r.alerts.detection_rate[key]).map(([size, v]) => <Score key={size} name={`Incident of ${size}`} value={v} ours={ours} show={pct} />)}<p className="lead">{r.alerts.false_alerts_per_week[key]} false alerts per week.</p></div>
          ))}
        </div>
        <h3>Is the company behind the incident named first?</h3>
        <Score name="The most frequent company" value={r.alerts.cause_found_first[simpleCause]} show={pct} />
        <Score name="The most unusual company (ours)" value={r.alerts.cause_found_first[ourCause]} ours show={pct} />
      </section>

      <section className="panel">
        <h2>The small parts</h2>
        <p>Personal data: {number(r.text_checks.privacy.texts)} complaints received one invented value of each kind.</p>
        <div className="columns">
          <div><h3>Personal data hidden</h3>{Object.entries(r.text_checks.privacy.hidden).map(([k, v]) => <Score key={k} name={k} value={v} ours show={(x) => percent(x, 1)} />)}</div>
          <div><h3>Language found from the first words</h3>{Object.entries(r.text_checks.language).map(([k, v]) => <Score key={k} name={k} value={v} ours show={(x) => percent(x, 1)} />)}</div>
        </div>
        <p className="takeaway">Why no sentiment score? We measured it: {pct(r.text_checks.sentiment.negative)} of the complaints are negative. A label that is almost always the same helps nobody, so the app shows the urgency instead.</p>
      </section>
    </>
  );
}
