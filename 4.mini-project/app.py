import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import os
from pathlib import Path
import json
from dotenv import load_dotenv
from groq import Groq

REQUIRED_COLUMNS = [
    "date", "location", "temp_max_c", "temp_min_c",
    "rain_mm", "humidity_pct", "wind_kmph",
]
NUMERIC_COLUMNS = [
    "temp_max_c", "temp_min_c", "rain_mm", "humidity_pct", "wind_kmph",
]
load_dotenv()

MODEL = "openai/gpt-oss-120b"
PROMPT_DIR = Path(__file__).parent / "prompts"


def get_api_key():
    """Read the key from Streamlit secrets (deployed) or .env (local)."""
    try:
        key = st.secrets["GROQ_API_KEY"]
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


def load_prompt(filename):
    return (PROMPT_DIR / filename).read_text(encoding="utf-8")


def ask_groq(prompt, temperature=0.3):
    """Returns (text, error_message). Exactly one of them is None."""
    key = get_api_key()
    if not key:
        return None, "GROQ_API_KEY not found. Add it to .env or Streamlit secrets."
    try:
        client = Groq(api_key=key)
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
        )
        text = (response.choices[0].message.content or "").strip()
        if not text:
            return None, "The AI returned an empty response. Please try again."
        return text, None
    except Exception as e:
        return None, f"Groq API error: {e}"

def parse_advisories(text, valid_dates):
    """Check the AI's JSON. Returns (rows, dropped_count, error_message)."""
    first, last = text.find("["), text.rfind("]")
    if first == -1 or last == -1:
        return None, 0, "The AI did not return a list of advisories. Please try again."
    try:
        items = json.loads(text[first:last + 1])
    except json.JSONDecodeError:
        return None, 0, "The AI returned invalid JSON. Please try again."

    rows, dropped, seen = [], 0, set()
    for item in items:
        if not isinstance(item, dict):
            dropped += 1
            continue
        d = str(item.get("date", "")).strip()
        if d not in valid_dates or d in seen:   # the critical date check
            dropped += 1
            continue
        seen.add(d)
        rows.append({
            "date": d,
            "irrigation": str(item.get("irrigation", "")),
            "spraying": str(item.get("spraying", "")),
            "outdoor_work": str(item.get("outdoor_work", "")),
        })
    if not rows:
        return None, dropped, "No valid advisories were returned. Please try again."
    return rows, dropped, None   
    
st.set_page_config(page_title="Weather Report & Farm Advisory", layout="wide")
st.title("Weather Report & Farm Advisory")
st.caption("Based on historical data you upload. Not an official forecast.")


def load_data(uploaded_file):
    """Read and validate the CSV. Returns (dataframe, error_message)."""
    try:
        df = pd.read_csv(uploaded_file)
    except pd.errors.EmptyDataError:
        return None, "The file is empty. Please upload a CSV with data."
    except Exception:
        return None, "Could not read this file as a CSV."

    if df.empty:
        return None, "The file has column headers but no rows."

    df.columns = df.columns.str.strip().str.lower()
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return None, "Missing required columns: " + ", ".join(missing)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["date"])
    if df.empty:
        return None, "No valid dates found in the 'date' column."

    return df, None


uploaded = st.file_uploader("Upload weather_daily.csv", type="csv")

if uploaded is None:
    st.info("Upload a CSV file to begin.")
    st.stop()

df, error = load_data(uploaded)
if error:
    st.error(error)
    st.stop()

st.success(f"Loaded {len(df)} rows for {df['location'].nunique()} location(s).")
st.subheader("Data preview")
st.dataframe(df)
# ---------- Location and date range ----------
st.sidebar.header("Select data")
location = st.sidebar.selectbox("Location", sorted(df["location"].dropna().unique()))

loc_df = df[df["location"] == location]
min_date = loc_df["date"].min().date()
max_date = loc_df["date"].max().date()

date_range = st.sidebar.date_input(
    "Date range", value=(min_date, max_date),
    min_value=min_date, max_value=max_date,
)
if len(date_range) != 2:
    st.warning("Please pick both a start date and an end date.")
    st.stop()
start, end = date_range

sel = loc_df[(loc_df["date"].dt.date >= start) & (loc_df["date"].dt.date <= end)]
sel = sel.sort_values("date").copy()
if sel.empty:
    st.warning("No readings for this location and date range.")
    st.stop()

# ---------- Flags (pandas) ----------
sel["heavy_rain"] = sel["rain_mm"] > 64.5
sel["heat"] = sel["temp_max_c"] > 40

# ---------- Missing days ----------
all_days = pd.date_range(start, end)
missing_days = all_days.difference(sel["date"])
if len(missing_days) > 0:
    st.warning(f"{len(missing_days)} day(s) have no readings in this range: "
               + ", ".join(d.strftime("%d %b") for d in missing_days))

# ---------- Weekly summary (pandas) ----------
weekly = (
    sel.set_index("date")
    .resample("W")
    .agg(
        days_with_data=("temp_max_c", "count"),
        avg_max_temp_c=("temp_max_c", "mean"),
        avg_min_temp_c=("temp_min_c", "mean"),
        total_rain_mm=("rain_mm", "sum"),
        heavy_rain_days=("heavy_rain", "sum"),
        heat_days=("heat", "sum"),
    )
    .round(1)
    .reset_index()
    .rename(columns={"date": "week_ending"})
)

