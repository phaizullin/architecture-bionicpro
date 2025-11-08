-- Create reports data mart table
CREATE TABLE IF NOT EXISTS reports_datamart (
    user_id UUID,
    report_date Date,
    total_active_hours Float64,
    avg_battery_level Float64,
    usage_efficiency Float64,
    maintenance_score Float64,
    crm_data_json String,
    updated_at DateTime DEFAULT now()
) ENGINE = MergeTree()
ORDER BY (user_id, report_date);
