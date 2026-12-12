# Healthcare Operational Analytics Pipeline

An end-to-end data analytics pipeline that cleans, models and analyzes **110,521 patient appointments** to find the scheduling factors behind patient no-shows.

![Executive Dashboard](screenshots/noshow_rates_analytics_dashboard.png)

## Business Problem
Missed medical appointments leave clinic rooms idle, waste provider time and delay patient care. This project transforms raw appointment logs into a normalized relational database to answer three operational questions:
1. How strongly is scheduling lead time (days between booking and visit) associated with no-shows?
2. Do returning patients miss appointments more often than first-time patients?
3. Are SMS reminders associated with better attendance?

## Dataset Overview
* **Source:** *Medical Appointment No Shows* (Kaggle), a public anonymized dataset of outpatient appointments in Brazil.
* **Volume and Detail:** **110,527 raw records**, cleaned to **110,521 appointments** from **62,298 unique patients**. Each row is one scheduled appointment.
* **Data cleaning:** Removed 6 invalid records: 1 with a negative age and 5 where the appointment date came before the booking date. Ages were limited to 0–115. 1,168 patients have two recorded ages, always one year apart (a birthday during the data period), so age is stored per appointment rather than per patient.
* **Feature engineering:** `lead_time_days` = appointment date − booking date (time of day removed so same-day bookings equal 0). `No-show` converted to `no_show_flag` (`1` = no-show, `0` = attended).

### Data Dictionary (original column names)
| Column | Description |
|---|---|
| `PatientId` | Patient identifier. |
| `AppointmentID` | Appointment identifier. |
| `ScheduledDay` | Date and time the appointment was booked. |
| `AppointmentDay` | Date of the appointment itself. |
| `Gender`, `Age` | Patient demographics. |
| `Neighbourhood` | Location of the clinic (81 neighbourhoods). |
| `Scholarship` | `1` if the patient's family is enrolled in [Bolsa Família](https://en.wikipedia.org/wiki/Bolsa_Fam%C3%ADlia), a Brazilian welfare program for low-income families. "Scholarship" is a literal translation of the Portuguese word *bolsa*. |
| `Hipertension`, `Diabetes`, `Alcoholism` | `1` if the patient has the condition (original spellings kept). |
| `Handcap` | Number of disabilities, from `0` to `4`. |
| `SMS_received` | `1` if the patient received one or more SMS reminders. |
| `No-show` | `Yes` = the patient did not attend; `No` = the patient attended. |

Columns were renamed to `snake_case` and misspellings corrected during cleaning (for example, `Hipertension` → `hypertension`, `Handcap` → `handicap`).

## Key Findings
| Lead time | Appointments | No-show rate |
|---|---:|---:|
| Same day | 38,562 | **4.6%** |
| 1–3 days | 14,675 | 22.9% |
| 4–7 days | 17,510 | 25.2% |
| 8–14 days | 12,025 | 30.5% |
| 15+ days | 27,749 | **32.7%** |

* **Lead time has the strongest association with no-shows.** Same-day appointments have a **4.6%** no-show rate, while bookings made 15+ days ahead reach **32.7%**, about **7.0 times** higher. The overall rate is **20.2%**.
* **Visit history alone does not explain no-shows.** Using a `ROW_NUMBER()` window function to order each patient's appointments, no-show rates stay flat at about 19.5% to 21.4% from the 1st visit to the 4th+ visit.
* **SMS reminders are linked to lower no-shows once lead time is accounted for.** Overall, patients who received an SMS look *worse* (27.6% vs. 16.7%), because reminders were sent mostly for long-lead bookings (3+ days), which already have high no-show rates. Within every lead-time group, though, SMS recipients missed less often, for example **30.0% vs. 37.1%** for bookings 15+ days out. This is an example of Simpson's paradox.

