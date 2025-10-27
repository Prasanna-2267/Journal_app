import firebase_admin
from firebase_admin import credentials, auth

cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)

# Create a test user token
uid = "test_user_123"
custom_token = auth.create_custom_token(uid)
print(custom_token.decode("utf-8"))
