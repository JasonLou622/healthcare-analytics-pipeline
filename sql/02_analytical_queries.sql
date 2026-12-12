-- Query 1: Evaluate No-Show Rate by Scheduling Lead-Time Bracket
SELECT 
    CASE 
        WHEN lead_time_days = 0 THEN '00. Same Day'
        WHEN lead_time_days BETWEEN 1 AND 3 THEN '01. 1-3 Days'
        WHEN lead_time_days BETWEEN 4 AND 7 THEN '02. 4-7 Days'
        WHEN lead_time_days BETWEEN 8 AND 14 THEN '03. 8-14 Days'
        ELSE '04. 15+ Days'
    END AS lead_time_bucket,
    COUNT(*) AS total_appointments,
    SUM(no_show_flag) AS total_no_shows,
    ROUND(AVG(no_show_flag) * 100.0, 3) AS no_show_rate_pct
FROM fact_appointment
GROUP BY lead_time_bucket
ORDER BY lead_time_bucket;

-- Query 2: Evaluate Repeat Visit Attendance via Window Functions (CTE)
WITH ranked_appointments AS (
    SELECT 
        appointment_id,
        patient_id,
        appointment_day,
        no_show_flag,
        ROW_NUMBER() OVER (
            PARTITION BY patient_id 
            ORDER BY appointment_day, appointment_id
        ) AS visit_number
    FROM fact_appointment
)
SELECT 
    CASE 
        WHEN visit_number = 1 THEN '1st-time Visit'
        WHEN visit_number = 2 THEN '2nd-time Visit'
        WHEN visit_number = 3 THEN '3rd-time Visit'
        ELSE '4th+ time Visit'
    END AS visit_sequence,
    COUNT(*) AS total_appointments,
    SUM(no_show_flag) AS total_no_shows,
    ROUND(AVG(no_show_flag) * 100.0, 1) AS no_show_rate_pct
FROM ranked_appointments
GROUP BY visit_sequence
ORDER BY visit_sequence;

-- Query 3: Evaluate No-Show Rate by SMS Reminder and Lead-Time Bracket
SELECT
	CASE
		WHEN lead_time_days = 0 THEN '00. Same Day'
		WHEN lead_time_days BETWEEN 1 AND 3 THEN '01. 1-3 Days'
		WHEN lead_time_days BETWEEN 4 AND 7 THEN '02. 4-7 Days'
		WHEN lead_time_days BETWEEN 8 AND 14 THEN '03. 8-14 Days'
		ELSE '04. 15+ Days'
	END AS lead_time_bucket,
	sms_received,
	COUNT(*) AS total_appointments,
	SUM(no_show_flag) AS total_no_shows,
	ROUND(AVG(no_show_flag) * 100.0, 1) AS no_show_rate_pct
FROM fact_appointment
GROUP BY lead_time_bucket, sms_received
ORDER BY lead_time_bucket, sms_received;

-- Query 4: Compare No-Show Rate Difference Between SMS and No-SMS Groups by Lead-Time Bracket
WITH sms_rate_difference AS (
SELECT
	CASE
		WHEN lead_time_days = 0 THEN '00. Same Day'
		WHEN lead_time_days BETWEEN 1 AND 3 THEN '01. 1-3 Days'
		WHEN lead_time_days BETWEEN 4 AND 7 THEN '02. 4-7 Days'
		WHEN lead_time_days BETWEEN 8 AND 14 THEN '03. 8-14 Days'
		ELSE '04. 15+ Days'
	END AS lead_time_bucket,
	sms_received,
	AVG(no_show_flag) * 100.0 AS no_show_rate_pct
FROM fact_appointment
GROUP BY lead_time_bucket, sms_received
)
SELECT
	lead_time_bucket,
	ROUND(MAX(CASE WHEN sms_received = 0 THEN no_show_rate_pct END), 1) AS no_sms_rate_pct,
	ROUND(MAX(CASE WHEN sms_received = 1 THEN no_show_rate_pct END), 1) AS sms_received_rate_pct,
	ROUND(
		(MAX(CASE WHEN sms_received = 1 THEN no_show_rate_pct END) -
		 MAX(CASE WHEN sms_received = 0 THEN no_show_rate_pct END)), 1
	) AS rate_difference_pct
FROM sms_rate_difference
GROUP BY lead_time_bucket
ORDER BY lead_time_bucket;

-- Query 5: Calculate Overall No-Show Rate by SMS Reminder (Without Lead-Time Buckets)
SELECT
	sms_received,
    COUNT(*) AS total_appointments,
	SUM(no_show_flag) AS total_no_shows,
	ROUND(AVG(no_show_flag) * 100.0, 1) AS no_show_rate_pct
FROM fact_appointment
GROUP BY sms_received
ORDER BY sms_received;

-- Query 6: Calculate the Share of Appointments with SMS Reminders by Exact Lead-Time Bracket
SELECT
	lead_time_days,
	COUNT(*) AS total_appointments,
	ROUND(AVG(sms_received) * 100.0, 1) AS sms_received_pct
FROM fact_appointment
WHERE lead_time_days <= 7
GROUP BY lead_time_days
ORDER BY lead_time_days;