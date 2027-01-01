import os
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "default_secret_key")

# MongoDB Atlas Connection Setup
MONGO_URI = os.getenv("MONGO_URI")
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client["flask_assignment_db"]       # Database name
    collection = db["user_submissions"]      # Collection name
    todos_collection = db["todo_items"]
except Exception as e:
    print(f"Initial MongoDB client setup error: {e}")


# ==========================================
# TASK 1: JSON API Route (/api)
# ==========================================
@app.route("/api", methods=["GET"])
def get_api_data():
    try:
        # Read data from the backend JSON file
        file_path = os.path.join(app.root_path, "data.json")
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        return jsonify(data), 200
    except FileNotFoundError:
        return jsonify({"error": "Backend data file not found."}), 404
    except json.JSONDecodeError:
        return jsonify({"error": "Invalid JSON format in backend file."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==========================================
# TASK 2: Frontend Form & MongoDB Insertion
# ==========================================
@app.route("/", methods=["GET", "POST"])
def index():
    error_message = None

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        # Basic validation before database insertion
        if not name or not email or not message:
            error_message = "Error: All fields (Name, Email, and Message) are required."
            return render_template("index.html", error=error_message, form_data=request.form)

        try:
            # Verify connection and insert document into MongoDB Atlas
            document = {
                "name": name,
                "email": email,
                "message": message
            }
            collection.insert_one(document)

            # On success: redirect to the success page
            return redirect(url_for("success"))

        except PyMongoError as db_err:
            # On database error: stay on the same page and display error
            error_message = f"Database Error: Unable to save data to MongoDB Atlas. ({str(db_err)})"
        except Exception as e:
            # On any other error: stay on the same page and display error
            error_message = f"An unexpected error occurred: {str(e)}"

    return render_template("index.html", error=error_message, form_data=request.form)


@app.route("/success", methods=["GET"])
def success():
    return render_template("success.html")

@app.route('/submittodoitem', methods=['POST'])
def submit_todo_item():
    # Supports both HTML form submissions and JSON API requests
    if request.is_json:
        data = request.get_json()
        item_name = data.get('itemName')
        item_description = data.get('itemDescription')
    else:
        item_name = request.form.get('itemName')
        item_description = request.form.get('itemDescription')

    if not item_name or not item_description:
        return jsonify({"error": "Both itemName and itemDescription are required"}), 400

    todo_document = {
        "itemName": item_name,
        "itemDescription": item_description
    }

    result = todos_collection.insert_one(todo_document)

    return jsonify({
        "message": "To-Do item saved successfully!",
        "id": str(result.inserted_id),
        "itemName": item_name,
        "itemDescription": item_description
    }), 201


if __name__ == "__main__":
    app.run(debug=True)
