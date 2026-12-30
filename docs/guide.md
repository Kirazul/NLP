---
title: ComplaintLens, the complete guide
subtitle: Everything we built, how it works, every choice and why, step by step
team: Mohamed Aziz Mansour and Rimel Zouari
course: Natural Language Processing, Dr Nizar Omheni, 5th year Data Science and AI
date: 30 December 2026
---
**How to use this guide.** Read parts 1 and 2 to know what the project is. Read part 5 with the application open: it follows a complaint from the first step to the last. Before the defence, read parts 8, 12 and 13. Every number here is read automatically from the files that the experiments wrote in `results/`.

[TOC]

## 1. The project in one page

Companies receive thousands of complaints. Nobody can read them all, so urgent cases wait and a new problem is noticed late. ComplaintLens reads them all.

**For one complaint**, in English or French, it says: what facts are inside (amounts, dates, companies), which product it is about, how urgent it is *and why*, and which old complaints look like it.

**For thousands of complaints**, it finds the recurring problems by itself, and it warns when a problem or a company suddenly receives many more complaints than usual, with a hint about where to look.

Three principles guided every choice:

1. **Simple enough to explain.** One small file per step, no part we cannot explain on a whiteboard.
2. **Measured, not claimed.** Every part is compared with a simpler solution. When the simple solution wins, we keep it, or we say why not.
3. **Private.** Everything runs on this computer. No text is sent anywhere, no paid service, no API key.

## 2. The contract: what goes in, what comes out

| | |
|---|---|
| **Input** | One text, English or French, from 4 words to 20,000 characters |
| **Output** | Text without personal data, language, facts, product (11 possible) with a probability, urgency (High, Medium, Low) with a score and reasons, 5 similar complaints, the recurring problem it belongs to |
| **Refused, with an explanation** | Fewer than 4 words; another language than English or French |
| **Not promised** | It does not answer the customer, does not say who is right, does not prove a cause |
| **Constraints** | A normal computer without a graphics card, no internet needed once installed, an answer in about a second |

## 3. The big picture

There are two moments. **Before**, once: we prepare the data and learn from it. **After**, each time someone uses the application.

**Before: nine scripts, run in order**

<div class="flow"><div><b>s1 Data</b>1 million rows become 30,610 clean complaints</div><div><b>s2 Vectors</b>each text becomes 384 numbers</div><div><b>s3, s4 Category</b>learn, compare, test in English and French</div><div><b>s5 to s8 Checks</b>search, problems, alerts, privacy</div><div><b>s9 Database</b>everything the screen needs</div></div>

**After: what happens when you press "Analyze"**

<div class="flow"><div><b>1 Clean</b>tidy text, language, hide personal data</div><div><b>2 Facts</b>amounts, dates, names</div><div><b>3 Meaning</b>384 numbers</div><div><b>4 Category</b>product, probability</div><div><b>5 Urgency</b>score and reasons</div><div><b>6 Similar</b>neighbours, problem</div></div>

These six steps are the numbered list of the page *Analyze*. The code has the same order: open `complaintlens/pipeline.py`, it is the heart of the project.

**The layers of our approved proposal, and where they are**

<div class="layers"><div><b>Data sources</b><span>Public CFPB complaints; the text box of the application</span></div><div><b>Preprocessing</b><span><code>clean.py</code>: cleaning, language, personal data</span></div><div><b>NLP</b><span><code>extract.py</code>, <code>category.py</code>, <code>priority.py</code></span></div><div><b>Representation</b><span><code>embed.py</code>: multilingual vectors</span></div><div><b>Intelligence</b><span><code>search.py</code>, <code>problems.py</code>, <code>trends.py</code></span></div><div><b>Analysis</b><span>probable causes in <code>trends.py</code>, urgency reasons in <code>priority.py</code></span></div><div><b>Dashboard, alerts</b><span><code>api.py</code> (server) and <code>web/</code> (screen)</span></div></div>

## 4. The data

### 4.1 Which data, and why

We use the complaints that Americans send to the **CFPB**, a public agency that protects bank customers. We chose it because the texts are real, long and written by angry people, not by students; because each complaint comes with labels chosen by the customer (product, issue), the date and the company; and because the agency says the data is free to use.

We looked at two exports. The most recent one, August 2026, has 667,140 rows but **one single text**: on 14 August 2026 the CFPB announced that it stops publishing them. So we use the export of January and February 2026. *Keep this file: it can no longer be downloaded with its texts.*

### 4.2 Step s1: from one million rows to 30,610 complaints

| Step | Left | Why |
|---|---|---|
| Rows in the export | {{data/steps/rows in the CFPB export:,}} | |
| With a written text | {{data/steps/with a written text:,}} | most people do not agree to publish their text |
| At least 8 words | {{data/steps/at least 8 words:,}} | nothing to understand in "bad bank" |
| Copies removed | {{data/steps/copies removed:,}} | the same model letter is sent by many people |
| Near-copies removed from validation and test | {{data/steps/near-copies of training texts removed from val/test:,}} | see below |

**Why copies are dangerous.** If a text is in the training part and its copy in the test part, the model only has to remember it. The score goes up, but it means nothing. This is **leakage**, and we met it in TP4: 73 of the 288 test texts were also in the training part. Two copies that differ only by a date must also be found, so we compare texts after removing digits, dates and punctuation. For texts that are *almost* the same, we compute the TF-IDF similarity with every training text and remove those at 0.9 or more.

### 4.3 The split: by date

| Part | Dates | Complaints | Used for |
|---|---|---|---|
| Train | 1 January to 7 February | {{data/split/train:,}} | learning |
| Validation | 8 to 14 February | {{data/split/val:,}} | choosing between models (with two more weeks replayed, see 8.2) |
| Test | 15 to 28 February | {{data/split/test:,}} | the final measure |

**Why not at random?** In real life a system learns from the past and works on the future. A random split mixes the days: a scandal of 20 February would be in both parts, and the test would be too easy.

### 4.4 What the data cannot tell

People who complain are not all customers. Complaints are not verified. Big companies receive more complaints because they have more customers. Some labels are debatable. The file `docs/data_card.md` lists everything.

