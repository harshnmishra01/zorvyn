from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler to return a consistent envelope:

        {
            "success": false,
            "message": "<human-readable summary>",
            "errors": <original DRF error detail>
        }
    """
    response = exception_handler(exc, context)

    if response is not None:
        original_data = response.data
        message = _extract_message(original_data)
        response.data = {
            "success": False,
            "message": message,
            "errors": original_data,
        }

    return response


def _extract_message(data):
    if isinstance(data, dict):
        # Prefer top-level 'detail' key (e.g. 401, 403, 404)
        if "detail" in data:
            return str(data["detail"])
        # Otherwise join the first field's first error
        for key, val in data.items():
            if isinstance(val, list) and val:
                return f"{key}: {val[0]}"
            if isinstance(val, str):
                return f"{key}: {val}"
    if isinstance(data, list) and data:
        return str(data[0])
    return "An error occurred."