import pandas as pd
import numpy as np
import os
import logging
from sqlalchemy import create_engine, text
from transformers import T5Tokenizer, T5ForConditionalGeneration
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForCausalLM

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
DATA_DIR = Path("../data")
DB_PATH = DATA_DIR / "telecom_churn.db"
CSV_PATH = DATA_DIR / "telecom_churn.csv"

# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)

def load_data():
    """Load and preprocess the dataset with proper error handling."""
    try:
        if not CSV_PATH.exists():
            raise FileNotFoundError(f"Data file not found at {CSV_PATH}")
        
        df = pd.read_csv(CSV_PATH)
        
        # Standardize column names
        column_mapping = {
            'customerID': 'CustomerId',
            'Senior_Citizen ': 'Senior_Citizen',
            'Is_Married': 'Is_Married',
            'Phone_Service': 'Phone_Service',
            'Internet_Service': 'Internet_Service',
            'Online_Security': 'Online_Security',
            'Online_Backup': 'Online_Backup',
            'Device_Protection': 'Device_Protection',
            'Tech_Support': 'Tech_Support',
            'Streaming_TV': 'Streaming_TV',
            'Streaming_Movies': 'Streaming_Movies',
            'Paperless_Billing': 'Paperless_Billing',
            'Payment_Method': 'Payment_Method',
            'Monthly_Charges': 'Monthly_Charges',
            'Total_Charges': 'Total_Charges'
        }
        df.rename(columns=column_mapping, inplace=True)
        
        # Convert Total_Charges to numeric, handle non-numeric values
        df['Total_Charges'] = pd.to_numeric(df['Total_Charges'], errors='coerce').fillna(0)
        
        return df
    except Exception as e:
        logger.error(f"Error loading data: {str(e)}")
        raise

def setup_database():
    """Setting up SQLite database with proper error handling."""
    try:
        engine = create_engine(f"sqlite:///{DB_PATH}")
        
        # Check if table exists
        with engine.connect() as connection:
            try:
                connection.execute(text("SELECT 1 FROM telecom_churn LIMIT 1"))
                logger.info("Database already exists")
            except:
                logger.info("Creating new database")
                df = load_data()
                df.to_sql("telecom_churn", engine, index=False, if_exists="replace")
        
        return engine
    except Exception as e:
        logger.error(f"Error setting up database: {str(e)}")
        raise

# Initialize database
engine = setup_database()

# Load model and tokenizer
try:
    model_name = "google/flan-t5-base" 
    tokenizer = T5Tokenizer.from_pretrained(model_name)
    model = T5ForConditionalGeneration.from_pretrained(model_name)
    logger.info("Model and tokenizer loaded successfully")
except Exception as e:
    logger.error(f"Error loading model: {str(e)}")
    raise

def sanitize_input(query):
    """Sanitize user input to prevent SQL injection."""
    # Remove any SQL comments
    query = query.split('--')[0]
    query = query.split('/*')[0]
    
    # Remove potentially dangerous characters
    dangerous_chars = [';', '--', '/*', '*/', 'xp_', 'sp_', 'exec', 'execute']
    for char in dangerous_chars:
        query = query.replace(char, '')
    
    return query.strip()

def validate_sql_query(sql_query):
    """Enhanced validation to catch common SQL errors and security issues."""
    if not sql_query:
        return False, "Invalid SQL: Empty query."
    
    sql = sql_query.lower()
    
    # Security checks
    if any(cmd in sql for cmd in ['drop', 'delete', 'update', 'insert', 'alter', 'create']):
        return False, "Invalid SQL: Query contains restricted commands."
    
    # Check for undefined aliases
    if " t1." in sql and " as t1" not in sql:
        return False, "Invalid SQL: Undefined alias 'T1'."
    
    # Ensure SELECT and FROM are present
    if "select" not in sql or "from" not in sql:
        return False, "Invalid SQL: Missing SELECT or FROM clause."
    
    # Check for proper table name
    if "telecom_churn" not in sql:
        return False, "Invalid SQL: Query must reference the telecom_churn table."
    
    # Check for invalid values
    if "customerid = 'yes'" in sql:
        return False, "Invalid SQL: Incorrect condition for CustomerId."
    
    # Check for proper SQL syntax
    if not sql.startswith("select"):
        return False, "Invalid SQL: Query must start with SELECT."
    
    # Check for proper column references
    if "count(*)" not in sql and "avg(" not in sql and "sum(" not in sql:
        if not any(col in sql for col in [
            "customerid", "gender", "senior_citizen", "is_married", "dependents",
            "tenure", "phone_service", "dual", "internet_service", "online_security",
            "online_backup", "device_protection", "tech_support", "streaming_tv",
            "streaming_movies", "contract", "paperless_billing", "payment_method",
            "monthly_charges", "total_charges", "churn"
        ]):
            return False, "Invalid SQL: Query must reference valid columns from the telecom_churn table."
    
    return True, None

def understand_query_intent(query):
    """Use the model to understand the intent of the query."""
    prompt = (
        "Classify the following query into one of these categories:\n"
        "1. COUNT - Queries about counting records\n"
        "2. AVERAGE - Queries about calculating averages\n"
        "3. DISTRIBUTION - Queries about distribution or grouping\n"
        "4. CHURN_RATE - Queries about churn rates\n"
        "5. COMPARISON - Queries comparing different groups\n"
        "6. COMBINED - Queries combining multiple aspects\n"
        "\nQuery: {}\n"
        "Category:"
    ).format(query)
    
    try:
        inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
        outputs = model.generate(
            **inputs,
            max_length=50,
            num_beams=2,
            no_repeat_ngram_size=2,
            early_stopping=True
        )
        intent = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        return intent
    except Exception as e:
        logger.error(f"Error understanding query intent: {str(e)}")
        return None

