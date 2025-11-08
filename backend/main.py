from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from clickhouse_driver import Client
from keycloak import KeycloakOpenID
import os
import logging
import json
import psycopg2
from psycopg2.extras import DictCursor

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="BionicPRO Reports API",
    description="API for retrieving prosthetic device reports",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Keycloak configuration
KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "reports-realm")
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "reports-api")
KEYCLOAK_CLIENT_SECRET = os.getenv("KEYCLOAK_CLIENT_SECRET", "oNwoLQdvJAvRcL89SydqCWCe5ry1jMgq")

# ClickHouse configuration
CLICKHOUSE_HOST = os.getenv("CLICKHOUSE_HOST", "clickhouse")
CLICKHOUSE_PORT = int(os.getenv("CLICKHOUSE_PORT", "9000"))
CLICKHOUSE_USER = os.getenv("CLICKHOUSE_USER", "clickhouse_user")
CLICKHOUSE_PASSWORD = os.getenv("CLICKHOUSE_PASSWORD", "clickhouse_password")
CLICKHOUSE_DB = os.getenv("CLICKHOUSE_DB", "bionicpro_olap")

# PostgreSQL configuration
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres_db")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_USER = os.getenv("POSTGRES_USER", "bionicpro_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "bionicpro_password")
POSTGRES_DB = os.getenv("POSTGRES_DB", "bionicpro_db")

# Initialize Keycloak client
keycloak_openid = KeycloakOpenID(
    server_url=KEYCLOAK_URL,
    client_id=KEYCLOAK_CLIENT_ID,
    realm_name=KEYCLOAK_REALM,
    client_secret_key=KEYCLOAK_CLIENT_SECRET
)

# Pydantic models (simplified)
class Report(BaseModel):
    user_id: str
    username: str
    report_date: date
    total_active_hours: float
    avg_battery_level: float
    usage_efficiency: float
    maintenance_score: float
    crm_data: Optional[Dict[str, Any]] = None
    generated_at: datetime

# Dependency: Get current user from JWT token
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    Extract and validate user from JWT token
    Returns username (user_id)
    """
    token = credentials.credentials
    logger.info(f"Attempting to validate token (first 20 chars): {token[:20]}...")
    
    try:
        # Use userinfo endpoint to validate token and get user info
        # This works for tokens issued by any client in the realm
        logger.info(f"Calling Keycloak userinfo endpoint")
        
        # Get public key for token verification
        public_key = (
            "-----BEGIN PUBLIC KEY-----\n"
            + keycloak_openid.public_key()
            + "\n-----END PUBLIC KEY-----"
        )
        
        # Decode and verify token
        options = {
            "verify_signature": True,
            "verify_aud": False,  # Don't verify audience
            "verify_exp": True,   # Verify expiration
        }
        
        token_info = keycloak_openid.decode_token(
            token,
            key=public_key,
            options=options
        )
        
        logger.info(f"Token decoded successfully. Claims: {list(token_info.keys())}")
        
        # Get username from token
        username = token_info.get('preferred_username') or token_info.get('sub')
        logger.info(f"Extracted username: {username}")
        
        if not username:
            logger.error(f"Username not found in token. Available keys: {token_info.keys()}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Username not found in token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        logger.info(f"✅ Successfully authenticated user: {username}")
        return username
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Token validation error: {type(e).__name__}: {str(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Helper function: Get ClickHouse client
def get_clickhouse_client():
    """Get ClickHouse connection"""
    return Client(
        host=CLICKHOUSE_HOST,
        port=CLICKHOUSE_PORT,
        user=CLICKHOUSE_USER,
        password=CLICKHOUSE_PASSWORD,
        database=CLICKHOUSE_DB
    )

# Helper function: Get PostgreSQL connection
def get_postgres_connection():
    """Get PostgreSQL connection"""
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        database=POSTGRES_DB
    )

# Helper function: Get user UUID from PostgreSQL
def get_user_uuid(username: str) -> Optional[str]:
    """Get user UUID from PostgreSQL by username"""
    try:
        conn = get_postgres_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        if result:
            return str(result[0])
        return None
    except Exception as e:
        logger.error(f"Error fetching user UUID: {e}")
        return None

# Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "BionicPRO Reports API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/api/v1/reports", response_model=Report)
async def get_report(
    date: Optional[str] = None,
    current_user: str = Depends(get_current_user)
):
    """
    Get report for authenticated user
    """
    try:
        # Get user UUID from PostgreSQL
        user_uuid = get_user_uuid(current_user)
        if not user_uuid:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {current_user} not found in system"
            )
        
        logger.info(f"Fetching report for user {current_user} (UUID: {user_uuid})")
        
        client = get_clickhouse_client()
        
        # Build query with simplified columns
        if date:
            query = """
            SELECT 
                user_id, report_date, total_active_hours,
                avg_battery_level, usage_efficiency, maintenance_score,
                crm_data_json, updated_at
            FROM reports_datamart
            WHERE user_id = %(user_id)s AND report_date = %(report_date)s
            """
            params = {'user_id': user_uuid, 'report_date': date}
        else:
            # Get latest report
            query = """
            SELECT 
                user_id, report_date, total_active_hours,
                avg_battery_level, usage_efficiency, maintenance_score,
                crm_data_json, updated_at
            FROM reports_datamart
            WHERE user_id = %(user_id)s
            ORDER BY report_date DESC
            LIMIT 1
            """
            params = {'user_id': user_uuid}
        
        result = client.execute(query, params)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report for user {current_user} {'on ' + date if date else ''} is not yet generated"
            )
        
        row = result[0]
        
        # Parse CRM data JSON
        crm_data = None
        if row[6]:
            try:
                crm_data = json.loads(row[6])
            except:
                crm_data = {"raw": row[6]}
        
        # Build response
        report = Report(
            user_id=str(row[0]),
            username=current_user,
            report_date=row[1],
            total_active_hours=float(row[2]),
            avg_battery_level=float(row[3]),
            usage_efficiency=float(row[4]),
            maintenance_score=float(row[5]),
            crm_data=crm_data,
            generated_at=row[7]
        )
        
        client.disconnect()
        logger.info(f"✅ Report fetched successfully for {current_user}")
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching report: {str(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@app.get("/api/v1/reports/latest", response_model=Report)
async def get_latest_report(
    current_user: str = Depends(get_current_user)
):
    """Get latest available report for user"""
    return await get_report(date=None, current_user=current_user)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

