-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create telemetry data table
CREATE TABLE IF NOT EXISTS telemetry_data (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    myo_signal_1 INT,
    myo_signal_2 INT,
    battery_level INT,
    active_hours REAL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Insert test users
INSERT INTO users (username, email, first_name, last_name)
VALUES 
    ('prothetic1', 'prothetic1@example.com', 'Prothetic', 'One'),
    ('prothetic2', 'prothetic2@example.com', 'Prothetic', 'Two'),
    ('prothetic3', 'prothetic3@example.com', 'Prothetic', 'Three')
ON CONFLICT (username) DO NOTHING;

-- Insert test telemetry data
-- For prothetic1
INSERT INTO telemetry_data (user_id, timestamp, myo_signal_1, myo_signal_2, battery_level, active_hours)
SELECT 
    u.id, 
    NOW() - INTERVAL '7 days' + (random() * INTERVAL '7 days'),
    80 + floor(random() * 40)::int,
    90 + floor(random() * 40)::int,
    70 + floor(random() * 30)::int,
    1.5 + (random() * 3.5)
FROM users u
CROSS JOIN generate_series(1, 10) g
WHERE u.username = 'prothetic1';

-- For prothetic2
INSERT INTO telemetry_data (user_id, timestamp, myo_signal_1, myo_signal_2, battery_level, active_hours)
SELECT 
    u.id, 
    NOW() - INTERVAL '7 days' + (random() * INTERVAL '7 days'),
    85 + floor(random() * 35)::int,
    95 + floor(random() * 35)::int,
    75 + floor(random() * 25)::int,
    2.0 + (random() * 3.0)
FROM users u
CROSS JOIN generate_series(1, 10) g
WHERE u.username = 'prothetic2';

-- For prothetic3
INSERT INTO telemetry_data (user_id, timestamp, myo_signal_1, myo_signal_2, battery_level, active_hours)
SELECT 
    u.id, 
    NOW() - INTERVAL '7 days' + (random() * INTERVAL '7 days'),
    75 + floor(random() * 45)::int,
    85 + floor(random() * 45)::int,
    65 + floor(random() * 35)::int,
    1.0 + (random() * 4.0)
FROM users u
CROSS JOIN generate_series(1, 10) g
WHERE u.username = 'prothetic3';

-- Verify data
SELECT
    u.username,
    u.email,
    COUNT(t.id) as telemetry_records
FROM users u
LEFT JOIN telemetry_data t ON u.id = t.user_id
GROUP BY u.username, u.email
ORDER BY u.username;
