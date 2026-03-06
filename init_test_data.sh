#!/bin/bash
# ========================================
# BionicPRO Test Data Initialization Script
# ========================================

set -e

echo "🚀 Initializing BionicPRO test data..."
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# ========================================
# Step 1: Initialize PostgreSQL
# ========================================
echo -e "${BLUE}📊 Step 1: Initializing PostgreSQL database...${NC}"

docker exec -i architecture-bionicpro-postgres_db-1 psql -U bionicpro_user -d bionicpro_db < backend/init_db.sql

echo -e "${GREEN}✅ PostgreSQL initialized${NC}"
echo ""

# ========================================
# Step 2: Get user IDs from PostgreSQL
# ========================================
echo -e "${BLUE}📊 Step 2: Fetching user IDs...${NC}"

USER1_ID=$(docker exec architecture-bionicpro-postgres_db-1 psql -U bionicpro_user -d bionicpro_db -t -c "SELECT id FROM users WHERE username = 'prothetic1';" | xargs)
USER2_ID=$(docker exec architecture-bionicpro-postgres_db-1 psql -U bionicpro_user -d bionicpro_db -t -c "SELECT id FROM users WHERE username = 'prothetic2';" | xargs)
USER3_ID=$(docker exec architecture-bionicpro-postgres_db-1 psql -U bionicpro_user -d bionicpro_db -t -c "SELECT id FROM users WHERE username = 'prothetic3';" | xargs)

echo "User IDs fetched:"
echo "  prothetic1: $USER1_ID"
echo "  prothetic2: $USER2_ID"
echo "  prothetic3: $USER3_ID"
echo ""

# ========================================
# Step 3: Initialize ClickHouse
# ========================================
echo -e "${BLUE}📊 Step 3: Initializing ClickHouse OLAP database...${NC}"

# Create table
docker exec -i architecture-bionicpro-clickhouse-1 clickhouse-client \
  --user clickhouse_user \
  --password clickhouse_password \
  --database bionicpro_olap \
  --multiquery < clickhouse/init_tables.sql

echo -e "${GREEN}✅ ClickHouse tables created${NC}"
echo ""

# ========================================
# Step 4: Insert test reports
# ========================================
echo -e "${BLUE}📊 Step 4: Generating test reports...${NC}"

# Report for prothetic1
docker exec architecture-bionicpro-clickhouse-1 clickhouse-client \
  --user clickhouse_user \
  --password clickhouse_password \
  --database bionicpro_olap \
  --query "
INSERT INTO reports_datamart (
    user_id, 
    report_date, 
    total_active_hours, 
    avg_battery_level, 
    usage_efficiency, 
    maintenance_score, 
    crm_data_json
) VALUES (
    '$USER1_ID', 
    today(),
    7.5,
    81.0,
    85.5,
    90.0,
    '{\"crm_id\": \"CRM001\", \"region\": \"Russia\", \"name\": \"Prothetic One\", \"device_model\": \"BionicPRO X1\"}'
)
"

# Report for prothetic2
docker exec architecture-bionicpro-clickhouse-1 clickhouse-client \
  --user clickhouse_user \
  --password clickhouse_password \
  --database bionicpro_olap \
  --query "
INSERT INTO reports_datamart (
    user_id, 
    report_date, 
    total_active_hours, 
    avg_battery_level, 
    usage_efficiency, 
    maintenance_score, 
    crm_data_json
) VALUES (
    '$USER2_ID', 
    today(),
    8.2,
    85.0,
    88.0,
    92.5,
    '{\"crm_id\": \"CRM002\", \"region\": \"EU\", \"name\": \"Prothetic Two\", \"device_model\": \"BionicPRO X2\"}'
)
"

# Report for prothetic3
docker exec architecture-bionicpro-clickhouse-1 clickhouse-client \
  --user clickhouse_user \
  --password clickhouse_password \
  --database bionicpro_olap \
  --query "
INSERT INTO reports_datamart (
    user_id, 
    report_date, 
    total_active_hours, 
    avg_battery_level, 
    usage_efficiency, 
    maintenance_score, 
    crm_data_json
) VALUES (
    '$USER3_ID', 
    today(),
    6.8,
    78.5,
    82.0,
    87.0,
    '{\"crm_id\": \"CRM003\", \"region\": \"Asia\", \"name\": \"Prothetic Three\", \"device_model\": \"BionicPRO X1\"}'
)
"

echo -e "${GREEN}✅ Test reports generated${NC}"
echo ""

# ========================================
# Step 5: Verify data
# ========================================
echo -e "${BLUE}📊 Step 5: Verifying data...${NC}"
echo ""

echo "PostgreSQL Users:"
docker exec architecture-bionicpro-postgres_db-1 psql -U bionicpro_user -d bionicpro_db -c "
SELECT username, email, 
       (SELECT COUNT(*) FROM telemetry_data WHERE user_id = users.id) as telemetry_count
FROM users 
ORDER BY username;
"

echo ""
echo "ClickHouse Reports:"
docker exec architecture-bionicpro-clickhouse-1 clickhouse-client \
  --user clickhouse_user \
  --password clickhouse_password \
  --database bionicpro_olap \
  --query "
SELECT 
    user_id,
    report_date,
    total_active_hours,
    avg_battery_level,
    usage_efficiency,
    maintenance_score
FROM reports_datamart
ORDER BY user_id
FORMAT Pretty
"

echo ""
echo -e "${GREEN}✅✅✅ All test data initialized successfully! ✅✅✅${NC}"
echo ""
echo -e "${YELLOW}📝 Test Users (for Keycloak login):${NC}"
echo "  Username: prothetic1, Password: password"
echo "  Username: prothetic2, Password: password"
echo "  Username: prothetic3, Password: password"
echo ""
echo -e "${YELLOW}🌐 Access the application:${NC}"
echo "  Frontend:    http://localhost:3000"
echo "  Keycloak:    http://localhost:8080/admin (admin/admin)"
echo "  Reports API: http://localhost:8000/docs"
echo ""
echo -e "${YELLOW}💡 Next steps:${NC}"
echo "  1. Create users in Keycloak (see README.md)"
echo "  2. Login to http://localhost:3000"
echo "  3. Click '📊 Получить отчет' button"
echo ""

