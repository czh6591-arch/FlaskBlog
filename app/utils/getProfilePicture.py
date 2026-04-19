import sqlite3

from settings import Settings
from utils.log import Log


def getProfilePicture(userName):
    """
    Returns the profile picture of the user with the specified username.
    If the user has a custom avatar, returns the URL to fetch the custom avatar.
    Otherwise, returns the default dicebear profile picture URL.

    Parameters:
        userName (str): The username of the user whose profile picture is to be retrieved.

    Returns:
        str or None: The profile picture URL of the user, or None if not found.
    """
    Log.database(f"Connecting to '{Settings.DB_USERS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_USERS_ROOT)
    connection.set_trace_callback(Log.database)

    cursor = connection.cursor()

    cursor.execute(
        """select customAvatar, profilePicture from users where lower(userName) = ? """,
        [(userName.lower())],
    )
    try:
        result = cursor.fetchone()
        customAvatar = result[0]
        profilePicture = result[1]
        
        if customAvatar is not None:
            avatarUrl = f"/userAvatar/{userName}"
            Log.info(f"Returning {userName}'s custom avatar: {avatarUrl}")
            return avatarUrl
        else:
            Log.info(f"Returning {userName}'s profile picture: {profilePicture}")
            return profilePicture
    except Exception:
        profilePicture = None
        Log.error(f"Failed to retrieve profile picture for user: {userName}")

    return profilePicture