## 5. The pipeline, step by step

### 5.1 Clean the text (`clean.py`)

**In:** `On XX/XX/2026, XXXX  XXXX withdrew {$15.00}` **Out:** `On …, … withdrew $15.00`

The CFPB hides personal details with `XXXX`. We replace each group by one "…", so a reader still sees that something is missing. We also repair spaces and a few traces of a bad export.

**What we do not do, and why.** We keep capital letters, punctuation and small words. In "they did **not** refund me", removing the stop word "not" would reverse the meaning. In TP4, 15 of the 52 errors came from negation. Capital letters help to find names.

> **A mistake we found by reading the data.** Our first version left pieces such as `/year>` in about 4,000 texts, because the CFPB also writes dates as `XX/XX/year>`. No score showed it. We saw it while reading complaints to name the groups. We fixed it, added tests, and ran all the experiments again.

### 5.2 Find the language (`clean.py`)

We use **py3langid**, a small ready-made detector. It looks at short sequences of letters: "tion", "eau" and "the" do not have the same frequency in French and English. It is right for {{text_checks/language/5 words:.1%}} of texts of only 5 words and {{text_checks/language/20 words:.1%}} with 20 words. Under 6 words no detector is reliable, so we only let it choose between English and French.

**Why not a bigger model?** Language detection is an almost solved problem. This one answers in under a millisecond.

### 5.3 Hide personal data (`clean.py`, `extract.py`)

E-mails, phone numbers, bank cards, IBANs and social security numbers have a *shape*, so a regular expression finds them. For cards we add the **Luhn checksum**: every real card number passes a small calculation on its digits, which avoids hiding an order number by mistake. People's names have no shape, so a model finds them (next step).

**How we measured it.** We hid one invented value of each kind in {{text_checks/privacy/texts:,}} complaints and counted those still visible. Hidden: e-mail {{text_checks/privacy/hidden/EMAIL:.1%}}, phone {{text_checks/privacy/hidden/PHONE:.1%}}, card {{text_checks/privacy/hidden/CARD:.1%}}, IBAN {{text_checks/privacy/hidden/IBAN:.1%}}. *Limit:* we invented these values ourselves; real people write in stranger ways.

**Only the masked text is saved.** The original never reaches the database.

### 5.4 Find the facts (`extract.py`)

- **Amounts and dates:** regular expressions, in English and French formats (`$1,250.00`, `1 250,00 €`, `3 mars 2026`).
- **Companies, places, people:** a **named entity recognition** model, already trained on ten languages (`Davlan/distilbert-base-multilingual-cased-ner-hrl`). It is a Transformer like the one of TP5, with a small layer on top that gives one label to each token: person, organisation, place or nothing.

We keep a name only if the model is at least 80% sure. When the customer names the company in the text, we find it in {{text_checks/names/company_found:.0%}} of cases ({{text_checks/names/texts}} texts checked).

### 5.5 Turn the meaning into numbers (`embed.py`)

This is the most important idea of the project. A computer cannot compare meanings, but it can compare numbers. An **encoder** turns a text into 384 numbers, its **vector** or **embedding**, so that two texts with a similar meaning get similar vectors, *even with different words, even in different languages*.

<div class="flow"><div><b>Tokens</b>"refund" becomes pieces with a number</div><div><b>12 Transformer blocks</b>each token looks at the others (attention, TP5)</div><div><b>Mean</b>average of all the tokens, without the padding</div><div><b>Length effect removed</b>our correction</div><div><b>Length 1</b>so a product gives the cosine</div></div>

**Which encoder?** `intfloat/multilingual-e5-small`: small (118 million parameters), open licence (MIT), trained so that similar texts are close, in about 100 languages. "Frozen" means that we use it as it is and never change its weights.

**Three details that matter**

- We write `query: ` before each text, because E5 was trained this way.
- We read at most 256 tokens. The attention cost grows with the square of the length (TP5, exercise 5.2), and customers say what matters early.
- Padding is ignored with a mask, as in the TP Transformer. Otherwise a text would get a different vector depending on its neighbours in the batch.

**Our correction: removing the length.** One of our automatic tests failed: the French search "ils ont saisi ma voiture" returned only 2 complaints about vehicle loans out of 10. We looked for the cause instead of changing the test. The vector also says *how long* the text is, so a question of 8 words found complaints of about 14 words, whatever their subject. The effect is known in research (Zhou et al., 2025).

The fix is one subtraction. We took 600 long training complaints and cut them to 8, 15, 30, 60, 120 and 240 words. For each length we computed the average vector. As the subjects are the same, what changes between these averages is the length. For any text we subtract the average of its length.

| Question | Before | After | Words (BM25) |
|---|---|---|---|
| 8 words | {{search/A2_short_questions/8 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/8 words, E5, length removed/same_product_at_10:.1%}} | {{search/A2_short_questions/8 words, BM25 (words)/same_product_at_10:.1%}} |
| 15 words | {{search/A2_short_questions/15 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/15 words, E5, length removed/same_product_at_10:.1%}} | {{search/A2_short_questions/15 words, BM25 (words)/same_product_at_10:.1%}} |
| 30 words | {{search/A2_short_questions/30 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/30 words, E5, length removed/same_product_at_10:.1%}} | {{search/A2_short_questions/30 words, BM25 (words)/same_product_at_10:.1%}} |

*Share of the 10 results about the same product. Test complaints as questions, training complaints as answers.*

### 5.6 Which product is it about? (`category.py`)

Two models, both a **logistic regression** (one weight per input and per product, then a softmax that gives probabilities). Only the input changes.

- **Words:** TF-IDF on words and pairs of words. It sees "escrow" or "MOHELA" exactly.
- **Meaning:** the 384 numbers of step 5.5.

The rule is one line of code: **English uses words, French uses meaning.** The word model has never seen a French word, so it is almost blind in French. The numbers are in part 8.

**Why did the sentence win?** We remove each sentence in turn and compute the probability again. The sentence whose absence hurts most is underlined on the screen.

