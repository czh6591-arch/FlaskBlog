import base64
import sqlite3
from io import BytesIO

from flask import Blueprint, request, send_file
from settings import Settings
from utils.log import Log

returnUserAvatarBlueprint = Blueprint("returnUserAvatar", __name__)

DEFAULT_AVATAR = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


@returnUserAvatarBlueprint.route("/userAvatar/<string:userName>")
def returnUserAvatar(userName):
    """
    Returns the custom avatar image for a given username.
    If the user has no custom avatar, returns a default transparent pixel.
    
    Args:
        userName (str): The username of the user whose avatar is requested.

    Returns:
        The avatar image as a Flask Response object.
    """
    Log.database(f"Connecting to '{Settings.DB_USERS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_USERS_ROOT)
    connection.set_trace_callback(Log.database)

    cursor = connection.cursor()

    cursor.execute(
        """select customAvatar from users where lower(userName) = ? """,
        [(userName.lower())],
    )

    result = cursor.fetchone()
    
    if result is None or result[0] is None:
        Log.info(f"User: {userName} has no custom avatar, returning default")
        return send_file(BytesIO(DEFAULT_AVATAR), mimetype="image/png")

    try:
        image = BytesIO(result[0])
        Log.info(f"User: {userName} | Custom Avatar: {request.base_url} loaded")
        return send_file(image, mimetype="image/png")
    except Exception as e:
        Log.error(f"Failed to load custom avatar for user {userName}: {str(e)}")
        return send_file(BytesIO(DEFAULT_AVATAR), mimetype="image/png")
