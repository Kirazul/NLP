---
title: ComplaintLens
subtitle: Slides
team: Mohamed Aziz Mansour and Rimel Zouari
course: NLP semester project
date: 2026
---
# ComplaintLens

Read every complaint. See what matters.

<p class="soft">Mohamed Aziz Mansour and Rimel Zouari<br>NLP semester project, Dr Nizar Omheni, 2026–2027</p>

---

## Too many complaints, too few readers

<div class="cols" markdown="1">
<div markdown="1">

<p class="big">{{data/steps/near-copies of training texts removed from val/test:,}}</p>

real complaints, two months, one country.

</div>
<div markdown="1">

A team needs three answers every day:

- **What** is this complaint about?
- **Which one** first, and why?
- Is **something new** happening?

</div>
</div>

---

## One text in, a clear answer out

<div class="flow"><div><b>Clean</b>language, personal data hidden</div><div><b>Facts</b>amounts, dates, names</div><div><b>Meaning</b>384 numbers</div><div><b>Category</b>11 products, probability</div><div><b>Urgency</b>score and reasons</div><div><b>Similar</b>old cases, recurring problem</div></div>

- English and French. Other languages are **refused**, not guessed.
- Everything runs on this computer: no text leaves it.
- It orders the work. It does not decide who is right.

---

## The data: learn from the past, test on the future

| | Dates (2026) | Complaints |
|---|---|---|
| Train | 1 January to 7 February | {{data/split/train:,}} |
| Validation | 8 to 14 February | {{data/split/val:,}} |
| Test | 15 to 28 February | {{data/split/test:,}} |

- Public complaints of the US agency CFPB, labels chosen by the consumers
- Copies removed: **{{data/steps/at least 8 words:,}} → {{data/steps/copies removed:,}}** texts. Many people send the same letter.
- Near-copies of training texts removed from the test: no leakage

---

## Words win in English, meaning wins in French

<img src="figures/category-dark.png">

One rule in the system: **English uses words, French uses meaning**. Averaging both brings no reliable gain, so we kept the simple rule.

---

## Meaning crosses languages, words do not

<img src="figures/search-dark.png">

A French text finds its English original in the first ten: **{{search/B_find_the_original/E5 vectors (meaning), french query/recall_at_10:.0%}}** by meaning, {{search/B_find_the_original/BM25 (words), french query/recall_at_10:.0%}} by words.

---

## A test failed, and we learned something

<div class="cols" markdown="1">
<div markdown="1">

### The symptom

"ils ont saisi ma voiture": 2 good answers out of 10. After the correction: 5.

### The cause

The vector also says **how long** the text is. Short questions found short complaints ({{search/A2_short_questions/8 words, E5, raw/median_length_found}} words).

</div>
<div markdown="1">

### The correction

Subtract the average vector of texts of the same length.

### The effect, 8-word questions

**{{search/A2_short_questions/8 words, E5, raw/same_product_at_10:.0%}} → {{search/A2_short_questions/8 words, E5, length removed/same_product_at_10:.0%}}** of results about the right product. BM25: {{search/A2_short_questions/8 words, BM25 (words)/same_product_at_10:.0%}}, so the screen offers both.

</div>
</div>

---

## Urgency: rules we can see and dispute

<div class="cols" markdown="1">
<div markdown="1">

| Signal | Points |
|---|---|
| Fraud, or losing home or car | 40 |
| Legal action, hardship | 25 |
| Asked several times | 15 |
| Time pressure, large amount | 10 |

</div>
<div markdown="1">

### Why not a model?

No human has labelled urgency. A model would learn our own opinion and hide it.

### Why not sentiment?

We measured it: **{{text_checks/sentiment/negative:.0%}}** of the complaints are negative. It separates nothing.

</div>
</div>

---

## Is this week abnormal?

<img src="figures/alerts-dark.png">

Our rule: **{{alerts/false_alerts_per_week/ours (z-score on shares):.2f}}** false alert per week, against {{alerts/false_alerts_per_week/+50 % vs last week:.0f}} for "+50% in a week". Real example: TClub, 32 complaints for 2 expected.

---

## Reading 50 errors

<div class="cols" markdown="1">
<div markdown="1">

| Why | Errors |
|---|---|
| Two products in the same story | 23 |
| The text does not say which | 15 |
| Surprising choice of the consumer | 8 |
| The model is really wrong | 4 |

</div>
<div markdown="1">

### What it means

Most errors come from the **task**: one label is too few for a story with two products.

### And the model knows when it doubts

Over 90% sure: right **{{category/accuracy_by_probability/3/accuracy:.0%}}** of the time. Under 50%: {{category/accuracy_by_probability/0/accuracy:.0%}}.

</div>
</div>

---

## Demonstration

<img src="figures/app-overview.png" style="max-height:138mm">

---

## What we claim, and what we do not

<div class="cols" markdown="1">
<div markdown="1">

### Shown

- Words are enough for the product in English
- A multilingual encoder makes French possible without French training
- Few false alerts, large incidents found
- Every step can be explained

</div>
<div markdown="1">

### Not shown

- Quality on **real** French customers (ours is translated), or on 3-word questions
- That our urgency agrees with humans
- Causes: we give hints

### Next

Human urgency labels, real French texts, fine-tuning

</div>
</div>

---

# Thank you

Your questions are welcome.

<p class="soft">Every number of these slides is read from the files written by our experiments.<br>An AI coding assistant helped us; the report says for what.</p>