**Why not one model for everything?** We tried the average of the two. On the validation weeks its gain in English is between {{category/validation_gain_95 of B1+E5 over B1/0:.3f}} to {{category/validation_gain_95 of B1+E5 over B1/1:.3f}}, and in French between {{french/validation/gain of B1+E5 over E5, french, 95/0:.3f}} to {{french/validation/gain of B1+E5 over E5, french, 95/1:.3f}}. Both intervals contain 0: the gain may be only chance. So we keep the simple rule.

### 5.7 How urgent is it? (`priority.py`)

A list of signals. Each signal found in the text adds its points, once.

| Signal | Points | Examples of words |
|---|---|---|
| Fraud or theft | 40 | stolen, scam, unauthorized, arnaque |
| Risk of losing home or car | 40 | foreclosure, repossessed, expulsion |
| Legal action | 25 | lawsuit, attorney, tribunal |
| Financial hardship | 25 | cannot afford, bankrupt, découvert |
| Asked several times | 15 | three times, no response, toujours pas |
| Time pressure | 10 | urgent, deadline |
| Large amount | 10 | $1,000 or more |

High from 50 points, Medium from 25, Low below.

**Why rules and not a model?** To learn, a model needs examples labelled "urgent" by humans, and our data has none. A model trained on labels we invented would only copy our invention. With rules, an analyst sees exactly why a complaint is urgent, can disagree, and can change one line. This is the *explainable prioritisation* promised in the proposal.

**Why these points?** They are our decision, not a discovery: losing a home or money to fraud is worse than waiting. We chose them by hand; they were not adjusted to improve a score.

**How do we know that it works?** We cannot compute an accuracy without human labels. We compared three signals with the issue chosen by the customer:

| Signal | Found when the issue says so | Found in the other complaints |
|---|---|---|
| Fraud or theft | {{text_checks/urgency/signals_vs_issue/Fraud or theft/flagged_among_them:.0%}} | {{text_checks/urgency/signals_vs_issue/Fraud or theft/flagged_among_the_others:.0%}} |
| Risk of losing home or car | {{text_checks/urgency/signals_vs_issue/Risk of losing home or car/flagged_among_them:.0%}} | {{text_checks/urgency/signals_vs_issue/Risk of losing home or car/flagged_among_the_others:.0%}} |
| Legal action | {{text_checks/urgency/signals_vs_issue/Legal action/flagged_among_them:.0%}} | {{text_checks/urgency/signals_vs_issue/Legal action/flagged_among_the_others:.0%}} |

The signals point in the right direction but miss cases, because people describe a fraud without using the word. **Your job:** label by hand the 100 complaints of `data/to_annotate.csv`, each of you alone. This would give the first real measure.

**Why no sentiment and no emotion?** The proposal announced them. We measured sentiment with the model of the TP Transformer: {{text_checks/sentiment/negative:.0%}} of the complaints are negative. A label that is almost always the same helps nobody. Emotion has no labels in our data, so we could not check it, and we do not show what we cannot check.

### 5.8 Find similar complaints (`search.py`)

All vectors have length 1, so the product of two vectors is the cosine of their angle: 1 means same direction, 0 means nothing in common. To search, we multiply the question by the table of 30,610 vectors: one operation, a few milliseconds, exact result.

**Why no FAISS or Qdrant,** which the proposal mentioned? They are made for millions of vectors, and they go faster by giving *approximate* results. With 30,610 vectors we do not need them. One dependency less, exact answers.

**Two modes.** "By meaning" uses the vectors. "By exact words" uses **BM25**, the classic formula of chapter 3, already inside SQLite: a rare word that is shared counts more, and a long text is penalised.

| Test | Random | Words (BM25) | Meaning (E5) |
|---|---|---|---|
| Same issue among the 10 nearest | {{search/A_same_problem/random/precision_at_10:.1%}} | {{search/A_same_problem/BM25 (words)/precision_at_10:.1%}} | {{search/A_same_problem/E5 vectors (meaning)/precision_at_10:.1%}} |
| From a French text, find its English original in the first 10 | | {{search/B_find_the_original/BM25 (words), french query/recall_at_10:.1%}} | {{search/B_find_the_original/E5 vectors (meaning), french query/recall_at_10:.1%}} |

Meaning wins on whole complaints and clearly wins between languages. Short questions are harder:

| Question | Random | Words (BM25) | Meaning, before correction | Meaning, ours |
|---|---|---|---|---|
| English, 8 words | {{search/A2_short_questions/random/same_product_at_10:.0%}} | {{search/A2_short_questions/8 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/8 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/8 words, E5, length removed/same_product_at_10:.1%}} |
| English, 15 words | {{search/A2_short_questions/random/same_product_at_10:.0%}} | {{search/A2_short_questions/15 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/15 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/15 words, E5, length removed/same_product_at_10:.1%}} |
| English, 30 words | {{search/A2_short_questions/random/same_product_at_10:.0%}} | {{search/A2_short_questions/30 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/30 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/30 words, E5, length removed/same_product_at_10:.1%}} |
| French, 8 words | {{search/A2_short_questions/french, random/same_product_at_10:.0%}} | {{search/A2_short_questions/french, 8 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 8 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 8 words, E5, length removed/same_product_at_10:.1%}} |
| French, 15 words | {{search/A2_short_questions/french, random/same_product_at_10:.0%}} | {{search/A2_short_questions/french, 15 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 15 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 15 words, E5, length removed/same_product_at_10:.1%}} |
| French, 30 words | {{search/A2_short_questions/french, random/same_product_at_10:.0%}} | {{search/A2_short_questions/french, 30 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 30 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 30 words, E5, length removed/same_product_at_10:.1%}} |

*Share of the 10 results about the right product.* For short English questions, words are a little better: that is why the screen offers both. In French, meaning is better, but with 8 words only about one result in three is right. **Advice for the demonstration: write a full sentence in French, not three words.**

### 5.9 Find the recurring problems (`problems.py`)

Nobody gave us a list of problems. **K-means** finds groups without labels:

1. put 40 centres at random places;
2. give each complaint to its nearest centre;
3. move each centre to the middle of its complaints;
4. repeat 2 and 3 until nothing moves.

