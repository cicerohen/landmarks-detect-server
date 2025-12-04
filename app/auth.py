import os
from functools import wraps
from flask import request, g
import firebase_admin
from firebase_admin import auth, credentials
from app.utils.responses import api_response


if not firebase_admin._apps:
    service_account_path = os.getenv(
        "FIREBASE_SERVICE_ACCOUNT_KEY",
        os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "serviceAccountKey.json"
        ),
    )
    try:
        cred = credentials.Certificate(service_account_path)
        firebase_admin.initialize_app(
            cred, {"storageBucket": "landmarks-detect.firebasestorage.app"}
        )
        print(
            f"✅ Firebase Admin SDK initialized successfully with service account: {service_account_path}"
        )
    except Exception as e:
        print(f"❌ Error initializing Firebase Admin SDK: {e}")
        print(f"Please download your service account key from:")
        print(
            f"https://console.firebase.google.com/project/landmarks-detect/settings/serviceaccounts/adminsdk"
        )
        print(f"And save it as: {service_account_path}")
        raise


def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return api_response({"message": "Authorization header is missing"}, 401)

        try:
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                raise ValueError("Invalid header format")
            token = parts[1]
        except ValueError:
            return api_response({"message": "Invalid authorization header format"}, 401)

        try:
            decoded_token = auth.verify_id_token(token)
            g.user = decoded_token
        except auth.ExpiredIdTokenError:
            return api_response({"message": "Token has expired"}, 401)
        except auth.RevokedIdTokenError:
            return api_response({"message": "Token has been revoked"}, 401)
        except auth.InvalidIdTokenError:
            return api_response({"message": "Invalid token"}, 401)
        except Exception as e:
            return api_response({"message": f"Authentication failed: {str(e)}"}, 401)

        return f(*args, **kwargs)

    return decorated_function
