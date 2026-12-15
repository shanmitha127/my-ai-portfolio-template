# Weather Report & Farm Advisory

A Streamlit app that summarises historical daily weather data and writes simple day-wise farm advisories (irrigation, spraying, outdoor work), with translation into regional languages. Built for T.I.M.E. Generative AI Mini-Project AI-49.

**Live app:** http://localhost:8504/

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

# Test Log

Model: openai/gpt-oss-120b (Groq)

## Round 1: original prompts

| # | Test input | Expected | Result | Notes |
|---|-----------|----------|--------|-------|
| 1 | Upload weather_daily.csv | Loads 235 rows, preview shown | Pass | Showed "Loaded 235 rows for 4 location(s)" and the data table |
| 2 | Upload wrong_columns.csv (name, age) | Red error: missing required columns | Pass | Red error listing the missing required columns |
| 3 | Upload missing_rain.csv (rain_mm removed) | Error naming rain_mm | Pass | Red error: "Missing required columns: rain_mm" |
| 4 | Upload empty.csv | Error: file is empty | Pass | Red error saying the file is empty |
| 5 | Coimbatore, 10-11 April (64.5 mm and 40.0 C) | Neither day flagged | Pass | Boundary values not flagged, so > is used correctly |
| 6 | Chennai full range | 1 heavy-rain day (18 April) flagged | Pass | 18 April (88.4 mm) appeared in Flagged days and as a dark red bar |
| 7 | Coimbatore range with gap (21-23 April) | Warning lists the 3 missing days | Pass | Yellow warning listed 21, 22 and 23 April |
| 8 | test_extreme_rain.csv (300 mm) | Flagged heavy rain, no crash | Pass | 300 mm day was flagged as heavy rain and appeared in Flagged days; app did not crash. Rainfall chart scale stretched so other bars look small |
| 9 | Weekly summary, Chennai | Numbers match table, no prediction, disclaimer present |summary says 88.4mm table says 88.4mm |pass |
| 10 | Advisories, Chennai 1-30 April | One row per date, 18 April advises no spraying | Pass | Table showed one row per date |
| 11 | Wrong API key | Clean red error, no crash |pass| showed invalid api key|
| 12 | Tamil translation | Same dates and row count, natural wording | Pass | Tamil table had the same dates and row count as the English table |

## Prompt improvement

Change made: In prompts/weekly_summary.txt, replaced "Mention weeks with heavy_rain_days or heat_days above 0" with "Mention every week in the table, in order, with one short sentence per week", and replaced "Write 4 to 6 simple sentences" with "Write one short sentence per week".
Reason: In Round 1 the Chennai summary mentioned only 5 of the 9 weekly rows and skipped the other 4 without explanation.
Re-test results: Chennai full range, run twice. Run 1 covered 9 of 9 weeks, run 2 covered B of 9 weeks. Numbers matched the table in run 1 (checked every week): yes. Disclaimer sentence present: yes. No future prediction: yes.
Did it help? Yes. Coverage went from 5 of 9 weeks to 9 of 9 and all figures still matched the table. Trade-off: the summary is now longer and repetitive (for example, it repeats the number of days in almost every week).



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