**Naming the groups.** For each group we look for words that are frequent inside and rare elsewhere (*class-based TF-IDF*, the idea of BERTopic). The computer gives "access, locked, log"; we wrote "Locked out of my account". Then we read the most typical complaints of the group and write a clear title in `problem_names.json`. If the groups change, a group without a title simply shows its words.

**Why 40?** It is a choice of comfort: with 20, different problems are mixed; with 80, one problem is cut into pieces and nobody reads 80 lines. The measures do not name a winner:

| Groups | Input | Agreement with the official issues (NMI) | Stability |
|---|---|---|---|
| 20 | words | {{problems/comparison/0/nmi:.3f}} | {{problems/comparison/0/stability:.2f}} |
| 20 | vectors | {{problems/comparison/1/nmi:.3f}} | {{problems/comparison/1/stability:.2f}} |
| **40** | words | {{problems/comparison/2/nmi:.3f}} | {{problems/comparison/2/stability:.2f}} |
| **40** | **vectors (ours)** | {{problems/comparison/3/nmi:.3f}} | {{problems/comparison/3/stability:.2f}} |
| 80 | words | {{problems/comparison/4/nmi:.3f}} | {{problems/comparison/4/stability:.2f}} |
| 80 | vectors | {{problems/comparison/5/nmi:.3f}} | {{problems/comparison/5/stability:.2f}} |

NMI goes from 0 (no link) to 1 (same groups); random groups give {{problems/nmi_of_random_groups:.3f}}. Stability compares two runs with different random starts. **Honest reading:** in English, words make slightly better and more stable groups. So why do we keep the vectors? Because of French, and we measured it. We took 500 complaints, shortened them to 80 words and translated them. Does the short text join the problem of its full original?

| | Words | Vectors |
|---|---|---|
| Short English text | {{problems/short_text_joins_the_problem_of_the_original/english/TF-IDF + SVD:.0%}} | {{problems/short_text_joins_the_problem_of_the_original/english/E5 vectors:.0%}} |
| Its French translation | {{problems/short_text_joins_the_problem_of_the_original/french/TF-IDF + SVD:.0%}} | {{problems/short_text_joins_the_problem_of_the_original/french/E5 vectors:.0%}} |

Vectors lose a little in English and win a lot in French. It is a compromise, and not a perfect one: with 40 groups, more than half of the French texts still join a neighbouring problem. A few groups also gather a *way of writing* (short angry messages, legal letters) more than a subject. Their titles say so.

### 5.10 Alerts (`trends.py`)

**Question:** is this week abnormal, or is it chance?

Take a company with 1.7 complaints expected this week, given its share in the four weeks before. It receives 32. Counts of independent events follow a **Poisson law**, whose variance equals its mean, so the usual distance to the mean is about √expected. We compute

z = (observed − expected) / √(expected + 1)

and we raise an alert if z ≥ 3, with at least 10 complaints and at least 1.5 times more than expected. The three conditions avoid alerts such as "2 instead of 0".

**Why shares and not counts?** The number of published complaints changes a lot from one week to the next, for reasons that have nothing to do with customers. If everything doubles, nothing is abnormal.

**How do you test an alarm without knowing the real incidents?** In two ways. *False alarms:* we shuffle the dates of all complaints, so any alert is false by construction. *Detection:* we add artificial incidents of known size and count how many we find.

| | Simple rule: +50% in a week | Ours |
|---|---|---|
| False alerts per week (problems) | {{alerts/false_alerts_per_week/+50 % vs last week:.1f}} | {{alerts/false_alerts_per_week/ours (z-score on shares):.2f}} |
| Finds an incident of +50% | {{alerts/detection_rate/+50 % vs last week/+50%:.0%}} | {{alerts/detection_rate/ours (z-score on shares)/+50%:.0%}} |
| Finds an incident of +100% | {{alerts/detection_rate/+50 % vs last week/+100%:.0%}} | {{alerts/detection_rate/ours (z-score on shares)/+100%:.0%}} |

The same rule watches companies, with {{alerts/false_company_alerts_per_week:.1f}} false alert per week, because there are many more companies than problems. *Limit:* it misses small increases (+25%).

### 5.11 Probable causes (`trends.py`)

When an alert rings, where should we look? We compare the complaints of the alert with normal ones, for each company, state and issue: "72% of them say *money was not available*, against 1% usually".

- **Lift** = share in the alert / usual share.
- **Fisher's exact test** asks: could chance alone give this difference?
- **Benjamini-Hochberg** corrects for testing many values. If you test 100 useless values at 5%, about 5 will look interesting by luck.

In our simulations the company behind the incident comes first {{alerts/cause_found_first/ours (over-represented):.0%}} of the time, against {{alerts/cause_found_first/most frequent company:.0%}} if you simply take the company with the most complaints. *It is a hint, never a proof:* the screen says so.

## 6. The backend: the part you do not see

### 6.1 Three pieces

- **The functions** of part 5, in the folder `complaintlens/`. They know nothing about the web, so they can be tested alone.
- **The database** `data/app.db`: one **SQLite** file, with three tables. `complaints` (text, product, urgency, reasons, problem), `problems` (name, words, size, count per week), `alerts` (who, when, how many, expected, causes). A fourth, `words`, is the index of the exact-word search.
- **The server** `api.py`, written with **FastAPI**. It receives a request from the screen, calls the functions, and answers in JSON.

**Why SQLite and not PostgreSQL?** One file, nothing to install, already inside Python, and enough for one team. PostgreSQL becomes useful when many people write at the same time.

**Where are the vectors?** In `data/embeddings.npy`, loaded in memory at the start: 30,610 lines of 384 numbers, 47 MB.

### 6.2 What the server answers

| Address | What it gives |
|---|---|
| `GET /api/overview` | totals, products, problems, alerts (home page) |
| `GET /api/problems/5` | one problem: weeks, companies, causes |
| `GET /api/complaints?level=High` | a page of complaints, with filters |
| `GET /api/complaints/{id}` | one complaint, its facts and its neighbours |
| `GET /api/search?q=...&mode=meaning` | the 30 best results |
| `POST /api/analyze` | the six steps on a new text |
| `POST /api/complaints` | the same, then saves the masked text |
| `GET /api/results` | the numbers of the experiments (page Evaluation) |

