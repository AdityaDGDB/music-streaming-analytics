# Cadence · Music Streaming Analytics (Power BI)

An end-to-end Power BI Desktop project analysing listening activity for a music streaming service, **Cadence**. It loads two CSV sources (about 200k play events and 1.2k tracks), transforms them in Power Query, models them as a star schema with 50+ DAX measures, and presents a four-page report in a clean, minimal style.

![Overview page](docs/01-overview.jpg)

The project is saved in the **Power BI Project (`.pbip`) format**, so the model (TMDL), the Power Query code and every visual are plain text files that work with Git.

**Companion app:** [Ask Cadence](https://github.com/AdityaDGDB/ask-cadence) lets you ask questions about the same data in plain English. Gemini writes the SQL, then charts and explains the result.

---

## Project structure

```
music-streaming-analytics/
├── data/
│   ├── tracks.csv                # track catalogue (dimension)
│   └── streams.csv               # play events, 2024-2025 (fact)
├── scripts/
│   └── generate_data.py          # builds the dataset (Python, standard library only)
├── docs/                         # report screenshots
├── CadenceMusic.pbip             # ← open this in Power BI Desktop
├── CadenceMusic.SemanticModel/   # tables, Power Query (M), DAX, relationships in TMDL
└── CadenceMusic.Report/          # pages, visuals and the custom theme (PBIR JSON)
```

## How to open

1. Install **Power BI Desktop** (free, from the Microsoft Store or microsoft.com).
2. Clone this repository.
3. Double-click **`CadenceMusic.pbip`**.
   *If Desktop says the format isn't supported, turn on* File → Options → Preview features → **Power BI Project (.pbip) save option** *and* **Store reports using enhanced metadata format (PBIR)**, *then restart.*
4. Go to **Transform data → Edit parameters** and set `DataFolder` to the full path of the `data\` folder, ending with a backslash, for example `C:\repos\music-streaming-analytics\data\`.
5. Click **Refresh**.

## Dataset

| File | Rows | Columns |
|---|---|---|
| `tracks.csv` | 1,200 | `track_id, track_name, artist, album, genre, label, release_date, duration_sec, explicit, bpm, energy` |
| `streams.csv` | ~200,000 | `stream_id, played_at, user_id, track_id, country_code, device, plan, source, seconds_played, skipped` |

The dataset is simulated with `scripts/generate_data.py` (`python scripts/generate_data.py`).

## Data model

![Data model in Power BI](docs/05-data-model.jpg)

```mermaid
erDiagram
    Date ||--o{ Streams : "Date → StreamDate"
    Tracks ||--o{ Streams : "TrackID"
    Tracks {
        string TrackID PK
        string Artist
        string Genre
        int DurationSec
    }
    Streams {
        int StreamID
        datetime PlayedAt
        date StreamDate FK
        string TrackID FK
        string Country
        string Device
        string Plan
        bool Skipped
    }
    Date {
        date Date PK
        int Year
        string Month
    }
```

* **Streams**: fact table, one row per play. All 53 measures live here, sorted into display folders.
* **Tracks**: dimension table with three calculated columns.
* **Date**: a calculated DAX table, marked as the date table. Auto date/time is turned off.

## Techniques used

### Power Query (M)
| Step | Functions |
|---|---|
| Parameterised source | `Csv.Document`, `File.Contents`, a `DataFolder` text parameter |
| Text standardisation | `Table.TransformColumns` with `Text.Trim`, `Text.Proper`, `Text.Upper`, `Text.Replace`, `Table.ReplaceValue` |
| Locale-independent types | `Table.TransformColumnTypes(…, "en-US")` |
| Row filtering | `Table.Distinct`, `Table.SelectRows` |
| Derived columns | `DateTime.Date`, `Time.Hour`, `if … else if` day-part buckets, `List.PositionOf` sort key |
| Lookup | a country-code record with `Record.FieldOrDefault` |
| Shaping | `Table.RemoveColumns`, `Table.RenameColumns`, `Table.PromoteHeaders` |

### DAX
| Area | Measures and columns | Functions |
|---|---|---|
| Core | Total Streams, Listening Hours, Active Listeners, Streams per Listener, Avg Minutes per Stream, Countries | `COUNTROWS`, `SUM`, `DISTINCTCOUNT`, `DIVIDE`, `AVERAGEX` |
| Engagement | Skip Rate, Completion Rate, Premium Share, Est. Royalties, Royalties per 1K Streams | `CALCULATE`, `KEEPFILTERS`, `RELATED`, `MIN`, `SUMX`, `SWITCH` |
| Time intelligence | Streams LY, Streams YoY %, Latest YoY (streams, hours, listeners), Streams MoM %, Streams YTD, Rolling 3M, Cumulative Streams, Avg Daily Streams | `SAMEPERIODLASTYEAR`, `DATEADD`, `TOTALYTD`, `DATESINPERIOD`, `FILTER` + `ALL`, `VAR`/`RETURN` |
| Ranking | Artist Rank, Top 10 Artist Streams, Top Artist, Top 3 Genres, Peak Hour, Tracks Streamed, Artists Streamed, Share of Streams | `RANKX`, `ALLSELECTED`, `HASONEVALUE`, `TOPN`, `MAXX`, `CONCATENATEX`, `SUMMARIZE` |
| Labels and conditional formatting | KPI subtitles (▲/▼ YoY text), YoY colour measures, dynamic chart titles | `SELECTEDVALUE`, `FORMAT`, `SWITCH(TRUE())`, `LOWER`, `INT`, `MOD` |
| Calculated columns | Duration Band, Catalog Era, Lifetime Streams | `SWITCH(TRUE())`, `DATEDIFF`, `RELATEDTABLE` |
| Calculated table | Date | `CALENDAR`, `ADDCOLUMNS`, `YEAR`, `QUARTER`, `WEEKDAY`, `FORMAT` |

## Report

The design is minimal: a light grey canvas, white tiles with rounded corners and no shadows, one indigo accent and Segoe UI throughout. The custom theme is in `CadenceMusic.Report/StaticResources/RegisteredResources/CadenceMinimal.json`.

Every page has the same layout:
* a header with a page navigator
* four slicers (Year, Genre, Country, Plan), synced across all pages
* four KPI tiles. Each tile's subtitle is a measure, and the YoY subtitles turn green or red through conditional formatting.
* charts with dynamic titles and subtitles

| Page | What it shows |
|---|---|
| **1. Overview** | Totals with YoY, monthly streams against last year, top 10 artists, genres, plan mix |
| **2. Listening Behaviour** | Skip and completion rates, streams by hour, skip rate by source, day of week, time of day, devices |
| **3. Artists & Tracks** | Catalogue reach, artist bubble chart (reach vs. skip rate), genre treemap, most streamed tracks |
| **4. Markets & Growth** | Countries, cumulative growth, Free vs. Premium share by quarter, country × year matrix |

![Listening Behaviour](docs/02-listening-behaviour.jpg)
![Artists & Tracks](docs/03-artists-tracks.jpg)
![Markets & Growth](docs/04-markets-growth.jpg)

## Key insights
* Streams grew **24.8%** from 2024 to 2025, with a clear December peak.
* Listening builds through the day and peaks around **19:00**. Evening is the biggest time of day.
* **Radio (41%)** and **recommendations (33%)** have the highest skip rates. Search and album plays are skipped least.
* The **top 10 artists take 39%** of all streams.
* The **United States** is the largest market, followed by India and Brazil. Premium listeners are a steady ~44% share.

## From insight to product bet

A dashboard is only useful if it changes what the team builds. Here is what I'd take to a planning meeting:

| Insight | Product bet | How I'd test it | Metric that decides |
|---|---|---|---|
| Radio (41%) and recommendations (33%) are skipped most | Use skip signals in the first 30 seconds to re-rank the rest of a radio session | A/B test on radio sessions | Skip rate, listening minutes per session |
| Listening peaks around 19:00 | Send new-release and playlist pushes in the early evening, not the morning | Randomise send time | Push open rate, streams in the next hour |
| Top 10 artists take 39% of streams | A "new for you" shelf for long-tail artists similar to what you already play | A/B test on home screen | Share of streams outside the top 100, retention |
| Premium share is flat at ~44% | Trigger the upgrade prompt at moments of friction (ads, offline) rather than on a timer | Holdout group | Free → Premium conversion |

What users *say* about the same app is in [Review Radar](https://github.com/AdityaDGDB/review-radar).
