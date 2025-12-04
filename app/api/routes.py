from flask import g, request
from app.api import api_bp
from app.utils.responses import api_response
from app.auth import require_auth
from firebase_admin import storage, firestore
from google.cloud import vision
import http
import requests
import os
from werkzeug.utils import secure_filename
from datetime import datetime, timezone


vision_client = vision.ImageAnnotatorClient()


def upload_file_to_storage(file):
    try:
        bucket = storage.bucket()
        now = datetime.now(timezone.utc)
        timestamp = int(now.timestamp())

        filename = secure_filename(file.filename)
        storage_filename = f"photos/{timestamp}_{filename}"

        blob = bucket.blob(storage_filename)
        blob.upload_from_file(file, content_type=file.content_type)
        blob.make_public()

        storage_uri = f"gs://{bucket.name}/{storage_filename}"
        storage_public_url = blob.public_url

        return {
            "storage_uri": storage_uri,
            "storage_public_url": storage_public_url,
            "storage_filename": storage_filename,
            "filename": filename,
        }
    except Exception as e:
        raise Exception(f"Error uploading photo to storage: {e}")


def get_landmarks(image_uri):
    try:
        image = vision.Image(source=vision.ImageSource(image_uri=image_uri))
        feature = vision.Feature(type=vision.Feature.Type.LANDMARK_DETECTION)
        response = vision_client.annotate_image(
            request={"image": image, "features": [feature]}
        )
        landmarks = [
            {
                "description": landmark.description,
                "location": (
                    {
                        "latitude": landmark.locations[0].lat_lng.latitude,
                        "longitude": landmark.locations[0].lat_lng.longitude,
                    }
                    if landmark.locations
                    else {}
                ),
                "mid": landmark.mid,
            }
            for landmark in response.landmark_annotations
        ]

        return landmarks

    except Exception as e:
        raise Exception(f"Error getting landmarks: {e}")


def get_places(name, location):
    location_bias = f"point:{location['latitude']},{location['longitude']}"
    response = requests.get(
        "https://maps.googleapis.com/maps/api/place/findplacefromtext/json",
        params={
            "input": name,
            "inputtype": "textquery",
            "fields": "place_id",
            "locationbias": location_bias,
            "key": os.getenv("GOOGLE_API_KEY"),
        },
    )
    response.raise_for_status()
    data = response.json()
    places = data["candidates"]
    return places


def get_place_details(place_id):
    response = requests.get(
        "https://maps.googleapis.com/maps/api/place/details/json",
        params={
            "place_id": place_id,
            "fields": "photos",
            "key": os.getenv("GOOGLE_API_KEY"),
        },
    )
    response.raise_for_status()
    data = response.json()
    return data


def get_place_photo(name, location):
    places = get_places(name, location)
    if not places:
        return None

    first_place_id = places[0].get("place_id")
    if not first_place_id:
        return None

    place_details = get_place_details(first_place_id)
    photos = place_details.get("result", {}).get("photos", [])

    if not photos:
        return None

    photo_reference = photos[0].get("photo_reference")
    if not photo_reference:
        return None

    response = requests.get(
        "https://maps.googleapis.com/maps/api/place/photo",
        params={
            "maxwidth": 1024,
            "photoreference": photo_reference,
            "key": os.getenv("GOOGLE_API_KEY"),
        },
        allow_redirects=True,
    )
    return response.url


@api_bp.route("/health", methods=["GET"])
def health_check():
    return api_response({"status": "ok", "message": "API is running"})