def extract_query_components(query):
    """Extract key components from the query."""
    prompt = (
        "Extract the following components from the query:\n"
        "1. Subject (what we're analyzing)\n"
        "2. Metric (what we're measuring)\n"
        "3. Condition (any filters or conditions)\n"
        "4. Grouping (how to group the results)\n"
        "\nQuery: {}\n"
        "Components:"
    ).format(query)
    
    try:
        inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
        outputs = model.generate(
            **inputs,
            max_length=200,
            num_beams=2,
            no_repeat_ngram_size=2,
            early_stopping=True
        )
        components = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        return components
    except Exception as e:
        logger.error(f"Error extracting query components: {str(e)}")
        return None

def generate_sql_from_components(intent, components):
    """Generate SQL based on the intent and components."""
    # Define SQL templates for each intent
    templates = {
        "COUNT": "SELECT COUNT(*) as count FROM telecom_churn {condition}",
        "AVERAGE": "SELECT AVG({metric}) as avg_{metric} FROM telecom_churn {condition}",
        "DISTRIBUTION": "SELECT {subject}, COUNT(*) as count FROM telecom_churn {condition} GROUP BY {subject}",
        "CHURN_RATE": "SELECT {subject}, SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as Churn_Rate FROM telecom_churn {condition} GROUP BY {subject}",
        "COMPARISON": "SELECT {subject}, {metric} FROM telecom_churn {condition} GROUP BY {subject}",
        "COMBINED": "SELECT {subject}, SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) as Churned, COUNT(*) as Total FROM telecom_churn {condition} GROUP BY {subject}"
    }
    
    # Map components to SQL parts
    sql_parts = {
        "condition": "",
        "subject": "*",
        "metric": "*"
    }
    
    # Process components and fill in the template
    if components:
        # Parse components and update sql_parts
        # This would be more sophisticated in a real implementation
        pass
    
    # Generate SQL using the template
    if intent in templates:
        return templates[intent].format(**sql_parts)
    return None

def generate_sql_from_natural_language(query, schema):
    """Generate SQL query from natural language using the model."""
    prompt = (
        f"Translate the following natural language query into SQL, and return only the SQL query without any extra text:\n"
        f"Schema: {schema}\n"
        f"Natural language query: '{query}'"
    )
    
    # Tokenize and generate
    inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
    outputs = model.generate(
        **inputs,
        max_length=200,
        num_beams=2,
        no_repeat_ngram_size=2,
        early_stopping=True
    )
    
    # Decode and clean the output
    sql_query = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
    return sql_query.replace('sql', '').replace('\n', ' ').replace('\\', '').replace('`', '').strip()

def query_database(natural_language_query):
    """Process natural language query and return SQL results with enhanced security."""
    try:
        # Sanitize input
        natural_language_query = sanitize_input(natural_language_query)
        
        # Define schema for the model
        schema = (
            "The table telecom_churn contains the following columns: "
            "CustomerId : Customer Id, "
            "Gender : Gender (Male, Female), "
            "Senior_Citizen : Whether the customer is a senior citizen (1, 0), "
            "Is_Married : Indicating if the customer is married or not, "
            "Dependents : Indicating if the customer has children or not, "
            "tenure : Number of months since the customer joined the company, "
            "Phone_Service : Indicating if the customer has phone or not, "
            "Dual : Indicating if the customer is a dual customer or not, "
            "Internet_Service : Customer's internet service provider (DSL, Fiber optic, No), "
            "Online_Security : Indicating if the customer has online security or not, "
            "Online_Backup : Indicating if the customer has online backup or not, "
            "Device_Protection : Indicating if the customer has device protection or not, "
            "Tech_Support : Indicating if the customer receives technical support or not, "
            "Streaming_TV : Whether the customer has streaming TV (Yes, No, No Internet service), "
            "Streaming_Movies : Whether the customer has streaming movies (Yes, No, No Internet service), "
            "Contract : Duration of the customer's contract (Month to month, One year, Two years), "
            "Paperless_Billing : Whether the customer has a paperless bill (Yes, No), "
            "Payment_Method : Customer's payment method (Electronic check, Postal check, Bank transfer, Credit card), "
            "Monthly_Charges : Amount charged to the customer monthly, "
            "Total_Charges : Total amount charged to the customer, "
            "Churn : Whether the customer is using or not (Yes or No)"
        )

        # Generate SQL using the model
        cleaned_sql_query = generate_sql_from_natural_language(natural_language_query, schema)
        logger.info(f"Generated SQL Query: {cleaned_sql_query}")
        
        # Validate SQL query
        is_valid, validation_error = validate_sql_query(cleaned_sql_query)
        if not is_valid:
            logger.warning(f"Invalid SQL query: {validation_error}")
            return None, validation_error
        
        # Execute query
        try:
            with engine.connect() as connection:
                result = connection.execute(text(cleaned_sql_query))
                columns = result.keys()
                rows = [dict(zip(columns, row)) for row in result.fetchall()]
                logger.info(f"Query executed successfully: {cleaned_sql_query}")
                return cleaned_sql_query, rows
        except Exception as e:
            logger.error(f"Error executing SQL: {str(e)}")
            return cleaned_sql_query, f"Error executing SQL query: {str(e)}"
            
    except Exception as e:
        logger.error(f"Unexpected error in query_database: {str(e)}")
        return None, f"An unexpected error occurred: {str(e)}"