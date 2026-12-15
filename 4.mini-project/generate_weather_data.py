"""Generate synthetic daily weather data for the AI-49 project.
Run: python generate_weather_data.py  ->  data/weather_daily.csv
Synthetic data only; not real observations."""
import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)

START = "2025-04-01"
DAYS = 60
LOCATIONS = {
    #            temp_max base, temp_min base, humidity base, rain prob
    "Chennai":    (35.5, 26.5, 72, 0.25),
    "Coimbatore": (33.0, 22.5, 62, 0.30),
    "Madurai":    (37.0, 26.0, 58, 0.22),
    "Thanjavur":  (36.0, 25.5, 66, 0.28),
}

dates = pd.date_range(START, periods=DAYS, freq="D")
rows = []
for loc, (tmax_b, tmin_b, hum_b, rain_p) in LOCATIONS.items():
    for i, d in enumerate(dates):
        season = 1.5 * np.sin(i / DAYS * np.pi)          # gentle warming trend
        tmax = tmax_b + season + rng.normal(0, 1.6)
        tmin = tmin_b + 0.5 * season + rng.normal(0, 1.0)
        rain = 0.0
        if rng.random() < rain_p:
            rain = float(rng.gamma(1.5, 9.0))            # mostly light-moderate
            tmax -= rng.uniform(1.5, 4.0)                # rainy days are cooler
        humidity = hum_b + (rain > 0) * rng.uniform(5, 15) + rng.normal(0, 4)
        wind = abs(rng.normal(14, 5)) + (rain > 20) * rng.uniform(4, 10)
        rows.append([d.date().isoformat(), loc, round(tmax, 1), round(tmin, 1),
                     round(rain, 1), int(np.clip(humidity, 25, 100)), round(wind, 1)])

df = pd.DataFrame(rows, columns=["date", "location", "temp_max_c", "temp_min_c",
                                 "rain_mm", "humidity_pct", "wind_kmph"])

# --- Inject known flagged days so the flags have something to catch ---
def setv(loc, date, **kw):
    m = (df.location == loc) & (df.date == date)
    for k, v in kw.items():
        df.loc[m, k] = v

# Heat days (> 40 C)
for dt, v in [("2025-05-08", 41.2), ("2025-05-09", 42.0), ("2025-05-10", 40.6)]:
    setv("Madurai", dt, temp_max_c=v, rain_mm=0.0, humidity_pct=38)
for dt, v in [("2025-05-12", 41.5), ("2025-05-13", 40.8)]:
    setv("Thanjavur", dt, temp_max_c=v, rain_mm=0.0, humidity_pct=42)
setv("Chennai", "2025-05-20", temp_max_c=40.4, rain_mm=0.0, humidity_pct=48)

# Heavy rain days (> 64.5 mm)
setv("Chennai", "2025-04-18", rain_mm=88.4, humidity_pct=94, wind_kmph=32.0, temp_max_c=28.5)
setv("Coimbatore", "2025-05-02", rain_mm=71.2, humidity_pct=92, wind_kmph=26.5, temp_max_c=26.9)
setv("Thanjavur", "2025-04-25", rain_mm=66.0, humidity_pct=90, wind_kmph=24.0, temp_max_c=27.8)
setv("Madurai", "2025-05-26", rain_mm=79.9, humidity_pct=93, wind_kmph=29.0, temp_max_c=27.2)

# Boundary values (exactly at the thresholds: must NOT be flagged)
setv("Coimbatore", "2025-04-10", rain_mm=64.5)
setv("Coimbatore", "2025-04-11", temp_max_c=40.0, rain_mm=0.0)

# Make sure min < max everywhere
df["temp_min_c"] = np.minimum(df["temp_min_c"], df["temp_max_c"] - 3).round(1)

# --- Missing readings: drop a few dates entirely (gaps in the series) ---
gaps = [("Coimbatore", "2025-04-21"), ("Coimbatore", "2025-04-22"), ("Coimbatore", "2025-04-23"),
        ("Madurai", "2025-05-15"), ("Madurai", "2025-05-16")]
for loc, dt in gaps:
    df = df[~((df.location == loc) & (df.date == dt))]

os.makedirs("data", exist_ok=True)
df.to_csv("data/weather_daily.csv", index=False)
print(f"Wrote {len(df)} rows -> data/weather_daily.csv")
