from django.db import connection
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db = "connected"
    except Exception:
        db = "unavailable"
    return Response({"backend": "ok", "database": db})