st.subheader(f"{location}: {start} to {end}")
c1, c2, c3 = st.columns(3)
c1.metric("Days with data", len(sel))
c2.metric("Heavy-rain days (>64.5 mm)", int(sel["heavy_rain"].sum()))
c3.metric("Heat days (>40 °C)", int(sel["heat"].sum()))

st.subheader("Weekly summary")
st.dataframe(weekly)

st.subheader("Flagged days")
flagged = sel[sel["heavy_rain"] | sel["heat"]][
    ["date", "temp_max_c", "rain_mm", "heavy_rain", "heat"]
]
if flagged.empty:
    st.info("No heavy-rain or heat days in this range.")
else:
    st.dataframe(flagged)

    # ---------- Charts ----------
st.subheader("Temperature")
fig1, ax1 = plt.subplots(figsize=(10, 4))
ax1.plot(sel["date"], sel["temp_max_c"], label="Max temp", color="tab:red")
ax1.plot(sel["date"], sel["temp_min_c"], label="Min temp", color="tab:blue")
ax1.axhline(40, color="gray", linestyle="--", linewidth=1, label="Heat threshold (40 °C)")
heat_days = sel[sel["heat"]]
ax1.scatter(heat_days["date"], heat_days["temp_max_c"], color="black",
            zorder=5, label="Heat day")
ax1.set_ylabel("°C")
ax1.legend()
fig1.autofmt_xdate()
st.pyplot(fig1)

st.subheader("Rainfall")
fig2, ax2 = plt.subplots(figsize=(10, 4))
colors = sel["heavy_rain"].map({True: "darkred", False: "steelblue"})
ax2.bar(sel["date"], sel["rain_mm"], color=colors)
ax2.axhline(64.5, color="gray", linestyle="--", linewidth=1)
ax2.set_ylabel("Rainfall (mm)")
ax2.set_title("Dark red bars = heavy rain (>64.5 mm)")
fig2.autofmt_xdate()
st.pyplot(fig2)

# ---------- AI weekly summary ----------
st.subheader("AI weekly summary")
summary_key = (location, str(start), str(end))

if st.button("Generate weekly summary"):
    weekly_for_ai = weekly.copy()
    weekly_for_ai["week_ending"] = weekly_for_ai["week_ending"].dt.strftime("%Y-%m-%d")
    prompt = load_prompt("weekly_summary.txt").format(
        location=location, start=start, end=end,
        data=weekly_for_ai.to_csv(index=False),
    )
    with st.spinner("Writing summary..."):
        text, err = ask_groq(prompt)
    if err:
        st.error(err)
    else:
        st.session_state["weekly_summary"] = (summary_key, text)

saved = st.session_state.get("weekly_summary")
if saved and saved[0] == summary_key:
    st.write(saved[1])


# ---------- AI day-wise advisories ----------
st.subheader("Day-wise advisories")
MAX_ADVISORY_DAYS = 31

if len(sel) > MAX_ADVISORY_DAYS:
    st.info(f"Please choose a range of {MAX_ADVISORY_DAYS} days or fewer "
            f"to generate advisories (currently {len(sel)}).")
elif st.button("Generate day-wise advisories"):
    ai_days = sel[["date", "temp_max_c", "rain_mm", "humidity_pct",
                   "wind_kmph", "heavy_rain", "heat"]].copy()
    ai_days["date"] = ai_days["date"].dt.strftime("%Y-%m-%d")
    valid_dates = set(ai_days["date"])

    prompt = (load_prompt("advisory.txt")
              .replace("LOCATION_HERE", location)
              .replace("START_HERE", str(start))
              .replace("END_HERE", str(end))
              .replace("DATA_HERE", ai_days.to_csv(index=False)))

    with st.spinner("Writing advisories..."):
        text, err = ask_groq(prompt, temperature=0.2)
    if err:
        st.error(err)
    else:
        rows, dropped, perr = parse_advisories(text, valid_dates)
        if perr:
            st.error(perr)
        else:
            if dropped:
                st.warning(f"{dropped} advisory item(s) were removed because their "
                           "date was not in the selected data.")
            st.session_state["advisories"] = (summary_key, rows)

saved_adv = st.session_state.get("advisories")
if saved_adv and saved_adv[0] == summary_key:
    adv_df = pd.DataFrame(saved_adv[1])
    st.dataframe(adv_df, use_container_width=True)

# ---------- Translation ----------
saved_adv = st.session_state.get("advisories")
if saved_adv and saved_adv[0] == summary_key:
    st.subheader("Regional language")
    language = st.selectbox(
        "Translate advisories into",
        ["Tamil", "Hindi", "Telugu", "Kannada", "Malayalam"],
    )

    if st.button("Translate advisories"):
        english_rows = saved_adv[1]
        english_dates = {r["date"] for r in english_rows}
        prompt = (load_prompt("translate.txt")
                  .replace("LANGUAGE_HERE", language)
                  .replace("DATA_HERE",
                           json.dumps(english_rows, ensure_ascii=False, indent=1)))
        with st.spinner(f"Translating into {language}..."):
            text, err = ask_groq(prompt, temperature=0.2)
        if err:
            st.error(err)
        else:
            rows, dropped, perr = parse_advisories(text, english_dates)
            if perr:
                st.error(perr)
            elif len(rows) != len(english_rows):
                st.error("The translation was incomplete (some days are missing). "
                         "Please try again.")
            else:
                st.session_state["translation"] = (summary_key, language, rows)

    saved_tr = st.session_state.get("translation")
    if saved_tr and saved_tr[0] == summary_key:
        st.caption(f"Translated into {saved_tr[1]}")
        st.dataframe(pd.DataFrame(saved_tr[2]), use_container_width=True)