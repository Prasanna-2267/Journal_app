from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import firebase_admin
from firebase_admin import credentials, auth, firestore

app = Flask(__name__)
CORS(app)

# ---------------------------
# 1️⃣ Initialize Firebase
# ---------------------------
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)

# Firestore client
db = firestore.client()
journal_ref = db.collection("journal_entries")

# ---------------------------
# 2️⃣ Helper: Verify Firebase token
# ---------------------------

def verify_token(token):
    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token["uid"]
    except Exception as e:
        print("Firebase Auth Error:", e)
        return None


# ---------------------------
# 3️⃣ Home Route
# ---------------------------
@app.route('/')
def home():
    return jsonify({"message": "Welcome to the Daily Journal API"}), 200

# ---------------------------
# 4️⃣ Add Journal Entry
# ---------------------------

@app.route('/add_entry', methods=['POST'])
def add_entry():
    data = request.get_json()
    title = data.get("title")
    content = data.get("content")
    token = request.headers.get("Authorization")

    if not token or not token.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid token"}), 401

    id_token = token.split("Bearer ")[1]
    uid = verify_token(id_token)

    if not uid:
        return jsonify({"error": "Invalid or expired token"}), 401

    if not title or not content:
        return jsonify({"error": "Title and content are required"}), 400

    entry_data = {
        "user_id": uid,
        "title": title,
        "content": content,
        "timestamp": firestore.SERVER_TIMESTAMP
    }

    journal_ref.add(entry_data)
    return jsonify({"message": "Journal entry added successfully"}), 200


# ---------------------------
# 5️⃣ Get Journal Entries
# ---------------------------
@app.route('/get_entries', methods=['GET'])
def get_entries():
    token = request.headers.get("Authorization")

    if not token or not token.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid token"}), 401

    id_token = token.split("Bearer ")[1]
    uid = verify_token(id_token)

    if not uid:
        return jsonify({"error": "Invalid or expired token"}), 401

    entries = journal_ref.where("user_id", "==", uid)\
                         .order_by("timestamp", direction=firestore.Query.DESCENDING)\
                         .stream()

    result = []
    for entry in entries:
        doc = entry.to_dict()
        doc["id"] = entry.id
        result.append(doc)

    return jsonify({"entries": result}), 200

# ---------------------------
# 6️⃣ Daily Quote Endpoint
# ---------------------------
@app.route('/daily_quote', methods=['GET'])
def daily_quote():
    try:
        response = requests.get("https://zenquotes.io/api/random", timeout=5)
        response.raise_for_status()
        data = response.json()[0]

        return jsonify({
            "quote": data.get("q", "No quote available"),
            "author": data.get("a", "Unknown")
        }), 200

    except Exception as e:
        print("Request Error:", e)
        return jsonify({
            "quote": "Could not fetch quote. Please try again later.",
            "author": "System"
        }), 200


# ---------------------------
# 7️⃣ Run Flask App
# ---------------------------
if __name__ == '__main__':
    app.run(debug=True)
