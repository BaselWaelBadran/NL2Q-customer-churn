# NL2Q Customer Churn Project

## Overview
This project implements a natural language query system for analyzing customer churn data using advanced language models and machine learning techniques. The system allows users to interact with the data using natural language queries, which are then converted to SQL queries for data analysis.

## Features
- Natural Language to SQL Query Conversion
- Interactive Web Interface
- RESTful API Endpoint
- Rate Limiting and Security Features
- Real-time Query Processing
- Comprehensive Error Handling

## Project Structure
```
├── app.py                 # Flask application main file
├── TextToQuery.py         # Natural language to SQL conversion module
├── query_processor.py     # Query processing and execution module
├── Customer_Churn_GPT.ipynb  # Jupyter notebook with model implementation
├── requirements.txt       # Project dependencies
├── static/               # Static files (CSS, JS, images)
├── templates/            # HTML templates
└── data/                # Dataset directory
```

## Technical Stack
- **Backend Framework**: Flask
- **Language Model**: Llama 3 (via Ollama)
- **Database**: SQLite (in-memory)
- **Data Processing**: Pandas, NumPy
- **Security**: CSRF Protection, Rate Limiting
- **API**: RESTful endpoints

## Dependencies
- Flask 2.0.1
- Flask-Limiter 2.4.0
- Flask-WTF 0.15.1
- Pandas 1.3.3
- NumPy 1.21.2
- SQLAlchemy 1.4.23
- Transformers 4.11.3
- PyTorch 1.9.0
- Werkzeug 2.0.1
- Gunicorn 20.1.0
- Python-dotenv 0.19.0

## Installation
1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage
1. Start the Flask application:
   ```bash
   python app.py
   ```
2. Access the web interface at `http://localhost:5000`
3. Enter natural language queries in the interface
4. View the generated SQL queries and results

## API Usage
The project provides a RESTful API endpoint for querying the database:

```bash
POST /api/query
Content-Type: application/json

{
    "query": "your natural language query"
}
```

## Security Features
- CSRF Protection
- Rate Limiting (200 requests per day, 50 per hour)
- Secure Session Configuration
- Input Validation
- Error Handling

## Development
The project uses a Jupyter notebook (`Customer_Churn_GPT.ipynb`) for model development and testing. The notebook contains:
- Data preprocessing steps
- Model implementation
- Query testing examples
- Database schema definition

## Contributing
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License
[Specify your license here]

## Contact
[Your contact information] 