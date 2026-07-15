import os

from dotenv import load_dotenv
from flask_cors import CORS

load_dotenv()

from app import create_app

app = create_app()
CORS(app)

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )
