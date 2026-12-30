---
title: ComplaintLens: understanding and prioritising customer complaints
subtitle: Technical report, NLP semester project 2026–2027
team: Mohamed Aziz Mansour and Rimel Zouari
course: Polytechnic Engineering High School, Data Science and AI, 5th year. Instructor: Dr Nizar Omheni
date: 30 December 2026
---
## Abstract

Companies receive more complaints than they can read. ComplaintLens turns each complaint, in English or French, into structured information (facts, product, urgency with reasons, similar cases) and, over thousands of complaints, discovers recurring problems and raises an alert when one grows abnormally. It runs entirely on a normal computer. We use {{data/steps/near-copies of training texts removed from val/test:,}} public complaints from the US Consumer Financial Protection Bureau, split by date. For the product, a TF-IDF model with logistic regression reaches a macro-F1 of {{category/test/B1/macro_f1:.3f}} on complaints received later, better than a frozen multilingual encoder ({{category/test/E5/macro_f1:.3f}}) and far above the majority class ({{category/test/B0/macro_f1:.3f}}). On the same 500 complaints translated into French, the order is reversed ({{french/same_texts_in_both_languages/B1, french/macro_f1:.3f}} against {{french/same_texts_in_both_languages/E5, french/macro_f1:.3f}}), so the system uses words for English and the encoder for French. From a machine-translated French text, search by meaning finds the English original among {{data/split/test:,}} complaints in the first ten results {{search/B_find_the_original/E5 vectors (meaning), french query/recall_at_10:.1%}} of the time, against {{search/B_find_the_original/BM25 (words), french query/recall_at_10:.1%}} for BM25. We also show that the raw encoder confuses the length of a text with its meaning and correct it with one subtraction. The alert method raises {{alerts/false_alerts_per_week/ours (z-score on shares):.2f}} false alert per week, against {{alerts/false_alerts_per_week/+50 % vs last week:.1f}} for a simple rule. We report the negative results and the limits, in particular that urgency has no human reference yet.

## 1. Introduction and problem statement

A support team must answer three questions every day: *what is this complaint about? which one first? is something new happening?* Reading by hand does not scale, and a plain keyword filter misses paraphrases and other languages.

**Input.** One free text in English or French, from 4 words to 20,000 characters. **Output.** (i) the text without personal data; (ii) amounts, dates, organisations, places; (iii) one product among 11, with a probability and the sentence that decided it; (iv) an urgency level with a score and its reasons; (v) the most similar known complaints and the recurring problem it belongs to. Over a collection: recurring problems, weekly alerts and probable causes.

**Constraints.** Local execution without a graphics card (personal data must not leave the machine), an interactive answer time, and a system that every member can explain completely. **Outside the scope.** Other languages and texts under four words are refused with a message. The system does not answer customers, does not judge who is right and does not prove causes.

**Questions.** (Q1) Does a multilingual Transformer encoder improve on TF-IDF for the product? (Q2) What remains when the text is in French, while all training data is English? (Q3) Does search by meaning beat BM25? (Q4) Can abnormal growth be detected with few false alerts?

**Our contribution** is not the pretrained encoder. It is the leak-free dataset, the controlled comparison between words and meaning, the measured correction of the length effect, the transparent urgency score, the alert method and its evaluation protocol, and the application that shows every step.

## 2. Related work and technical background

**Classification of financial complaints.** Correa and Correa [1] classify CFPB complaints into 11 products. They report 77.8% accuracy for TF-IDF with naive Bayes, 84.4% for a bag-of-words neural model, 87.05% for fine-tuned DistilBERT and 88.05% for FinBERT. Their period, class balance and split differ from ours, so these values are a reference point and not a competitor under the same protocol.

**Text representation.** TF-IDF weights words by frequency and rarity; it is exact on vocabulary but blind to synonyms and languages. Transformer encoders [2] build contextual vectors with self-attention. Sentence-BERT [3] trains them so that cosine similarity reflects meaning. Multilingual E5 [4] extends this to about one hundred languages with contrastive learning on text pairs; we use its smallest version.

**Length effects.** Zhou et al. [5] show that embeddings of long texts gather together, which makes short and long texts inconsistent. We observe the same effect in our search and propose a simple correction (Section 4.3).

