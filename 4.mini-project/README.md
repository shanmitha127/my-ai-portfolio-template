# Weather Report & Farm Advisory

A Streamlit app that summarises historical daily weather data and writes simple day-wise farm advisories (irrigation, spraying, outdoor work), with translation into regional languages. Built for T.I.M.E. Generative AI Mini-Project AI-49.

**Live app:**https://weather-farm-advisory-uc6qtfmm6ujm6igytumbze.streamlit.app/

> The app uses **historical data only**. It is not an official forecast and never predicts future weather.

## 1. Problem and dataset source

Farmers and outdoor workers need a quick, readable summary of recent weather and simple guidance for each day. This app lets a user upload a daily weather CSV, choose a location and date range, and get a weekly summary, flagged days, charts and day-wise advisories.

**Dataset:** `data/weather_daily.csv` is **synthetic** data created with `generate_weather_data.py`. It has 235 rows for 4 Tamil Nadu towns (Chennai, Coimbatore, Madurai, Thanjavur), 1 April to 30 May 2025. It includes a few deliberate heavy-rain days, heat days, boundary values (exactly 64.5 mm and 40.0 °C) and missing dates for testing.

Columns: `date, location, temp_max_c, temp_min_c, rain_mm, humidity_pct, wind_kmph`.

## 2. AI workflow and prompts

1. **Upload and validate (pandas):** required columns, empty file and bad file checks.
2. **Compute with pandas only:** location and date filters, weekly summaries, flags for heavy rain (> 64.5 mm) and heat (> 40 °C), missing days.
3. **Weekly summary (Groq):** only the small weekly table is sent to the model. Prompt: `prompts/weekly_summary.txt`.
4. **Day-wise advisories (Groq):** only the selected days and needed columns are sent (maximum 31 days). The model returns JSON. Prompt: `prompts/advisory.txt`.
5. **Date check in code:** every advisory date must exist in the selected range. Unknown or duplicate dates are removed and the user is warned.
6. **Translation (Groq):** advisories are translated into Tamil, Hindi, Telugu, Kannada or Malayalam. Prompt: `prompts/translate.txt`. The date and row-count check is applied again.

All counts, totals, averages and filters are calculated with pandas, never by the AI. The whole CSV is never sent to the model.

## 3. Model

`openai/gpt-oss-120b` through the Groq API.

## 4. Test results

Full details are in [test-log.md](test-log.md).

Edge cases tested: a date range with missing readings (Coimbatore 21-23 April) and an extreme value (300 mm rain).

## 5. Improvement and re-test

**Change:** In `prompts/weekly_summary.txt`, the rule to mention only weeks with flags was replaced by "mention every week in the table, one short sentence per week".

**Reason:** The first Chennai summary covered only 5 of 9 weeks.

**Result:** The re-test covered all 9 weeks and the numbers still matched the table. The summary is now longer and more repetitive. See the "Prompt improvement" section of [test-log.md](test-log.md).

## 6. Responsible AI checks

- Labelled as historical data, not an official forecast (in the app and in the weekly summary).
- Advisories may only refer to dates in the uploaded data. Each advisory date is checked in code.
- Spraying advice never names specific chemicals or products.
- No real personal or confidential data is used. The dataset is synthetic.
- API errors, empty results and invalid AI output show clear messages in the app.
- The API key is read from `st.secrets` or `.env` and is never committed. `.env.example` has only a placeholder.

## Run locally

    pip install -r requirements.txt
    copy .env.example .env      (then put your own key in .env)
    streamlit run app.py
