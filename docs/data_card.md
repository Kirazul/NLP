# Data card

**Name.** Consumer Complaint Database, Consumer Financial Protection Bureau (CFPB), United States. Export of the complaints received from 1 January to 28 February 2026.

| | |
|---|---|
| Who and how | People complain on the CFPB website about a bank, a lender or a debt collector. They choose the product and the issue in a list and may write what happened. |
| Source | <https://www.consumerfinance.gov/data-research/consumer-complaints/> |
| Terms of use | "All complaint data we publish is freely available for anyone to use, analyze, and build on." (CFPB database page) |
| Language | English (United States). No French: see "French sets". |
| Size | 1,038,383 rows, of which 34,351 have a text; **30,610** after our cleaning |
| Fields we use | id, date, product (11 values, our category), issue (85 values), company, state, text, company response |

## From the export to our dataset (`scripts/s1_prepare_data.py`)

| Step | Complaints left | Why |
|---|---|---|
| Export | 1,038,383 | |
| Has a text | 34,351 | nothing to read otherwise |
| At least 8 words | 34,343 | too short to understand |
| Copies removed | 30,787 | the same letter, sent by many people; compared without dates, digits and punctuation |
| Near-copies of training texts removed from validation and test | 30,610 | otherwise the model is tested on texts it has almost seen (TF-IDF cosine ≥ 0.9) |

## Split, by date

| | Period | Complaints |
|---|---|---|
| Train | 1 January to 7 February | 22,539 |
| Validation | 8 to 14 February | 2,046 |
| Test | 15 to 28 February | 6,025 |

We learn from the past and are tested on the future, like a real system. A random split would put complaints of the same day, often about the same event, on both sides.

**Balance.** From 28.8% (debt collection) to 1.0% (debt management). Always answering "debt collection" is right 28.8% of the time on the whole file, so accuracy alone would mislead.

**Length.** Median 178 words, 95% under 554, maximum 4,695.

## Personal data

The CFPB removes names, contact details and account numbers before publishing and writes XXXX in their place. We replace each group of marks by one "…", then run our own masking for new complaints typed in the app. Only the masked text is stored.

## French sets (`data/french_test.csv`, `data/french_val.csv`)

500 test and 500 validation complaints (first sentences, about 80 words), translated by a machine (`Helsinki-NLP/opus-mt-en-fr`). It is **not** real French customer mail: no typing errors, no slang, American situations. It measures whether the system transfers across languages, nothing more.

## Known limits

- The CFPB says that this is "not a statistical sample of consumers' experiences": people who complain are not all customers.
- Complaints are the consumer's side of the story. They are not verified.
- Large companies receive more complaints because they have more customers. Our counts are not a ranking.
- The consumer chooses the product: some labels are arguable (a card debt sold to a collector is both "credit card" and "debt collection").
- Only complaints whose author agreed to publish the text are here, and only two months.
- On 14 August 2026 the CFPB announced that it stops publishing the texts. The export of 21 August 2026 contains 667,140 rows and a single text. Keep the file in `data/raw/`: it can no longer be rebuilt from a new export.
