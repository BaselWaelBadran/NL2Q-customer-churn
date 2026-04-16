import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
import ollama  # Importing Ollama directly
import logging
import requests
import sqlparse  # For SQL validation
from pathlib import Path

# Set up logging
logging.basicConfig(
	level=logging.INFO,
	format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# # Initialize model and tokenizer
# model_name = "google/flan-t5-base"
# tokenizer = T5Tokenizer.from_pretrained(model_name)
# model = T5ForConditionalGeneration.from_pretrained(model_name)

# Initialize Ollama model
# llm = Ollama(model="llama3")  # Initialize the Llama 3 model

def load_data():
	"""Load and preprocess the dataset."""
	try:
		df = pd.read_csv("../data/telecom_churn.csv")
		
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
	"""Setting up SQLite database."""
	try:
		DATA_DIR = Path("../data")
		DB_PATH = DATA_DIR / "telecom_churn.db"

		engine = create_engine("sqlite:///{DB_PATH}")
		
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

# def is_query_relevant(natural_language_query):
# 	"""Check if the query is relevant to the telecom_churn dataset."""
# 	schema = (
# 		"The table telecom_churn contains the following columns: "
# 		"CustomerId : Customer Id, "
# 		"Gender : Gender (Male , Female), "
# 		"Senior_Citizen : Whether the customer is a senior citizen (1, 0), "
# 		"Is_Married : Indicating if the customer is married or not, "
# 		"Dependents : Indicating if the customer has childeren or not, "
# 		"tenure : Number of months since the customer joined the company, "
# 		"Phone_Service : Indicating if the customer has phone or not, "
# 		"Dual: Indicating if the customer is a dual customer or not, "
# 		"Internet_Service : Customer's internet service provider (DSL, Fiber optic, No), "
# 		"Online_Security : Indicating if the customer has online security or not, "
# 		"Online_Backup : Indicating if the customer is has online backup or not, "
# 		"Device_Protection : Indicating if the customer has device protection or not, "
# 		"Tech_Support : Indicating if the customer receives technical support or not, "
# 		"Streaming_TV : Whether the customer has streaming TV (Yes, No, no Internet service), "
# 		"Streaming_Movies : Whether the customer has streaming movies (Yes, No, No Internet service), "
# 		"Contract : Duration of the customer's contract (Month to month, One year, Two years), "
# 		"Paperless_Billing : Whether the customer has a paperless bill (Yes, No), "
# 		"Payment_Method : Customer's payment method (Electronic check, Postal check, Bank transfer (automatic),Credit card (automatic)), "
# 		"Monthly_Charges : Amount charged to the customer monthly, "
# 		"Total_Charges : Total amount charged to the customer, "
# 		"Churn : Whether the customer is using or not (Yes or No) - Customers who left in the last month or quarter"
# 	)
# 	relevance_prompt = (
# 		f"Determine if the following natural language query is relevant to the telecom_churn dataset. "
# 		f"The dataset contains customer information related to telecom services, including churn, subscriptions, and billing. "
# 		f"Return 'relevant' if the query pertains to this dataset, or 'irrelevant' if it does not.\n"
# 		f"Schema: {schema}\n"
# 		f"Natural language query: {natural_language_query}\n"
# 		f"Response: "
# 	)

# 	try:
# 		response = ollama.generate(model="llama3:8b", prompt=relevance_prompt)
# 		result = response['response'].strip().lower()
# 		return result == 'relevant'
# 	except Exception as e:
# 		logger.error(f"Error checking query relevance: {str(e)}")
# 		return False

def generate_sql(natural_language_query):
	"""Generate SQL query from natural language, else return None."""
	# Check if query is relevant
	# if not is_query_relevant(natural_language_query):
	# 	return None, "Your question is not related to CustomerChurn Data/Churn Analysis!"

	schema = (
		"The table telecom_churn contains the following columns: "
		"CustomerId : Customer Id, "
		"Gender : Gender (Male , Female), "
		"Senior_Citizen : Whether the customer is a senior citizen (1, 0), "
		"Is_Married : Indicating if the customer is married or not, "
		"Dependents : Indicating if the customer has childeren or not, "
		"tenure : Number of months since the customer joined the company, "
		"Phone_Service : Indicating if the customer has phone or not, "
		"Dual: Indicating if the customer is a dual customer or not, "
		"Internet_Service : Customer's internet service provider (DSL, Fiber optic, No), "
		"Online_Security : Indicating if the customer has online security or not, "
		"Online_Backup : Indicating if the customer is has online backup or not, "
		"Device_Protection : Indicating if the customer has device protection or not, "
		"Tech_Support : Indicating if the customer receives technical support or not, "
		"Streaming_TV : Whether the customer has streaming TV (Yes, No, no Internet service) (The customer has a third-party indicates whether the provider uses the Internet service to broadcast television programs), "
		"Streaming_Movies : Whether the customer has streaming movies (Yes, No, No Internet service) (Customer has a third-party Indicates whether the customer is using the Internet service to stream movies from the provider), "
		"Contract : Duration of the customer's contract (Month to month, One year, Two years), "
		"Paperless_Billing : Whether the customer has a paperless bill (Yes, No), "
		"Payment_Method : Customer's payment method (Electronic check, Postal check, Bank transfer (automatic),Credit card (automatic)), "
		"Monthly_Charges : Amount charged to the customer monthly, "
		"Total_Charges : Total amount charged to the customer, "
		"Churn : Whether the customer is using or not (Yes or No) - Customers who left in the last month or quarter"
	)

	 # Better Irrelevant Query Handling with improved prompt
	fallback_prompt = (
		f"Is the following query related to the telecom_churn dataset, which contains customer data about telecom services, subscriptions, billing, and churn? "
		f"Respond with 'yes' if the query asks about customer demographics, services, billing, or churn behavior, and 'no' if it does not.\n"
		f"Schema: {schema}\n"
		f"Query: {natural_language_query}\n"
		f"Response: "
	)
	try:
		fallback_response = ollama.generate(model="llama3:8b", prompt=fallback_prompt)
		relevance = fallback_response['response'].strip().lower()
		logger.info(f"Relevance check response for query '{natural_language_query}': {relevance}")
		if relevance != 'yes':
			logger.warning(f"Query deemed irrelevant: {natural_language_query}")
			return None, "Your question is not related to CustomerChurn Dataset/Analysis!"
	except Exception as e:
		logger.error(f"Error checking query relevance: {str(e)}")
		return None, "Failed to determine query relevance."

	# prompt = (
	#     f"Convert the following natural language questions to SQL queries for the telecom_churn table.\n"
	#     f"Schema: {schema}\n\n"
	#     f"Natural language: How many customers churn?\n"
	#     f"SQL: SELECT COUNT(*) FROM telecom_churn WHERE Churn = 'Yes'\n\n"
	#     f"Natural language: What is the average monthly charges?\n"
	#     f"SQL: SELECT AVG(Monthly_Charges) FROM telecom_churn\n\n"
	#     f"Natural language: Which gender is more likely to churn?\n"
	#     f"SQL: SELECT Gender, COUNT(*) as count FROM telecom_churn WHERE Churn = 'Yes' GROUP BY Gender ORDER BY count DESC\n\n"
	#     f"Natural language: What is the average tenure of churned customers?\n"
	#     f"SQL: SELECT AVG(tenure) FROM telecom_churn WHERE Churn = 'Yes'\n\n"
	#     f"Natural language: {natural_language_query}\n"
	#     f"SQL:"
	# )

	# Generate SQL if query is relevant
	prompt = (
		f"Translate the following natural language query into SQL, and return only the SQL query without any extra text:\n"
		f"Schema: {schema}\n"
		f"Natural language: {natural_language_query}\n"
		# f"Instructions: Ensure percentage calculations use CAST AS FLOAT for accurate division, handle division by zero, and use exact column values from the schema.\n"
		# f"Instructions: Ensure percentage calculations cast one operand to FLOAT before division (e.g., CAST(SUM(...) AS FLOAT) / COUNT(*) * 100.0), handle division by zero, and use exact column values from the schema."
		f"Instructions: For distribution queries (e.g., 'Show me the payment method distribution'), calculate the count of each group and the percentage relative to the total number of rows in the table. Use a subquery like (SELECT COUNT(*) FROM telecom_churn) to get the total, and compute the percentage as (CAST(COUNT(*) AS FLOAT) / total * 100.0). Ensure percentage calculations cast one operand to FLOAT before division, handle division by zero, and use exact column values from the schema."
		# f"Instructions: For distribution queries (e.g., 'Show me the payment method distribution'), calculate the count of each group and the percentage relative to the total number of rows in the table. Use a subquery like (SELECT COUNT(*) FROM telecom_churn) to get the total, and compute the percentage as (CAST(COUNT(*) AS FLOAT) / total * 100.0) with the alias 'percentage'. For other queries involving counts or percentages (e.g., 'How many senior citizens have streaming TV and churned?'), use the alias 'percentage' for percentage calculations. Ensure percentage calculations cast one operand to FLOAT before division, handle division by zero, and use exact column values from the schema.\n"
		f"SQL:"
	)

	try:
		response = ollama.generate(model="llama3:8b", prompt=prompt)
		# Bonus Fix: Clean up response if model adds formatting
		sql_query = response['response'].strip()
		sql_query = sql_query.replace("```sql", "").replace("```", "").strip()

		return sql_query, None
	except Exception as e:
		logger.error(f"Error generating SQL: {str(e)}")
		return None, "Failed to generate SQL query."

	# Send a POST request to the Ollama API
	# url = "http://127.0.0.1:11434/api/generate"  # Replace with the correct endpoint
	# response = ollama.generate(model="llama3", prompt=prompt)

	# if response.status_code == 200:
	#     # Print the raw response for debugging
	#     print(f"Raw Response: {response.text}")
		
	#     # Try to parse the response as JSON
	#     try:
	#         response_data = response.json()
	#         sql_query = response_data.get('sql_query', '').strip()  # Adjust based on the actual response structure
	#         return sql_query
	#     except ValueError as e:
	#         print(f"Error parsing JSON: {e}")
	#         # If parsing fails, try to extract the SQL query directly from the text
	#         # This is a fallback and may need to be adjusted based on the actual response format
	#         sql_query = response.text.strip()
	#         return sql_query
	# else:
	#     print(f"Error: {response.status_code} - {response.text}")
	#     return None

	# inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
	# outputs = model.generate(
	#     **inputs,
	#     max_length=200,
	#     num_beams=2,
	#     no_repeat_ngram_size=2,
	#     early_stopping=True
	# )
	# sql_query = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
	# sql_query = sql_query.split(";")[0].strip()
	# sql_query = sql_query.replace('sql', '').replace('\n', ' ').replace('\\', '').replace('`', '').strip()
	# return sql_query

def query_database(natural_language_query):
	"""Process natural language query and return SQL and results as a tuple."""

	try:
		# sql_query, error_message = generate_sql(natural_language_query)
		# sql_query = generate_sql(natural_language_query)
		# logger.info(f"Generated SQL Query: {sql_query}")

		result = generate_sql(natural_language_query)
		if isinstance(result, tuple):
			sql_query, error_message = result
		else:
			sql_query, error_message = result, None

		logger.info(f"Generated SQL Query: {sql_query}")

		if sql_query is None:
			# return None, error_message or "Failed to generate SQL query."
			return None, error_message or "Failed to generate SQL query."

		# Optional: only allow SELECT queries
		# if not sql_query.strip().lower().startswith("select"):
		# 	return None, "Only SELECT statements are allowed."

		# SQL Validation
		parsed = sqlparse.parse(sql_query)
		if not parsed or not parsed[0].get_type() == 'SELECT':
			logger.warning(f"Invalid SQL query: {sql_query}")
			return None, "Invalid SQL query. Only SELECT statements are allowed."

		with engine.connect() as connection:
			# result = connection.execute(text(sql_query)).fetchall()
			result = connection.execute(text(sql_query)).mappings().all()
			return sql_query, result  

	except Exception as e:
		logger.error(f"Error in query_database: {str(e)}")
		return None, str(e) 

	# try:
	#     sql_query = generate_sql(natural_language_query)
	#     logger.info(f"Generated SQL Query: {sql_query}")
	#     with engine.connect() as connection:
	#         result = connection.execute(text(sql_query)).fetchall()
	#         if result:
	#             return result
	#         else:
	#             return []
	# except Exception as e:
	#     logger.error(f"Error in query_database: {str(e)}")
	#     return None

# Example usage
if __name__ == "__main__":
	# Test queries
	test_queries = [
		"How many senior citizens are in the dataset?",
		"Which gender is more likely to churn?",
		"What is the average tenure of churned customers?",
		"How many senior citizens are not churn?",
		"What is the most popular internet service type?",
		"What is the weather like today?"  # Irrelevant query to test handling
	]
	
	for query in test_queries:
		print(f"\nQuery: {query}")
		sql_query, results = query_database(query)
		if sql_query:
			print(f"SQL Query: {sql_query}")
			print(f"Results: {results}")
		else:
			print(f"Error: {results}") 