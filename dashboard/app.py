"""
Weather Query Dashboard - shows weather tool demonstrations.
Simplest approach: dashboard makes its own calls to demonstrate tools.
"""
import os
from flask import Flask, jsonify, render_template, request
from functools import wraps

import weather_adapter
import query_logger

app = Flask(__name__)

# Databricks Apps authentication helper
def get_user_from_request():
    """Extract user info from Databricks request headers."""
    # In Databricks Apps, user info is passed via headers
    user_email = request.headers.get('X-Forwarded-Email', 'anonymous')
    return {'email': user_email}

def require_auth(f):
    """Simple auth decorator - accepts any authenticated Databricks user."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Databricks Apps proxy handles authentication
        # If request reaches here, user is authenticated
        return f(*args, **kwargs)
    return decorated_function

@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})

@app.errorhandler(Exception)
def handle_exception(err):
    """Return JSON errors, not HTML."""
    status_code = getattr(err, "code", 500)
    if not isinstance(status_code, int):
        status_code = 500
    return jsonify({"error": str(err)}), status_code

@app.route("/")
def index():
    """Dashboard UI showing recent weather queries."""
    return render_template("index.html")

@app.route("/test")
def test():
    """Simple test endpoint to verify app is responding."""
    return jsonify({"status": "App is working!", "message": "Flask app received your request"})

@app.route("/api/queries")
def api_queries():
    """Recent weather queries, most recent first."""
    limit = int(request.args.get("limit", 50))
    return jsonify(query_logger.get_recent_queries(limit))

@app.route("/api/demo/<tool_name>")
def api_demo(tool_name):
    """Make a live demo call to weather tools."""
    location = request.args.get("location", "Chicago, IL")
    
    try:
        if tool_name == "current":
            result = weather_adapter.get_current_weather(location)
            if result.get("success"):
                query_logger.log_query("get_current_weather", location, {
                    "temp_c": result["temperature_c"],
                    "conditions": result["conditions"]
                })
            return jsonify(result)
        
        elif tool_name == "forecast":
            days = int(request.args.get("days", 3))
            result = weather_adapter.get_forecast(location, days)
            if result.get("success"):
                query_logger.log_query("get_forecast", location, {
                    "days": len(result.get("days", []))
                })
            return jsonify(result)
        
        elif tool_name == "umbrella":
            from datetime import datetime, timedelta
            date = request.args.get("date", (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"))
            result = weather_adapter.predict_umbrella_needed(location, date)
            if result.get("success"):
                query_logger.log_query("predict_umbrella_needed", location, {
                    "umbrella_needed": result["umbrella_needed"],
                    "precip_prob": result["precipitation_probability"]
                })
            return jsonify(result)
        
        else:
            return jsonify({"error": "Unknown tool"}), 400
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_RUN_PORT", 8000))
    app.run(debug=True, host=host, port=port)
    print(f"Flask app running on http://{host}:{port}")
