import os
import sys

# Add backend directory to sys.path
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from backend.app import app, create_app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