**Search and topics.** BM25 [6] is the standard baseline for search by words. BERTopic [7] groups document vectors and names the groups with a class-based TF-IDF; we keep this naming idea with a plain k-means. For probable causes we test many values at once, so we control the false discovery rate with the Benjamini-Hochberg procedure [8].

## 3. Dataset

**Source.** Consumer Complaint Database of the CFPB [9], export of the complaints received from 1 January to 28 February 2026. Consumers choose the product and the issue in a list and may add a text. The agency states that the published data is freely available to use, analyse and build on. It replaces personal details with `XXXX` before publication. We found no formal licence text. *Since 14 August 2026 the agency no longer publishes the texts*, so the file is needed to reproduce this work.

| Step | Complaints left |
|---|---|
| Rows in the export | {{data/steps/rows in the CFPB export:,}} |
| With a text | {{data/steps/with a written text:,}} |
| At least 8 words | {{data/steps/at least 8 words:,}} |
| Identical texts removed (dates, digits and punctuation ignored) | {{data/steps/copies removed:,}} |
| Validation and test texts too close to a training text removed (TF-IDF cosine ≥ 0.9) | {{data/steps/near-copies of training texts removed from val/test:,}} |

*Table 1. From the export to the dataset.*

**Split.** By date, as in real use: train 1 January to 7 February ({{data/split/train:,}}), validation 8 to 14 February ({{data/split/val:,}}), test 15 to 28 February ({{data/split/test:,}}). A random split would put complaints about the same event on both sides.

**Description.** {{data/companies:,}} companies, {{data/issues}} issues, 11 products from 28.8% (debt collection) to 1.0% (debt management). Median length {{data/words/median:.0f}} words, 95% under {{data/words/p95:.0f}}.

**French sets.** No French complaints exist in the source. We translated 500 test and 500 validation complaints (first sentences, about 80 words) with OPUS-MT [10]. This French is cleaner than real messages, and the translator makes errors, even on amounts. It measures transfer between languages, not quality on real French customers.

**Limits.** People who complain are not a sample of all customers; texts are unverified; large companies appear more because they are large; some labels are debatable (Section 7); two months only; American context.

## 4. Methodology and architecture

<div class="flow"><div><b>Clean</b>normalise, language, hide personal data</div><div><b>Facts</b>patterns and named entities</div><div><b>Meaning</b>E5 vector, length removed</div><div><b>Category</b>linear models</div><div><b>Urgency</b>transparent rules</div><div><b>Similar</b>cosine, nearest problem</div></div>

*Figure 1. The path of one complaint. The same functions serve the experiments and the application.*

### 4.1 Preparation of the text

We normalise Unicode, show hidden details as "…" and repair spacing. We **keep** case, punctuation, stop words and negation: they carry meaning ("did not refund"), capitals help named entities, and the encoder has its own tokeniser and was trained on natural text. Removing stop words changes the validation score of TF-IDF by less than 0.01 (Table 2), so it would bring nothing for a real risk on negation. Language is found with py3langid. E-mails, phones, cards (with the Luhn checksum), IBANs and social security numbers are masked by patterns, names of people by a multilingual entity model [11]. Only the masked text is stored.

### 4.2 Product

**Words.** TF-IDF on words and pairs of words (at least 3 documents, 100,000 features, logarithmic frequency), then a logistic regression with balanced classes. **Meaning.** The frozen encoder, then a logistic regression on its 384 numbers. We chose frozen features rather than fine-tuning because we have no usable graphics card and because the experiment then isolates one question: what does the representation bring? The deciding sentence is found by removing each sentence in turn and measuring the loss of probability.

### 4.3 Meaning, and the length correction

We average the token vectors of multilingual-e5-small (256 tokens at most), ignoring padding, and scale the result to length 1. The raw vectors encode the length of the text: with 8-word questions, the nearest complaints have a median length of {{search/A2_short_questions/8 words, E5, raw/median_length_found}} words, while the median of the collection is {{data/words/median:.0f}}.

We cut 600 long training complaints to n = 8, 15, 30, 60, 120 and 240 words and compute the average vector a(n). The subjects are identical, so differences between averages come from the length. For a text of vector v with m words, we use v − a(n) for the n closest to m, scaled back to length 1. The correction needs no label and was decided on 500 validation complaints.

