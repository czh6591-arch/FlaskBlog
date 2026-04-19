import sqlite3
from io import BytesIO

from flask import Blueprint, request, send_file, redirect
from settings import Settings
from utils.log import Log

returnUserAvatarBlueprint = Blueprint("returnUserAvatar", __name__)


@returnUserAvatarBlueprint.route("/userAvatar/<string:userName>")
def returnUserAvatar(userName):
    """
    Returns the custom avatar image for a given username.
    If the user has no custom avatar, redirects to their default dicebear profile picture.
    
    Args:
        userName (str): The username of the user whose avatar is requested.

    Returns:
        The avatar image as a Flask Response object, or redirect to default profile picture.
    """
    Log.database(f"Connecting to '{Settings.DB_USERS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_USERS_ROOT)
    connection.set_trace_callback(Log.database)

    cursor = connection.cursor()

    cursor.execute(
        """select customAvatar, profilePicture from users where lower(userName) = ? """,
        [(userName.lower())],
    )

    result = cursor.fetchone()
    
    if result is None:
        Log.error(f"User: {userName} not found")
        return redirect("/static/img/default_avatar.png", code=302)
    
    customAvatar = result[0]
    profilePicture = result[1]
    
    if customAvatar is None:
        Log.info(f"User: {userName} has no custom avatar, redirecting to default")
        return redirect(profilePicture, code=302)

    try:
        image = BytesIO(customAvatar)
        Log.info(f"User: {userName} | Custom Avatar: {request.base_url} loaded")
        return send_file(image, mimetype="image/png")
    except Exception as e:
        Log.error(f"Failed to load custom avatar for user {userName}: {str(e)}")
        return redirect(profilePicture, code=302)
