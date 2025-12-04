from flask import jsonify
from http import HTTPStatus


def api_response(payload, status=HTTPStatus.OK, headers=None):
    """Standardize API responses"""
    # Convert HTTPStatus enum to int if necessary
    status_code = status.value if isinstance(status, HTTPStatus) else status

    if status_code >= 400:
        response = {"error": payload}
    else:
        response = {"data": payload}

    return jsonify(response), status_code, headers if headers else {}