### 4.4 Urgency

Six families of expressions, in both languages, and large amounts add between 10 and 40 points. High starts at 50, Medium at 25. We prefer rules to a model because no human urgency label exists: a classifier would only learn our own assumptions while hiding them. Every point is visible and can be disputed.

### 4.5 Similar complaints and recurring problems

Search multiplies the question by the matrix of all vectors: exact, and a few milliseconds for 30,610 texts, so an approximate index (FAISS, Qdrant) is not justified. A second mode offers BM25. Problems are found with k-means (k = 40) on the same vectors; Section 6.4 compares them with groups made from words. Each group is described by words frequent inside and rare elsewhere. The clear titles on the screen were written by hand after reading typical complaints; this is the only manual step.

### 4.6 Alerts and probable causes

For a problem or a company in week w, the expected count e is its share during the four previous weeks multiplied by the total of week w. Shares are necessary because the published volume varies strongly from week to week. Under a Poisson model the standard deviation is close to √e, hence z = (x − e)/√(e + 1). We raise an alert if z ≥ 3, x ≥ 10 and x ≥ 1.5 e. Inside an alert, each value (company, state, issue) is compared with normal complaints by its lift and Fisher's exact test, with a 5% false discovery rate. The result is a hint, not a causal claim.

### 4.7 Implementation

Python 3.12, PyTorch and Transformers for the pretrained models, scikit-learn for learning, FastAPI for the server, SQLite for storage and keyword search, React and TypeScript for the interface. The interface is a dashboard with five pages: overview, problems, complaints, analysis of a new text, evaluation. The analysis page shows the six steps of Figure 1 with the proof found at each step, so that a user sees how a result was obtained.

<div class="fig" markdown="1">
<img src="figures/app-analyze.jpg" style="max-height:92mm">

*Figure 2. Analysis of a French complaint. Phone and name are hidden, urgent words are in amber, the sentence that decided the product is underlined.*
</div>

## 5. Experimental protocol

**Metrics.** Products are imbalanced, so the main metric is macro-F1 (the simple average of the F1 of each product); accuracy is secondary. Search uses the share of the first 10 results with the same official issue, and Recall@10 when exactly one answer is right. Groups use normalised mutual information (NMI) with the official issues, and stability between random starts. Alerts use false alerts per week and the detection rate.

**Baselines.** Majority class and TF-IDF for the product; random order and BM25 for search; word-based and random groups for problems; "+50% in a week" for alerts; the most frequent company for causes.

**Choices and test.** Settings are chosen by replaying three weeks: learn on all complaints before a week, predict this week, move forward (25 January to 14 February, {{category/validation_texts:,}} predictions). Final models learn on the training part only. Intervals come from bootstrap samples of the evaluated texts (300 for the product, 1,000 for search). A difference whose interval contains 0 is not presented as an improvement.

**Transparency.** The test scores were computed several times during development: after simplifying the model, after the length correction, after repairing the cleaning, and after replacing a single validation week, where two settings differed by 0.0003, by three. Every choice rests on validation data, but earlier test scores (0.70 to 0.73) were known. The test estimate may therefore be slightly optimistic.

## 6. Results and interpretation

### 6.1 Product, English (Q1)

| Model (validation, three weeks) | Accuracy | Macro-F1 |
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

*Table 2. Choice of the settings. C is the inverse of the regularisation strength.*

| Model (test) | Accuracy | Macro-F1 | 95% interval |
|---|---|---|---|
| Always the most frequent (B0) | {{category/test/B0/accuracy:.3f}} | {{category/test/B0/macro_f1:.3f}} | {{category/test/B0/macro_f1_95/0:.3f}} to {{category/test/B0/macro_f1_95/1:.3f}} |
| **Words (B1), used for English** | {{category/test/B1/accuracy:.3f}} | {{category/test/B1/macro_f1:.3f}} | {{category/test/B1/macro_f1_95/0:.3f}} to {{category/test/B1/macro_f1_95/1:.3f}} |
| Meaning (E5) | {{category/test/E5/accuracy:.3f}} | {{category/test/E5/macro_f1:.3f}} | {{category/test/E5/macro_f1_95/0:.3f}} to {{category/test/E5/macro_f1_95/1:.3f}} |
| Average of both | {{category/test/B1+E5/accuracy:.3f}} | {{category/test/B1+E5/macro_f1:.3f}} | {{category/test/B1+E5/macro_f1_95/0:.3f}} to {{category/test/B1+E5/macro_f1_95/1:.3f}} |

