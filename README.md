# Landmarks Detect - Backend API

An example of Flask-based REST API for landmark detection in photos using Google Cloud Vision API and Firebase.

## 🚀 Features

- **Landmark Detection**: Automatic landmark detection using Google Cloud Vision API
- **Photo Storage**: Secure photo storage with Firebase Storage
- **Database**: Firestore for storing photo metadata and landmarks
- **Places Integration**: Fetch landmark photos from Google Places API
- **Authentication**: Firebase JWT token validation
- **CORS Support**: Configured for frontend integration
- **Docker Support**: Containerized deployment with Docker Compose

## 🛠️ Tech Stack

- **Framework**: Flask 2.3.3
- **Language**: Python 3.9+
- **Database**: Google Cloud Firestore
- **Storage**: Firebase Storage
- **APIs**:
  - Google Cloud Vision API
  - Google Places API
- **Authentication**: Firebase Admin SDK
- **Containerization**: Docker & Docker Compose

## 📋 Prerequisites

- Python 3.9 or higher
- Docker and Docker Compose (for containerized deployment)
- Google Cloud Project with the following APIs enabled:
  - Cloud Vision API
  - Places API
- Firebase project with:
  - Firestore Database
  - Firebase Storage
  - Service Account credentials

## 🔧 Installation

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd landmarks-detect-server
   ```

2. **Set up Firebase Service Account**

   - Go to Firebase Console → Project Settings → Service Accounts
   - Generate a new private key
   - Save the JSON file as `serviceAccountKey.json` in the project root

   You can use `serviceAccountKey.example.json` as a template.

3. **Configure environment variables**

   Edit `docker-compose.yml` and add your Google API key:

   ```yaml
   environment:
     - FLASK_ENV=development
     - GOOGLE_APPLICATION_CREDENTIALS=/app/serviceAccountKey.json
     - GOOGLE_API_KEY=your_google_api_key_here
   ```

4. **Build and run with Docker Compose**

   ```bash
   docker-compose up --build
   ```

   The API will be available at [http://localhost:9000](http://localhost:9000)

## 📁 Project Structure

```
landmarks-detect-server/
├── app/
│   ├── __init__.py              # Flask app factory
│   ├── api/
│   │   ├── __init__.py          # API blueprint
│   │   └── routes.py            # API endpoints
│   ├── auth.py                  # Authentication decorator
│   ├── config.py                # Configuration settings
│   ├── errors.py                # Error handlers
│   └── utils/
│       └── responses.py         # Response utilities
├── logs/                        # Application logs
├── scripts/                     # Utility scripts
├── Dockerfile                   # Docker configuration
├── docker-compose.yml           # Docker Compose configuration
├── requirements.txt             # Python dependencies
├── run.py                       # Application entry point
├── serviceAccountKey.json       # Firebase credentials (gitignored)
└── serviceAccountKey.example.json  # Template for credentials
```

## 🔌 API Endpoints

### Health Check

```
GET /api/health
```

Returns the API status.

### Photos

#### Upload Photo

```
POST /api/photos
Authorization: Bearer <firebase-token>
Content-Type: multipart/form-data

Body:
- file: image file
```

Uploads a photo, detects landmarks, and stores metadata.

#### List Photos

```
GET /api/photos
Authorization: Bearer <firebase-token>
```

Returns all photos for the authenticated user.

#### Get Photo

```
GET /api/photos/{photo_id}
```

Returns details for a specific photo.

#### Delete Photo

```
DELETE /api/photos/{photo_id}
```

Deletes a photo and its associated file.

### Landmarks

#### Get Photo Landmarks

```
GET /api/photos/{photo_id}/landmarks
```

Detects and returns landmarks for a photo (with caching).

#### Get Landmark Details

```
GET /api/photos/{photo_id}/landmark?mid={landmark_mid}
```

Returns detailed information about a specific landmark, including a photo from Google Places.

## 🔒 Authentication

The API uses Firebase JWT tokens for authentication. Protected endpoints require an `Authorization` header:

```
Authorization: Bearer <firebase-id-token>
```

The `@require_auth` decorator validates tokens and extracts user information.

## 🌐 CORS Configuration

CORS is configured to allow requests from any origin for `/api/*` endpoints. For production, update this in `app/__init__.py`:

```python
cors.init_app(app, resources={r"/api/*": {"origins": "https://your-frontend-domain.com"}})
```

## 🔑 Environment Variables

| Variable                         | Description                                |
| -------------------------------- | ------------------------------------------ |
| `FLASK_ENV`                      | Flask environment (development/production) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to Firebase service account JSON      |
| `GOOGLE_API_KEY`                 | Google API key for Places API              |

## 🐳 Docker Configuration

### Dockerfile

- Base image: Python 3.9-slim
- Exposes port 9000
- Runs with Gunicorn in production

### Docker Compose

- Maps port 9000
- Mounts volumes for hot-reloading in development
- Includes service account credentials

### Running with Docker

```bash
# Build and start
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop containers
docker-compose down
```

## 📝 API Response Format

### Success Response

```json
{
  "data": {
    // response data
  }
}
```

### Error Response

```json
{
  "error": "Error message"
}
```

## 🔍 Key Functions

### `get_landmarks(image_uri)`

Detects landmarks in an image using Google Cloud Vision API.

### `get_place_photo(name, location)`

Fetches a photo for a landmark from Google Places API.

### `upload_file_to_storage(file)`

Uploads a file to Firebase Storage and returns public URL.

## 🤝 Related Projects

- [landmarks-detect](https://github.com/cicerohen/landmarks-detect) - Frontend web application