FastAPI also writes a page to try each address: <http://127.0.0.1:8000/docs>.

### 6.3 Safety choices

- The server analyses the text again before saving it. It never trusts a result sent by the browser.
- Values are given to SQL separately from the command (`WHERE id = ?`), so a text such as `' OR 1=1` stays a text. A test checks it.
- A text is limited to 20,000 characters.
- The server listens only on this computer (`127.0.0.1`).

## 7. The interface: a professional dashboard

### 7.1 The five pages

<div class="fig" markdown="1">
<img src="figures/app-overview.png">

*Overview: the state of all the complaints in one look.*
</div>

| Page | Question it answers | What it shows |
|---|---|---|
| **Overview** | What is happening? | totals, alerts, complaints per week, products, largest problems, most urgent complaints |
| **Problems** | What comes back again and again? | the 40 groups, their share for 8 weeks, a filter; then one page per problem |
| **Complaints** | Where is this case? | search by meaning or by exact words, filters by product, urgency, company |
| **Analyze** | What does this text say? | the six steps on a new text, each with its proof and its time |
| **Evaluation** | Can I trust it? | our experiments, with the simple solutions beside ours |

<div class="fig" markdown="1">
<img src="figures/app-problem.png" style="max-height:88mm">

*One problem: its share per week (amber: abnormal), its products, its companies.*
</div>

<div class="fig" markdown="1">
<img src="figures/app-complaint.png" style="max-height:88mm">

*Complaints, after a click on the TClub alert: the same story, again and again.*
</div>

A click on a complaint opens a **panel on the right**, on any page: the product, the reasons of the urgency, the text with its important words in amber, the facts, and similar complaints. The page behind does not move, so the analyst keeps their place. The address of the page contains the number of the complaint: it can be copied and sent to a colleague.

### 7.2 The look, and why

We took the **dark theme of Spotify**: black menu, dark grey panels, white text, one green. We did *not* copy its organisation. Our first design was a real music player, with albums and a play button. It was original, but it looked like a game, and an analyst wants tables. We rebuilt it as a dashboard.

- **Green** is what you can press, and our own results in charts.
- **Amber and red** are kept for warnings. If everything has a colour, nothing is important.
- **Numbers are aligned** on the right, with digits of the same width, so columns can be compared.
- **Every alert has its proof** beside it, never a colour alone.

### 7.3 The drawing made of characters

We kept the ASCII art of our first project in one place: the banner of the Overview (`Lens.tsx`). Outside the glass, the complaints are noise (`.:-=+*#`). Under the glass, the real text appears and the important words turn green. This is exactly what the project does. The glass follows the mouse.

**How it works:** the banner is a grid of characters. For each cell we compute the distance to the centre of the glass. Closer than the radius: we draw the letter of a real complaint. Farther: we add three slow waves (sine functions) and choose a character, light where the sum is low, dense where it is high. We redraw it for every image of the screen, and only while it is visible.

### 7.4 One complaint, analysed

<div class="fig" markdown="1">
<img src="figures/app-analyze.jpg">

*Analyze, with the French example: phone and name hidden, urgent words in amber, the deciding sentence underlined.*
</div>

The coloured squares of step 3 are the 384 numbers of the text, compared with the average complaint. Green is above, grey is below. Nobody can read them one by one; the picture shows that a text has really become numbers.

### 7.5 Access for everyone

Everything works with the keyboard (Tab, Enter, Escape closes the panel). The magnifying glass stops moving if the computer asks for less animation. The page adapts to a phone.

### 7.6 The tools

**React** builds the page from small pieces: `pages/` has the five pages, `parts/` the pieces they share (the table, the panel, the charts, the glass). **TypeScript** checks that the screen and the server use the same names. **Vite** assembles the files. We wrote the styles ourselves in one file (`app.css`), and the charts too (`charts.tsx`, about 40 lines), without a component library, so nothing is hidden.

**Why React and not Streamlit?** Streamlit is faster to write but gives little control over the page: no side panel, no address for each complaint, no precise tables.

## 8. How we measured

### 8.1 The rules we followed

- **Learn on train, choose on validation, measure on test.** The words of TF-IDF and the averages by length are computed on train only. The groups of similar problems use all the complaints: they never see a label, so there is nothing to leak.
- **Always a baseline.** A score alone says nothing.
- **Macro-F1 first.** F1 mixes two questions: when we say "mortgage", are we right (precision)? do we find all the mortgages (recall)? *Macro* is the simple average over the 11 products, so the small ones count as much as the big ones. Accuracy hides them.
- **An interval, not only a number.** We draw 6,025 test complaints at random *with repetition*, compute the score, and start again 300 times (1,000 for search). The middle 95% of the scores is the interval (**bootstrap**). To compare two models we compute the interval of their *difference*: if it contains 0, we do not say that one is better.
- **The same start for chance.** The seed is always 42.

### 8.2 One honest remark about the test set

A test set should be used once. We computed our test scores several times: first complete run, simpler final model, length correction, repaired cleaning, then a better way to choose the settings. Each choice is justified by the validation weeks, not by the test, but we had seen the earlier test scores (macro-F1 between 0.70 and 0.73). We say it because a careful reader would ask.

**Why we changed the way we choose.** With one validation week (2,046 texts), "remove stop words" beat "balanced" by 0.0003. That is luck, not information. So we now replay **three weeks**: learn on everything before 25 January, predict the next week, move one week forward, twice. With {{category/validation_texts:,}} predictions, the difference becomes clear and stable.

### 8.3 Choosing the category model (validation)