*Table 3. Test, {{data/split/test:,}} complaints from 15 to 28 February.*

*Observation.* The encoder is below TF-IDF; the interval of the difference is {{category/test_gain_95/E5 - B1/0:.3f}} to {{category/test_gain_95/E5 - B1/1:.3f}}. Averaging both gives no reliable gain: {{category/validation_gain_95 of B1+E5 over B1/0:.3f}} to {{category/validation_gain_95 of B1+E5 over B1/1:.3f}} on validation, and {{category/test_gain_95/B1+E5 - B1/0:.3f}} to {{category/test_gain_95/B1+E5 - B1/1:.3f}} on the test. We keep the simplest. *Interpretation.* Products are often given by precise words ("escrow", "MOHELA") that a 384-number summary of 256 tokens may lose. This result is about a *frozen* small encoder; it says nothing against fine-tuned Transformers, for which [1] reports better accuracy on other data.

The probability is informative: the model is right {{category/accuracy_by_probability/0/accuracy:.0%}} of the time when it gives less than 50%, and {{category/accuracy_by_probability/3/accuracy:.0%}} above 90%.

### 6.2 Product, French (Q2)

<div class="fig" markdown="1">
<img src="figures/category.png">

*Figure 3. Macro-F1 with 95% intervals. Left: test, English. Right: 500 of these complaints translated into French.*
</div>

| Model | Same texts in English | In French | 95% interval, French |
|---|---|---|---|
| Words | {{french/same_texts_in_both_languages/B1, english/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1, french/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1, french/macro_f1_95/0:.3f}} to {{french/same_texts_in_both_languages/B1, french/macro_f1_95/1:.3f}} |
| **Meaning, used for French** | {{french/same_texts_in_both_languages/E5, english/macro_f1:.3f}} | {{french/same_texts_in_both_languages/E5, french/macro_f1:.3f}} | {{french/same_texts_in_both_languages/E5, french/macro_f1_95/0:.3f}} to {{french/same_texts_in_both_languages/E5, french/macro_f1_95/1:.3f}} |
| Average of both | {{french/same_texts_in_both_languages/B1+E5, english/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1+E5, french/macro_f1:.3f}} | {{french/same_texts_in_both_languages/B1+E5, french/macro_f1_95/0:.3f}} to {{french/same_texts_in_both_languages/B1+E5, french/macro_f1_95/1:.3f}} |

*Table 4. The same 500 test complaints in two languages.*

Without any French example in training, the encoder keeps most of its score while words lose more than half. On the French validation set the gain of the average over the encoder is {{french/validation/gain of B1+E5 over E5, french, 95/0:.3f}} to {{french/validation/gain of B1+E5 over E5, french, 95/1:.3f}}: not reliable, so French uses the encoder alone. The language is detected correctly for all {{french/complaints}} pairs, which are long, clean texts.

### 6.3 Search (Q3)

| Same official issue in the first 10 | Value | 95% interval |
|---|---|---|
| Random | {{search/A_same_problem/random/precision_at_10:.1%}} | {{search/A_same_problem/random/95/0:.1%}} to {{search/A_same_problem/random/95/1:.1%}} |
| BM25 | {{search/A_same_problem/BM25 (words)/precision_at_10:.1%}} | {{search/A_same_problem/BM25 (words)/95/0:.1%}} to {{search/A_same_problem/BM25 (words)/95/1:.1%}} |
| Meaning | {{search/A_same_problem/E5 vectors (meaning)/precision_at_10:.1%}} | {{search/A_same_problem/E5 vectors (meaning)/95/0:.1%}} to {{search/A_same_problem/E5 vectors (meaning)/95/1:.1%}} |

*Table 5. 1,000 test complaints searched among {{search/A_same_problem/searched:,}} training complaints.*

