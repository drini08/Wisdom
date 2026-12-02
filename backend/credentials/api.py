from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.exceptions import Throttled


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is not None:
        message = "The request could not be completed."
        if isinstance(exc, Throttled):
            message = "Too many requests. Please wait a moment and try again."
        response.data = {
            "error": {
                "code": getattr(exc, "default_code", "request_error"),
                "message": message,
                "details": response.data,
            }
        }
    return response

