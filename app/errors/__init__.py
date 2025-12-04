from flask import jsonify
from app.utils.responses import api_response

def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        print(f"Resource not found: {error}")
        return api_response({'error': 'Resource not found'}, status=404)

    @app.errorhandler(500)
    def internal_error(error):
        print("=" * 80)
        print(f"Internal server error: {error}")
        import traceback
        traceback.print_exc()
        print("=" * 80)
        return api_response({'error': 'Internal server error'}, status=500)

    @app.errorhandler(400)
    def bad_request_error(error):
        print(f"Bad request: {error}")
        return api_response({'error': 'Bad request'}, status=400)
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        print("=" * 80)
        print(f"Unhandled exception: {type(error).__name__}: {error}")
        import traceback
        traceback.print_exc()
        print("=" * 80)
        return api_response({'error': str(error)}, status=500)