The gain of meaning over BM25 is small but reliable ({{search/A_same_problem/E5 - BM25, 95/0:.1%}} to {{search/A_same_problem/E5 - BM25, 95/1:.1%}}). Absolute values are low because 85 issues overlap and only one label is accepted.

| Question | Random | BM25 | Meaning, raw | Meaning, corrected |
|---|---|---|---|---|
| English, 8 words | {{search/A2_short_questions/random/same_product_at_10:.0%}} | {{search/A2_short_questions/8 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/8 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/8 words, E5, length removed/same_product_at_10:.1%}} |
| English, 15 words | {{search/A2_short_questions/random/same_product_at_10:.0%}} | {{search/A2_short_questions/15 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/15 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/15 words, E5, length removed/same_product_at_10:.1%}} |
| English, 30 words | {{search/A2_short_questions/random/same_product_at_10:.0%}} | {{search/A2_short_questions/30 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/30 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/30 words, E5, length removed/same_product_at_10:.1%}} |
| French, 8 words | {{search/A2_short_questions/french, random/same_product_at_10:.0%}} | {{search/A2_short_questions/french, 8 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 8 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 8 words, E5, length removed/same_product_at_10:.1%}} |
| French, 15 words | {{search/A2_short_questions/french, random/same_product_at_10:.0%}} | {{search/A2_short_questions/french, 15 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 15 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 15 words, E5, length removed/same_product_at_10:.1%}} |
| French, 30 words | {{search/A2_short_questions/french, random/same_product_at_10:.0%}} | {{search/A2_short_questions/french, 30 words, BM25 (words)/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 30 words, E5, raw/same_product_at_10:.1%}} | {{search/A2_short_questions/french, 30 words, E5, length removed/same_product_at_10:.1%}} |

*Table 6. Short questions: share of the first 10 results about the same product. Ablation of the length correction.*

The correction helps most where the raw vectors are weakest. For short English questions BM25 stays slightly better, so the application offers both modes. In French, meaning is better than words, but with 8 words only about a third of the results are right: this is a real limit of the system. With a full text of about 80 words, the English original is among the first ten {{search/B_find_the_original/E5 vectors (meaning), french query/recall_at_10:.1%}} of the time.

<div class="fig" markdown="1">
<img src="figures/search.png">

*Figure 4. Left: short English questions. Right: finding the English original of a complaint.*
</div>

### 6.4 Recurring problems

With 40 groups, words give a higher NMI ({{problems/comparison/2/nmi:.3f}} against {{problems/comparison/3/nmi:.3f}} for vectors; random {{problems/nmi_of_random_groups:.3f}}) and a better stability ({{problems/comparison/2/stability:.2f}} against {{problems/comparison/3/stability:.2f}}). This is a negative result for our representation in English. The reason to keep vectors is the second language: a complaint cut to 80 words and translated joins the problem of its full English original {{problems/short_text_joins_the_problem_of_the_original/french/E5 vectors:.0%}} of the time with vectors and {{problems/short_text_joins_the_problem_of_the_original/french/TF-IDF + SVD:.0%}} with words (in English: {{problems/short_text_joins_the_problem_of_the_original/english/E5 vectors:.0%}} and {{problems/short_text_joins_the_problem_of_the_original/english/TF-IDF + SVD:.0%}}). Reading the groups also shows that a few of them gather a style of writing (legal letters, short angry messages) rather than a subject.

### 6.5 Alerts and causes (Q4)

False alerts are counted after shuffling the dates, so that no real event exists. Detection adds artificial incidents of a known size to real data ({{alerts/trials_per_size}} trials per size).

| | False alerts per week | +25% | +50% | +100% | +200% |
|---|---|---|---|---|---|
| "+50% in a week" | {{alerts/false_alerts_per_week/+50 % vs last week:.2f}} | {{alerts/detection_rate/+50 % vs last week/+25%:.0%}} | {{alerts/detection_rate/+50 % vs last week/+50%:.0%}} | {{alerts/detection_rate/+50 % vs last week/+100%:.0%}} | {{alerts/detection_rate/+50 % vs last week/+200%:.0%}} |
| Ours | {{alerts/false_alerts_per_week/ours (z-score on shares):.2f}} | {{alerts/detection_rate/ours (z-score on shares)/+25%:.0%}} | {{alerts/detection_rate/ours (z-score on shares)/+50%:.0%}} | {{alerts/detection_rate/ours (z-score on shares)/+100%:.0%}} | {{alerts/detection_rate/ours (z-score on shares)/+200%:.0%}} |