| Model | Accuracy | Macro-F1 |
|---|---|---|
| B0, always the most frequent | {{category/validation/B0 always the most frequent category/accuracy:.3f}} | {{category/validation/B0 always the most frequent category/macro_f1:.3f}} |
| Words, C = 1 | {{category/validation/B1 TF-IDF, C=1/accuracy:.3f}} | {{category/validation/B1 TF-IDF, C=1/macro_f1:.3f}} |
| Words, C = 10 | {{category/validation/B1 TF-IDF, C=10/accuracy:.3f}} | {{category/validation/B1 TF-IDF, C=10/macro_f1:.3f}} |
| Words, C = 10, stop words removed | {{category/validation/B1 TF-IDF, C=10, stop words removed/accuracy:.3f}} | {{category/validation/B1 TF-IDF, C=10, stop words removed/macro_f1:.3f}} |
| **Words, C = 10, balanced (chosen)** | {{category/validation/B1 TF-IDF, C=10, balanced/accuracy:.3f}} | {{category/validation/B1 TF-IDF, C=10, balanced/macro_f1:.3f}} |
| Meaning, C = 1 | {{category/validation/E5 vectors, C=1/accuracy:.3f}} | {{category/validation/E5 vectors, C=1/macro_f1:.3f}} |
| **Meaning, C = 10 (chosen for French)** | {{category/validation/E5 vectors, C=10/accuracy:.3f}} | {{category/validation/E5 vectors, C=10/macro_f1:.3f}} |
| Meaning, C = 100 | {{category/validation/E5 vectors, C=100/accuracy:.3f}} | {{category/validation/E5 vectors, C=100/macro_f1:.3f}} |
| Meaning, C = 10, balanced | {{category/validation/E5 vectors, C=10, balanced/accuracy:.3f}} | {{category/validation/E5 vectors, C=10, balanced/macro_f1:.3f}} |
| Average of the two chosen models | {{category/validation/B1 + E5, average of the probabilities/accuracy:.3f}} | {{category/validation/B1 + E5, average of the probabilities/macro_f1:.3f}} |

*C is the freedom given to the model. "Balanced" means that a mistake on a rare product costs more.*

### 8.4 The category on the test

| Model | Accuracy | Macro-F1 | 95% interval |
|---|---|---|---|
| Always the most frequent (B0) | {{category/test/B0/accuracy:.3f}} | {{category/test/B0/macro_f1:.3f}} | {{category/test/B0/macro_f1_95/0:.3f}} to {{category/test/B0/macro_f1_95/1:.3f}} |
| **Words (B1), used for English** | {{category/test/B1/accuracy:.3f}} | {{category/test/B1/macro_f1:.3f}} | {{category/test/B1/macro_f1_95/0:.3f}} to {{category/test/B1/macro_f1_95/1:.3f}} |
| Meaning (E5) | {{category/test/E5/accuracy:.3f}} | {{category/test/E5/macro_f1:.3f}} | {{category/test/E5/macro_f1_95/0:.3f}} to {{category/test/E5/macro_f1_95/1:.3f}} |
| Average of both | {{category/test/B1+E5/accuracy:.3f}} | {{category/test/B1+E5/macro_f1:.3f}} | {{category/test/B1+E5/macro_f1_95/0:.3f}} to {{category/test/B1+E5/macro_f1_95/1:.3f}} |

<div class="fig" markdown="1">
<img src="figures/category.png">

*Left: words win in English. Right: words collapse in French, meaning resists.*
</div>

The score of meaning minus the score of words is between {{category/test_gain_95/E5 - B1/0:.3f}} and {{category/test_gain_95/E5 - B1/1:.3f}}. The interval does not contain 0: words are really better here.

### 8.5 The same complaints in French

| Model | In English | In French | 95% interval in French |
|---|---|---|---|
| Words | {{french/same_texts_in_both_languages/B1, english/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1, french/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1, french/macro_f1_95/0:.3f}} to {{french/same_texts_in_both_languages/B1, french/macro_f1_95/1:.3f}} |
| **Meaning, used for French** | {{french/same_texts_in_both_languages/E5, english/macro_f1:.3f}} | {{french/same_texts_in_both_languages/E5, french/macro_f1:.3f}} | {{french/same_texts_in_both_languages/E5, french/macro_f1_95/0:.3f}} to {{french/same_texts_in_both_languages/E5, french/macro_f1_95/1:.3f}} |
| Average of both | {{french/same_texts_in_both_languages/B1+E5, english/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1+E5, french/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1+E5, french/macro_f1_95/0:.3f}} to {{french/same_texts_in_both_languages/B1+E5, french/macro_f1_95/1:.3f}} |

The word model still gets some answers in French, thanks to names and words that are the same in both languages ("PayPal", "dispute"). Meaning loses much less.

### 8.6 Can we trust the probability?

| The model says | Texts | It is right |
|---|---|---|
| under 50% | {{category/accuracy_by_probability/0/n:,}} | {{category/accuracy_by_probability/0/accuracy:.1%}} |
| 50 to 70% | {{category/accuracy_by_probability/1/n:,}} | {{category/accuracy_by_probability/1/accuracy:.1%}} |
| 70 to 90% | {{category/accuracy_by_probability/2/n:,}} | {{category/accuracy_by_probability/2/accuracy:.1%}} |
| over 90% | {{category/accuracy_by_probability/3/n:,}} | {{category/accuracy_by_probability/3/accuracy:.1%}} |

In real use, a human could check only the answers under 50%.

### 8.7 The errors, read one by one

The model makes {{category/errors:,}} errors on the test. We read 50 of them, taken at random:

| Why | Out of 50 | Example |
|---|---|---|
| Two products in the same story | 23 | money sent from a bank account through a transfer application |
| The text does not say which product | 15 | "Account closed over 6 years ago. Wanting to know why" |
| The choice of the consumer is surprising | 8 | accounts opened by a thief, filed under "debt collection" |
| Clear text, the model is wrong | 4 | a car loan taken for a personal loan |

**What it means:** in about 4 cases out of 5, the difficulty is in the task, not in the model. One label per complaint is too few when the story has two products.


## 9. Everything that went wrong, and what we learned