| Lead time | No SMS | SMS received |
|---|---:|---:|
| 1–3 days | 23.0% | 21.3% |
| 4–7 days | 27.1% | 24.0% |
| 8–14 days | 33.8% | 28.1% |
| 15+ days | 37.1% | 30.0% |

*Same-day appointments received no SMS, so they are left out of this comparison.*

## Recommendations
* **Prioritize SMS reminders for bookings made more than 14 days ahead**, where no-shows are highest and SMS recipients show the largest gap (about 7 points) and test this with a pilot. 
* **Apply targeted overbooking buffers to long-lead slots** to reduce idle clinic time.
* **Offer more same-day and short-notice appointments** where clinic capacity allows.

## Limitations
* The findings show **associations, not causes**. Patients with long lead times may differ in other ways (for example, appointment type or health condition) that the data does not capture.
* SMS reminders were not randomly assigned, so the SMS comparison suggests a benefit but does not prove one. A controlled pilot would confirm it.
* Appointment dates cover only about six weeks (April 29 – June 8, 2016) in public clinics in Vitória, Brazil, so results may not apply to other periods or health systems.
* "1st visit" means the patient's first appointment *within this dataset*, not necessarily their first visit ever.

## Architecture & Tech Stack
* **Python & pandas:** data loading, cleaning, outlier removal and feature engineering.
* **SQLite & relational modeling:** star schema with a patient dimension table (`dim_patient`, one row per patient: patient IDs and gender) and an appointment fact table (`fact_appointment`, one row per appointment, including age at the time of the visit), linked by primary and foreign keys.
* **SQL:** `CASE WHEN` grouping, `GROUP BY` aggregation, a Common Table Expression (CTE), the `ROW_NUMBER()` window function, and the `MAX(CASE WHEN ...)` conditional aggregation.
* **Microsoft Excel:** executive dashboard showing KPIs and the lead-time trend.

## Project Structure
```text
healthcare-analytics-pipeline/
├── data/
│   ├── raw/                  # Raw source CSV (not tracked in Git)
│   └── processed/            # KPI summaries and Excel files (cleaned CSV not tracked)
│        │  
│        ├── kpi_noshow_rates_analytics.xlsx          # Created by script 04_run_sql_analytics.py
│        └── noshow_rates_analytics_dashboard.xlsx    # Dashboard made by hand.
├── screenshots/              
│        └── noshow_rates_analytics_dashboard.png     # Dashboard preview image
├── scripts/                       # Python ETL and analytics pipeline
│   ├── 01_inspect_data.py         # First look at the raw data
│   ├── 02_clean_data.py           # Cleaning and feature engineering
│   ├── 03_load_db.py              # Builds the SQLite star schema
│   └── 04_run_sql_analytics.py    # Runs the SQL analysis and exports KPIs
├── sql/                           # Standalone SQL files
│   ├── 01_create_schema.sql       # SQL tables: `dim_patient` and `fact_appointment`
│   └── 02_analytical_queries.sql
├── healthcare.db                  # SQLite database (created locally by 03_load_db.py; not tracked.)
├── requirements.txt               # Python packages: pandas, openpyxl
└── README.md
```

## How to Run
1. Download the [Medical Appointment No Shows dataset](https://www.kaggle.com/datasets/joniarroba/noshowappointments), rename the file to `appointments.csv` and save it in `data/raw/`.
2. From the **project root folder**, run the scripts in order:
   ```bash
   cd healthcare-analytics-pipeline
   pip install -r requirements.txt
   python3 scripts/01_inspect_data.py
   python3 scripts/02_clean_data.py
   python3 scripts/03_load_db.py
   python3 scripts/04_run_sql_analytics.py
   ```

## Data Reference
* **Dataset:** *Medical Appointment No Shows*, Kaggle: https://www.kaggle.com/datasets/joniarroba/noshowappointments. License: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
* **Dataset documentation** (column formats and structure): https://rkabacoff.github.io/qacr/reference/appointments.html