*Table 7. Alerts on problems.*

Large incidents are found with few false alerts; small ones (+25%) are missed. For companies the rate is {{alerts/false_company_alerts_per_week:.2f}} false alert per week, because many more series are watched. The company behind an artificial incident is ranked first in {{alerts/cause_found_first/ours (over-represented):.0%}} of {{alerts/cause_found_first/trials}} trials, against {{alerts/cause_found_first/most frequent company:.0%}} for the most frequent company. In the real data, the strongest alert concerns TClub Inc: 32 complaints in the week of 22 February for about 2 expected, mostly about money not available when promised.

### 6.6 Text checks and urgency

Invented personal data inserted in {{text_checks/privacy/texts:,}} complaints is hidden in {{text_checks/privacy/hidden/EMAIL:.1%}} (e-mail), {{text_checks/privacy/hidden/PHONE:.1%}} (phone), {{text_checks/privacy/hidden/CARD:.1%}} (card), {{text_checks/privacy/hidden/IBAN:.1%}} (IBAN) and {{text_checks/privacy/hidden/SSN:.1%}} (social security number) of cases. The language is right for {{text_checks/language/5 words:.1%}} of 5-word texts. The company named in the text is found in {{text_checks/names/company_found:.0%}} of {{text_checks/names/texts}} complaints.

Urgency has no human reference, so we do not give an accuracy. As a consistency check, the signal "fraud or theft" appears in {{text_checks/urgency/signals_vs_issue/Fraud or theft/flagged_among_them:.0%}} of the complaints whose issue is a fraud and {{text_checks/urgency/signals_vs_issue/Fraud or theft/flagged_among_the_others:.0%}} of the others; "losing home or car" in {{text_checks/urgency/signals_vs_issue/Risk of losing home or car/flagged_among_them:.0%}} and {{text_checks/urgency/signals_vs_issue/Risk of losing home or car/flagged_among_the_others:.0%}}; "legal action" in {{text_checks/urgency/signals_vs_issue/Legal action/flagged_among_them:.0%}} and {{text_checks/urgency/signals_vs_issue/Legal action/flagged_among_the_others:.0%}}. Finally, a sentiment model marks {{text_checks/sentiment/negative:.0%}} of {{text_checks/sentiment/texts}} complaints as negative. This is why sentiment, planned in the proposal, is not shown: it does not help to sort complaints.

## 7. Error analysis and limitations

The English model makes {{category/errors:,}} errors on the test. The most frequent confusion is between *bank account* and *money transfer* ({{category/most_common_errors/0/n}} + {{category/most_common_errors/1/n}} errors). We read 50 random errors.

| Category | Count | Example (shortened) | Plausible cause |
|---|---|---|---|
| Two products in the same story | 23 | "I sent $380.00 to a chime account… found it to be a scam": bank account, predicted money transfer | task: one label only |
| The text does not say the product | 15 | "Account closed over 6 years ago. Wanting to know why": money transfer, predicted bank account | data: missing information |
| Surprising choice of the consumer | 8 | accounts opened in the consumer's name at a card company: debt collection, predicted credit card | data: label |
| Clear text, wrong answer | 4 | extra $5,000 on a loan for a car: vehicle loan, predicted personal loan | model |

*Table 8. Reading of 50 errors. First sorting made with the AI assistant, to be confirmed by the team.*

About three quarters of these errors come from the first two categories, where even a human would hesitate. More than one label per complaint would help more than a bigger model.

<div class="fig" markdown="1">
<img src="figures/details.png">

*Figure 5. Left: F1 of each product. Right: artificial incidents found.*
</div>

The weakest products are the rare ones: *debt management* ({{category/per_category_f1/B1/Debt management:.2f}}), *prepaid card* ({{category/per_category_f1/B1/Prepaid card:.2f}}) and *credit report* ({{category/per_category_f1/B1/Credit report:.2f}}).