@api_bp.route("/photos", methods=["POST"])
@require_auth
def create_photo():

    if "file" not in request.files:
        return api_response("No file part", http.HTTPStatus.BAD_REQUEST)

    file = request.files["file"]
    if not file.filename:
        return api_response("No selected file", http.HTTPStatus.BAD_REQUEST)

    try:
        uploaded_file = upload_file_to_storage(file=file)
        created_at = datetime.now(timezone.utc)

        data = {
            "title": uploaded_file["filename"],
            "file": {
                "name": uploaded_file["storage_filename"],
                "public_url": uploaded_file["storage_public_url"],
                "storage_uri": uploaded_file["storage_uri"],
            },
            "created_at": created_at,
        }

        database = firestore.client()
        doc_ref = database.collection("photos").document()
        doc_ref.set(data)

        response = data.copy()
        response["created_at"] = created_at.isoformat()
        response["id"] = doc_ref.id

        return api_response(response, http.HTTPStatus.CREATED)

    except Exception as e:
        print(f"Error processing photo: {e}")
        return api_response(
            "Error processing photo",
            http.HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@api_bp.route("/photos", methods=["GET"])
@require_auth
def list_photos():
    db = firestore.client()
    photos_ref = db.collection("photos").order_by(
        "created_at", direction=firestore.Query.DESCENDING
    )
    docs = photos_ref.stream()
    photos = []
    for doc in docs:
        photo = doc.to_dict()
        photo["id"] = doc.id
        photos.append(photo)

    return api_response(photos)


@api_bp.route("/photos/<string:photo_id>", methods=["GET"])
@require_auth
def get_photo(photo_id):
    db = firestore.client()
    photo_ref = db.collection("photos").document(photo_id)
    doc = photo_ref.get()
    if doc.exists:
        photo = doc.to_dict()
        photo["id"] = doc.id
        return api_response(photo)
    else:
        return api_response("Photo not found", http.HTTPStatus.NOT_FOUND)


@api_bp.route("/photos/<string:photo_id>", methods=["DELETE"])
@require_auth
def delete_photo(photo_id):
    db = firestore.client()
    photo_ref = db.collection("photos").document(photo_id)
    doc = photo_ref.get()

    if not doc.exists:
        return api_response("Photo not found", http.HTTPStatus.NOT_FOUND)

    photo_data = doc.to_dict()
    file_path = photo_data.get("file", {}).get("name")

    if file_path:
        try:
            bucket = storage.bucket()
            blob = bucket.blob(file_path)
            blob.delete()
        except Exception as e:
            print(f"Error deleting file from storage: {e}")

    photo_ref.delete()
    return api_response({"message": "Photo deleted"})


@api_bp.route("/photos/<string:photo_id>/landmarks", methods=["GET"])
@require_auth
def get_photo_landmarks(photo_id):
    try:
        db = firestore.client()
        photo_ref = db.collection("photos").document(photo_id)
        doc = photo_ref.get()

        if not doc.exists:
            raise Exception("Photo not found on database")

        photo = doc.to_dict()
        landmarks = get_landmarks(image_uri=photo["file"]["storage_uri"])
        photo_ref.set({"landmarks": landmarks}, merge=True)
        landmarks = photo_ref.get().to_dict().get("landmarks", [])

        for landmark in landmarks:
            try:
                landmark["photo_url"] = get_place_photo(
                    name=landmark["description"],
                    location=landmark["location"],
                )
            except Exception as e:
                print(
                    f"Error getting photo for landmark {landmark.get('description')}: {e}"
                )
                landmark["photo_url"] = None

        return api_response(landmarks)

    except Exception as e:
        print(f"Error processing landmark: {e}")
        return api_response(
            "Error processing landmark",
            http.HTTPStatus.BAD_REQUEST,
        )


@api_bp.route("/photos/<string:photo_id>/landmark", methods=["GET"])
@require_auth
def get_landmark_details(photo_id):
    mid = request.args.get("mid")
    if not mid:
        return api_response("Missing mid parameter", http.HTTPStatus.BAD_REQUEST)
    try:
        db = firestore.client()
        photo_ref = db.collection("photos").document(photo_id)
        doc = photo_ref.get()

        if not doc.exists:
            raise Exception("Photo not found on database")

        photo = doc.to_dict()
        print(photo)
        landmarks = photo.get("landmarks", [])
        landmark = next((l for l in landmarks if l["mid"] == mid), None)

        if not landmark:
            raise Exception("Landmark not found")

        landmark["photo_url"] = get_place_photo(
            name=landmark["description"], location=landmark["location"]
        )

        return api_response(landmark)
    except Exception as e:
        print(f"Error processing landmark: {e}")
        return api_response(
            "Error processing landmark",
            http.HTTPStatus.BAD_REQUEST,
        )
