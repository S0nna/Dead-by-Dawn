#!/usr/bin/env python3
"""
Script to run the DBD League Bot Web UI.
"""

import os
import sys

# Add the webui directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'webui'))

# Import and run the Flask app
from app import app

if __name__ == '__main__':
    print("Starting DBD League Bot Web UI...")
    print("Open your browser to http://localhost:5000")
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)