**Limitations.** (1) French results use clean machine translations, not real customers. (2) Very short French questions are weak (Table 6). (3) Urgency is not validated by humans; a sheet of 100 complaints is ready for a double annotation. (4) Labels are the consumers' own choices. (5) Problems are not very stable: another random start moves some complaints. (6) Causes are associations. (7) Two months of American data; another country or year would need new training. (8) The replayed weeks inside the training part may contain near-copies, so Table 2 can be slightly optimistic; the test does not have this problem.

## 8. Ethical considerations

**Personal data.** The source is already anonymised by the agency. New texts are processed locally, masked before storage, and never sent to a service. Masking is not perfect, so the database must still be protected. **Bias.** People who write well and use legal words may receive a higher urgency than people with the same problem who write badly. The reasons are always visible, and the score must order the work, never refuse it. **Misuse.** The number of complaints does not measure the quality of a company, because large companies have more customers; the interface says so. **Licences.** The CFPB data is published for free use; multilingual-e5-small is under the MIT licence; other models are used unmodified under the terms of their authors.

## 9. Reproducibility

Versions are fixed in `uv.lock`, the seed is 42, and the translation model is fixed to one revision. Nine numbered scripts rebuild everything in about 25 minutes without a graphics card, and each writes its numbers in `results/`. The numbers of this report are read from these files when the document is built. A second run of the product experiment gave identical test scores and choices; validation scores moved by at most 0.0014, because of rounding in parallel computation. 54 automatic tests cover the pipeline and the application.

## 10. Conclusion and future improvements

A simple model on words is enough to find the product in English (Q1). A multilingual encoder makes French possible without French training data (Q2) and improves search, a little within English and strongly between languages (Q3). A Poisson test on shares detects large incidents with few false alerts (Q4). The most useful lessons were not about models: removing copies, splitting by date, reading the texts, and treating a failed test as information.

Next steps, by order of value: human annotation of urgency by two people with an agreement score; real French and Tunisian complaints; several products per complaint; fine-tuning of the encoder on a graphics card; a combination of words and meaning for short questions.

## Contribution statement

*To be completed truthfully by the team before submission.*

| Member | Contributions |
|---|---|
| Mohamed Aziz Mansour | |
| Rimel Zouari | |

## AI-use disclosure

| Tool | Purpose | Extent |
|---|---|---|
| Claude Code (Anthropic) | Code of the pipeline, experiments, interface and tests; first drafts of the documents; first sorting of the 50 errors | Major. The team chose the subject, gave the requirements and the design feedback, and is responsible for checking and understanding every part. |

No result was produced by a generative model: every number comes from the scripts, and the references were checked online. The system itself contains no generative model.

## References

1. Correa and Correa. Neural Text Classification for Digital Transformation in the Financial Regulatory Domain. *IEEE ANDESCON*, 2022.
2. A. Vaswani et al. Attention Is All You Need. *NeurIPS*, 2017.
3. N. Reimers and I. Gurevych. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. *EMNLP-IJCNLP*, pp. 3982–3992, 2019.
4. L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, F. Wei. Multilingual E5 Text Embeddings: A Technical Report. arXiv:2402.05672, 2024.
5. Zhou, Dai, Cao, Zhang, Xu. Length-Induced Embedding Collapse in PLM-based Models. arXiv:2410.24200, 2024 (accepted at ACL 2025).
6. S. Robertson and H. Zaragoza. The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval*, 3(4):333–389, 2009.
7. M. Grootendorst. BERTopic: Neural topic modeling with a class-based TF-IDF procedure. arXiv:2203.05794, 2022.
8. Y. Benjamini and Y. Hochberg. Controlling the False Discovery Rate. *Journal of the Royal Statistical Society B*, 57(1):289–300, 1995.
9. Consumer Financial Protection Bureau. Consumer Complaint Database. consumerfinance.gov/data-research/consumer-complaints
10. J. Tiedemann and S. Thottingal. OPUS-MT: Building open translation services for the World. *EAMT*, pp. 479–480, 2020.
11. Davlan. distilbert-base-multilingual-cased-ner-hrl. Model page, Hugging Face.