| What happened | How we saw it | What we did | Lesson |
|---|---|---|---|
| The newest data file had 667,140 rows and one text | we counted the texts before starting | used the older export | look at the data first |
| Reading both files at once filled the memory | the computer became very slow | read by pieces of 100,000 rows | size matters |
| A very short search in French failed | an automatic test | measured the length effect and corrected it; the rest is a limit we report | a failing test is information |
| Pieces like `/year>` in 4,000 texts | reading complaints one by one | repaired the cleaning, ran everything again | scores do not show everything |
| Group titles were "called, said, told" | looking at the screen | list of empty words, then titles written by hand | a correct method can be useless to a human |
| Only one or two alerts on problems | looking at the results | applied the same rule to companies | an incident often belongs to one company |
| The causes of company alerts were empty | looking at the results | compared with all complaints, not with the company's few old ones | choose the right "normal" |
| The translation model came in an old format that can execute code | PyTorch refused to open it | did not disable the protection; used the same weights in the safe format | a protection is there for a reason |
| The database could not be rebuilt | an error message | stop the application before step s9 | Windows locks open files |
| The magnifying glass covered the title on small screens | looking at the page | smaller glass, darker background behind the title | test on several sizes |
| One validation week chose the settings by luck (0.0003 of difference) | the choice changed after a small repair | three weeks replayed | a tiny difference is not a result |
| `89,90 €` was not found in French texts | trying the French example on the new page | corrected the pattern, added 6 tests | our tests only had large amounts |
| The amber words covered half of the text | looking at the page | keep the exact words found, not the words around | show the proof, only the proof |
| Our own mark `[NAME]` was read as a company called "NAME" | opening a saved complaint | ignore our marks | test the second reading too |
| The interface looked like a music player, not like a tool | one of us said so | rebuilt as a dashboard, theme kept | ask a user early |

## 10. What changed since the first project and the proposal

The idea is the same. We removed what made the first version too complex.

| Before | Now | Why |
|---|---|---|
| An invented company with five channels | Real complaints from a public agency | nothing to invent, nothing to defend |
| Answers written by a large language model | No generated text | cannot be checked, needs a service, outside the subject |
| Many interacting modules (15,600 lines) | One small file per step | each of us can explain everything |
| FAISS or Qdrant | A product of matrices | 30,610 vectors are few |
| PostgreSQL | SQLite | one file, nothing to install |
| Sentiment and emotion | Urgency with reasons | {{text_checks/sentiment/negative:.0%}} are negative; emotion cannot be checked |
| Fine-tuned model | Frozen encoder and logistic regression | no graphics card needed, quick to repeat; first item of future work |
| Arabic and Tunisian (optional) | English and French | no complaints in these languages to measure |
| Docker | `uv sync` | two commands are enough, and we could not test Docker here |

*The specification asks that an important change of method be agreed with the teacher. The simplest is to show this table to Dr Omheni before the defence.*

## 11. Run it and show it

**Start:** double-click `start.cmd` in the folder `complaintlens`. The page opens by itself.

**The five-minute demonstration**

1. **Overview** (40 s). "30,610 complaints. Nobody can read them. The computer can." Move the mouse over the magnifying glass. Show the first line of *Alerts*: TClub, 32 complaints instead of 2.
2. **Problems** (50 s). Open "Wrong late payments on a credit report". The amber week, the companies. "Nobody told the computer that this problem exists."
3. **One complaint** (60 s). Click a line. Read the reasons of the urgency, then the amber words in the text: the proof is there. Press Escape.
4. **Analyze** (90 s). Choose the French example. Go down the six steps: the phone and the name disappear, the product is found although the model never studied French, the urgency gives its reasons, the similar complaints are in English.
5. **Complaints** (30 s). Click the French example of the search, then "By exact words". "Meaning crosses languages. Words find a complaint only if it contains the same words."
6. **Evaluation** (30 s). "Each number comes from an experiment you can run again."

**If something fails.** Port busy: close the other window of the application. Nothing on screen: read the black window, the error is there. Always start the application ten minutes before the defence.

## 12. Change the code: exercises for the defence

The teacher may ask you to modify something. Practise these.

**1. Add a word to an urgency signal.** File `priority.py`, signal "Time pressure": add `|right now` after `emergency`. Restart, analyse "I need my money right now, please help me". The signal appears.

**2. Change the limit of High urgency.** Same file, last lines: `score >= 50`. New analyses change at once; the old complaints change after step s9.

**3. Show 10 similar complaints instead of 5.** File `pipeline.py`: `most_similar(vector, vectors, 5)`, write 10. One automatic test expects 5 and will fail: it has done its job. Change it too.

**4. Make alerts more sensitive.** File `trends.py`: `MIN_Z = 2`. Run step s7: more incidents are found *and* there are more false alerts. That is the whole question of alarms.

**5. Make 20 groups.** File `problems.py`: `N_PROBLEMS = 20`. Run steps s6, s7 and s9. The titles become words again, because nobody has named the new groups.

**6. Find where a number comes from.** Take the macro-F1 of the report. It is in `results/category.json`, under `test`, `B1`. The file is written by the function `save` at the end of `scripts/s3_category.py`, and the score is computed by `scores` in `scripts/common.py`.

After a change: `uv run pytest`. It takes less than a minute.

## 13. Questions the teacher may ask

**What is your own contribution, if the encoder comes from others?** The data work (copies, split by date, cleaning), the comparison that shows when words beat meaning, the length correction and its measure, the urgency rules, the alert method and its test with artificial incidents, and the application.

**Why does a simple method beat a Transformer for the category?** Products are recognised by words: "escrow" means mortgage, "MOHELA" means student loan. TF-IDF sees these exact words. The encoder summarises 256 tokens in 384 numbers and loses some of them; it was trained for general similarity, not for our products.

**So why keep the Transformer?** For what words cannot do: French, similar complaints, groups shared by two languages.

**Would fine-tuning be better?** Probably. Correa and Correa (2022) report 87 to 88% accuracy with fine-tuned Transformers on another CFPB sample, against 78 to 84% for bag-of-words models. Their data and split are different, so we cannot compare directly. It needs a graphics card and hours; our version learns in minutes on any computer.

**What is TF-IDF?** For each word: how often it appears in the text, multiplied by how rare it is in all texts. "The" is everywhere, so its weight is near 0.

**What is a logistic regression?** One weight per word and per product. We add the weights of the words in the text, one total per product, and the softmax turns the totals into probabilities. Learning means finding the weights that make the right answers probable.

