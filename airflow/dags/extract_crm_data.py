"""
DAG для извлечения данных из CRM системы (Битрикс24)
и загрузки в staging таблицу ClickHouse
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from clickhouse_driver import Client
import logging

# Default arguments for DAG
default_args = {
    'owner': 'bionicpro',
    'depends_on_past': False,
    'start_date': datetime(2025, 11, 1),
    'email': ['admin@bionicpro.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

# Define DAG
dag = DAG(
    'extract_crm_data',
    default_args=default_args,
    description='Extract customer data from CRM to ClickHouse',
    schedule_interval='*/5 * * * *',  # Every 5 minutes
    catchup=False,
    tags=['etl', 'crm', 'extract'],
)

def extract_crm_customers(**context):
    """
    Extract customer data from CRM system
    In real implementation, this would call Bitrix24 API
    For now, we'll extract from PostgreSQL users table
    """
    logger = logging.getLogger(__name__)
    logger.info("Starting CRM data extraction")
    
    # Get execution date
    execution_date = context['execution_date']
    extraction_id = f"crm-{execution_date.strftime('%Y%m%d-%H%M%S')}"
    
    # Connect to PostgreSQL (simulating CRM)
    pg_hook = PostgresHook(postgres_conn_id='postgres_default')
    
    # Extract customer data
    query = """
    SELECT 
        u.user_id as customer_id,
        u.username,
        u.full_name,
        u.email,
        NULL as phone,  -- Would come from CRM
        u.registration_date,
        NULL as last_order_date,  -- Would come from CRM
        1 as total_orders,  -- Would come from CRM
        150000.00 as total_spent,  -- Would come from CRM
        CASE WHEN u.is_active THEN 'active' ELSE 'inactive' END as customer_status
    FROM users u
    WHERE u.updated_at >= NOW() - INTERVAL '1 day'
       OR u.created_at >= NOW() - INTERVAL '1 day'
    """
    
    customers = pg_hook.get_records(query)
    logger.info(f"Extracted {len(customers)} customers from CRM")
    
    # Save to XCom for next task
    context['task_instance'].xcom_push(
        key='customers_data',
        value=customers
    )
    context['task_instance'].xcom_push(
        key='extraction_id',
        value=extraction_id
    )
    context['task_instance'].xcom_push(
        key='record_count',
        value=len(customers)
    )
    
    return {
        'status': 'success',
        'records_extracted': len(customers),
        'extraction_id': extraction_id
    }

def transform_crm_data(**context):
    """Transform CRM data to match ClickHouse schema"""
    logger = logging.getLogger(__name__)
    logger.info("Starting CRM data transformation")
    
    # Get data from previous task
    customers = context['task_instance'].xcom_pull(
        task_ids='extract_customers',
        key='customers_data'
    )
    extraction_id = context['task_instance'].xcom_pull(
        task_ids='extract_customers',
        key='extraction_id'
    )
    
    if not customers:
        logger.warning("No customers data to transform")
        return {'status': 'no_data', 'records_transformed': 0}
    
    # Transform data (add extraction metadata, validate, etc.)
    transformed_data = []
    for customer in customers:
        transformed_data.append({
            'customer_id': str(customer[0]),
            'username': str(customer[1]),
            'full_name': str(customer[2]),
            'email': str(customer[3]),
            'phone': customer[4] if customer[4] else '',
            'registration_date': customer[5],
            'last_order_date': customer[6] if customer[6] else None,
            'total_orders': int(customer[7]),
            'total_spent': float(customer[8]),
            'customer_status': str(customer[9]),
            'extracted_at': datetime.now(),
            'extraction_id': extraction_id
        })
    
    logger.info(f"Transformed {len(transformed_data)} customer records")
    
    # Save transformed data
    context['task_instance'].xcom_push(
        key='transformed_data',
        value=transformed_data
    )
    
    return {
        'status': 'success',
        'records_transformed': len(transformed_data)
    }

def load_to_clickhouse(**context):
    """Load transformed data to ClickHouse staging table"""
    logger = logging.getLogger(__name__)
    logger.info("Starting data load to ClickHouse")
    
    # Get transformed data
    transformed_data = context['task_instance'].xcom_pull(
        task_ids='transform_data',
        key='transformed_data'
    )
    
    if not transformed_data:
        logger.warning("No data to load to ClickHouse")
        return {'status': 'no_data', 'records_loaded': 0}
    
    # Connect to ClickHouse
    try:
        client = Client(
            host='clickhouse',
            port=9000,
            user='clickhouse_user',
            password='clickhouse_password',
            database='bionicpro_olap'
        )
        
        # Prepare data for bulk insert
        insert_query = """
        INSERT INTO staging_crm_customers (
            customer_id, username, full_name, email, phone,
            registration_date, last_order_date, total_orders, total_spent,
            customer_status, extracted_at, extraction_id
        ) VALUES
        """
        
        # Insert data
        records_loaded = client.insert(
            'staging_crm_customers',
            transformed_data,
            columns=[
                'customer_id', 'username', 'full_name', 'email', 'phone',
                'registration_date', 'last_order_date', 'total_orders', 'total_spent',
                'customer_status', 'extracted_at', 'extraction_id'
            ]
        )
        
        logger.info(f"Loaded {len(transformed_data)} records to ClickHouse")
        
        # Log ETL metadata
        extraction_id = context['task_instance'].xcom_pull(
            task_ids='extract_customers',
            key='extraction_id'
        )
        
        client.insert(
            'etl_metadata',
            [{
                'run_id': extraction_id,
                'dag_id': 'extract_crm_data',
                'task_id': 'load_to_clickhouse',
                'execution_date': context['execution_date'],
                'start_time': context['ti'].start_date,
                'end_time': datetime.now(),
                'status': 'success',
                'records_processed': len(transformed_data),
                'error_message': None
            }]
        )
        
        client.disconnect()
        
        return {
            'status': 'success',
            'records_loaded': len(transformed_data)
        }
        
    except Exception as e:
        logger.error(f"Error loading data to ClickHouse: {str(e)}")
        raise

# Define tasks
extract_task = PythonOperator(
    task_id='extract_customers',
    python_callable=extract_crm_customers,
    provide_context=True,
    dag=dag,
)

transform_task = PythonOperator(
    task_id='transform_data',
    python_callable=transform_crm_data,
    provide_context=True,
    dag=dag,
)

load_task = PythonOperator(
    task_id='load_to_clickhouse',
    python_callable=load_to_clickhouse,
    provide_context=True,
    dag=dag,
)

# Set task dependencies
extract_task >> transform_task >> load_task

