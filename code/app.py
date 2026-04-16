from flask import Flask, render_template, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect, generate_csrf
from werkzeug.middleware.proxy_fix import ProxyFix
import logging
# from query_processor import query_database
from TextToQuery import query_database

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder="../templates")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Security configurations
app.config['SECRET_KEY'] = 'your-secret-key-here'  # Change this in production
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Initialize rate limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@app.after_request  # ensuring the client has a valid token for form submissions.
def add_csrf_token(response):
    response.set_cookie('csrf_token', generate_csrf())
    return response

# Error handling
@app.errorhandler(429)  # rate limit exceeded, returning a JSON error response.
def ratelimit_handler(e):
    return jsonify(error="ratelimit exceeded"), 429

@app.errorhandler(500)  # internal server error, returning a JSON error response.
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify(error="An internal error occurred"), 500

@app.errorhandler(404)  # resource not found, returning a JSON error response.
def not_found_error(error):
    return jsonify(error="Resource not found"), 404

@app.route("/", methods=["GET", "POST"])  # main route, handling GET and POST requests.
@limiter.limit("10 per minute")  # rate limiting to 10 requests per minute.
def index():
    try:
        if request.method == "POST":
            query = request.form.get("query")  # getting the query from the form.
            if not query:
                return render_template("index.html", error="Please provide a query.")
            
            try:
                sql_query, result = query_database(query)  # processing the query.
                if sql_query is None:
                    return render_template("index.html", error=result)  # error handling.
                
                return render_template("index.html", query=query, sql_query=sql_query, result=result)  # rendering the results.
            except Exception as e:
                logger.error(f"Error processing query: {str(e)}")
                return render_template("index.html", error=f"Error processing query: {str(e)}")  # error handling.
            
        return render_template("index.html")  # rendering the main page.
    except Exception as e:
        logger.error(f"Error in index route: {str(e)}")
        return render_template("index.html", error=f"An unexpected error occurred: {str(e)}")  # error handling.

@app.route("/api/query", methods=["POST"])  # API endpoint for querying the database.
@limiter.limit("20 per minute")  # rate limiting to 20 requests per minute. 
@csrf.exempt  # Only for API endpoints
def api_query():
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 415  # error handling.
        
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400  # error handling.
        
        query = data.get("query")
        if not query:
            return jsonify({"error": "Query is required"}), 400  # error handling.
        
        sql_query, result = query_database(query)  # processing the query.
        if sql_query is None:
            return jsonify({"error": result}), 400  # error handling.
        
        return jsonify({
            "query": query,
            "sql_query": sql_query,
            "result": result
        })  # returning the results.
    except Exception as e:
        logger.error(f"Error in api_query route: {str(e)}")
        return jsonify({"error": "An unexpected error occurred"}), 500  # error handling.

if __name__ == "__main__":
    # In production, use a proper WSGI server like Gunicorn
    app.run(debug=False, host="127.0.0.1", port=5000)  # running the app.