**What is C (or alpha)?** The freedom of the model. With a very large C it learns the training texts by heart; with a very small C it learns almost nothing. We tried several values on the validation weeks.

**What does "balanced" mean?** Mistakes on rare products cost more during learning. Otherwise the model ignores "debt management" (1% of the data).

**What is attention?** Each token asks a question to all the others and takes information from those that answer best. See our TP5.

**Why no causal mask here?** The mask of TP5 hides the future, for models that write. Ours reads, so each token may look at the whole text.

**Why the mean of the tokens and not `[CLS]`?** E5 was trained with the mean. We must use a model the way it was trained.

**What is cosine similarity?** The cosine of the angle between two vectors. It compares directions, not lengths.

**Why is accuracy not enough?** Always answering "debt collection" gives {{category/test/B0/accuracy:.0%}} accuracy, and a macro-F1 of {{category/test/B0/macro_f1:.2f}}.

**What is leakage? How did you avoid it?** Information from the test that enters the learning. We removed copies and near-copies, split by date, and computed every transformation on train only.

**Can you trust the probability?** Partly: see the table 8.6. When the model says more than 90%, it is right {{category/accuracy_by_probability/3/accuracy:.0%}} of the time; under 50%, {{category/accuracy_by_probability/0/accuracy:.0%}}. The screen shows the probability for this reason.

**How do you explain a category?** We remove each sentence in turn and compute the probability again. The sentence whose absence hurts most is underlined.

**Is your French test realistic?** No, and we say it. The texts are translated by a machine: no spelling mistakes, no slang, American situations. It shows that the method crosses languages, not its quality on real French customers.

**What if someone writes in Tunisian dialect?** The application refuses and says why: the detector does not recognise English or French. We tried four sentences, in Arabic and in Latin letters, and all four were refused. We have no Tunisian data to measure more, so we do not pretend.

**Can the system be unfair?** Yes. A person who writes well, with legal words, may get a higher urgency than a person with the same problem who writes badly. That is why the score is an aid to order the work, never a decision, and why its reasons are visible.

**What about privacy?** Everything is local, personal data is hidden before saving, and the CFPB had already removed it from the public texts.

**What would you do with one more month?** Label urgency by hand, collect real French complaints, fine-tune the encoder, combine words and meaning for short questions.

## 14. Small dictionary

| Word | Meaning | Course |
|---|---|---|
| Token | A piece of text, often a part of a word | Ch. 2 |
| Bag of words | A text seen as a list of words, without order | Ch. 2 |
| TF-IDF | Weight of a word: frequent here, rare elsewhere | Ch. 3 |
| BM25 | Improved TF-IDF for search engines | Ch. 3 |
| Baseline | The simple solution we must beat | Ch. 1 |
| Leakage | The test helps the learning, by accident | Ch. 3, TP4 |
| Macro-F1 | Average of the F1 of each class | Ch. 1 |
| Embedding, vector | A text as a list of numbers | TP Transformer |
| Encoder | The Transformer that makes the vector | Ch. 8 |
| Attention | How tokens exchange information | Ch. 8, TP5 |
| Softmax | Turns scores into probabilities of sum 1 | TP5 |
| Frozen | We do not change the weights of the model | Ch. 8 |
| K-means | Groups without labels | Part 5.9 |
| z-score | Distance to the expected value, in usual distances | Part 5.10 |
| Bootstrap | Interval made by drawing again from the test | Part 8 |
| API | The addresses where the server answers | Part 6 |

## 15. Everything we did, in order

**Preparation**

1. Read the whole Classroom: 16 posts, the grading document, the syllabus, chapters 1, 2, 3 and 8, all the labs.
2. Filed the documents in `Desktop/NLP`: `Course`, `Labs`, `Project`.
3. Read the first project (15,600 lines). Kept the idea, the masking of personal data, the detection of bursts and the test of causes. Kept the ASCII art. Left the rest. The old folder was not modified.

**The three labs** (each in its folder, with its report)

4. TP4: scoping sheet, then exercises. Found that the colleague's data had 240 copies and 73 leaked texts; corrected the bench; compared four models; read the 52 errors one by one.
5. TP5: attention, mask, heads, positions and the complete block, with tests; three bugs isolated; two extensions.
6. TP Transformer: model on this computer, `pipeline` redone by hand, offline script, three errors explained, three extensions.

**The project**

7. Checked the terms of use of the data; compared two exports; chose January and February 2026.
8. Wrote the data script; removed copies; split by date.
9. Chose the encoder; wrote the pipeline, one file per step; 31 first tests.
10. Computed the vectors; compared the category models; chose the simplest that is as good.
11. Grouped the complaints; tried 9 ways to transform the vectors before grouping, kept the direct one.
12. Tested the alerts with shuffled dates and artificial incidents; added the alerts on companies.
13. Wrote the server, the database and the interface; tests of the whole application.
14. Found and corrected the length effect.
15. Translated test complaints into French; measured the transfer; added a French validation set to choose correctly.
16. Read 50 errors of category and sorted them.
17. Found and repaired the cleaning problem; ran everything again from step s2.
18. Read typical complaints of each of the 40 groups; wrote the titles.
19. Replaced one validation week by three; measured short questions and problems in French.
20. Rebuilt the interface: a dashboard with a dark theme instead of a music player. Corrected the French amounts, the highlighted words and the saved names.
21. Tested every page, on computer and phone sizes; corrected what was wrong.
22. Wrote the report, the slides and this guide; numbers read from the results.

## 16. What only you can do

- **Read and rehearse.** The oral is individual and counts 15 points out of 100.
- **Check the 50 errors** in `results/category_errors_50_read.csv`: the first sorting was made with the assistant.
- **Label the 100 complaints** in `data/to_annotate.csv`, one column each, without talking. Then compare.
- **Complete the contribution statement** of the report: who did what, truthfully.
- **Team names.** Check that they match the approved proposal. If not, tell the teacher.
- **Submit.** Nothing was submitted or published for you.

*This project and its documents were made with the help of an AI coding assistant (Claude Code), as the report declares.*
