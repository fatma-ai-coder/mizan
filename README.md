# Mizan ميزان

**An Arabic AI money assistant that reads Saudi bank SMS.**
It flags scam messages, sorts your spending, answers money questions in Saudi dialect, and estimates your zakat.

> Demo only. All bank messages and banks in this project are fake. Not financial or religious advice.
> The live demo counts anonymous usage (which features are used). It never saves what you type.

<!-- Add a screenshot here: ![Mizan](assets/screenshot.png) -->

## What it does

| Feature | What you see |
|---|---|
| 🛡️ Scam check | Paste a message and get a clear verdict, with the red flags explained |
| 📊 Spending | Every bank SMS is turned into a transaction and sorted by category |
| 💬 Ask in dialect | "كم صرفت على المطاعم هالشهر؟" and you get a calculated answer |
| 🕌 Zakat | Savings vs. nisab (85 g of gold), explained in 3 steps |
| ✅ Why trust it | The real test results, shown inside the app |

## How it works

```
Bank SMS ──► Parser (regex) ──► Transactions ──► pandas ──► Answer
                  │
                  └──► Scam rules ──► Verdict + reasons
Question ──► LLM picks the right tool ──► Python does the math
```

**The main design rule: the AI understands, the code calculates.**
The LLM (IBM watsonx, Llama 4) only reads your question and picks a tool. Every number comes from Python, so the model can't make up an amount. If the LLM is unavailable, Mizan falls back to simple keyword rules and still works.

## Results (honest)

I tested on 4 sets. The most important one is **Blind v2**: brand-new messages that were never used to fix anything.

| Test set | Messages | All 5 fields right | Amounts right | Scams caught | False alarms |
|---|---|---|---|---|---|
| Easy (same templates as the data) | 173 | 100% | 100% | 20 / 20 | 0 |
| Hard (used to find and fix bugs) | 35 | 94% | 100% | 9 / 9 | 0 |
| Blind v1 (later used for fixes) | 50 | 70% | 100% | 13 / 13 | 0 |
| **Blind v2 (never tuned on)** | **34** | **67%** | **100%** | **11 / 12** | **0** |

What I learned:
- My first easy test said 100%. Hand-written hard messages dropped it to 50%. After fixes it reached 94%.
- Blind v1 showed it missed scams with no link (a fake "bank employee" asking for your code). I fixed that, so Blind v1 is no longer blind and I made Blind v2.
- Known weakness: on Blind v2 it missed one scam with a normal-looking `.com` link and no warning words. Next step: compare links against official bank domains.
- Merchant names are the hardest field (67% on Blind v2). Amounts and dates are 100%.

Run the tests yourself:
```bash
python evaluate.py
```

## Run it locally

```bash
git clone https://github.com/fatma-ai-coder/mizan.git
cd mizan
pip install -r requirements.txt
streamlit run app.py
```

The app works without any API key (offline rules). To use the LLM, copy `.env.example` to `.env` and add your IBM watsonx keys. Never commit `.env`.

## Project structure

```
app.py              Streamlit app (UI)
evaluate.py         Runs all test sets
mizan/parser.py     Bank SMS → amount, merchant, category, date
mizan/scam.py       Scam red flags (rules, explainable)
mizan/agent.py      LLM picks the tool, Python answers
mizan/zakat.py      Zakat estimate (pure math)
mizan/metrics.py    Scoring used by the tests and the app
mizan/track.py      Anonymous usage counts (off unless a token is set)
data/               Fake SMS datasets and the scripts that make them
```

## Tech

Python · Streamlit · pandas · regex · IBM watsonx (Llama 4)

## Author

**Fatma Alamoudi**, AI Engineer (Arabic NLP), Jeddah
[LinkedIn](https://linkedin.com/in/fatma-alamoudi) · [GitHub](https://github.com/fatma-ai-coder)
