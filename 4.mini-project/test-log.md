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