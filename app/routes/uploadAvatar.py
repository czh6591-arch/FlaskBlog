import sqlite3
from io import BytesIO

from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    session,
    send_file,
)
from PIL import Image
from settings import Settings
from utils.flashMessage import flashMessage
from utils.log import Log

uploadAvatarBlueprint = Blueprint("uploadAvatar", __name__)


@uploadAvatarBlueprint.route("/uploadavatar", methods=["GET", "POST"])
def uploadAvatar():
    """
    Handles custom avatar upload for users.
    Users can upload an image which is validated and resized to 96x96 if needed.
    
    Requirements:
    - Image must be at least 96x96 pixels
    - If larger than 96x96, it will be resized to 96x96
    - Image is stored as BLOB in database
    
    Returns:
        Redirect to change profile picture page or render template
    """
    if "userName" in session:
        if request.method == "POST":
            if "avatar" not in request.files:
                flashMessage(
                    page="changeProfilePicture",
                    message="noImage",
                    category="error",
                    language=session["language"],
                )
                return redirect("/changeprofilepicture")
            
            avatar_file = request.files["avatar"]
            
            if avatar_file.filename == "":
                flashMessage(
                    page="changeProfilePicture",
                    message="noImage",
                    category="error",
                    language=session["language"],
                )
                return redirect("/changeprofilepicture")
            
            try:
                img = Image.open(avatar_file)
                
                if img.width < 96 or img.height < 96:
                    flashMessage(
                        page="changeProfilePicture",
                        message="smallImage",
                        category="error",
                        language=session["language"],
                    )
                    Log.error(
                        f'User: "{session["userName"]}" tried to upload avatar with size {img.width}x{img.height}, minimum required is 96x96'
                    )
                    return redirect("/changeprofilepicture")
                
                if img.width > 96 or img.height > 96:
                    img = img.resize((96, 96), Image.Resampling.LANCZOS)
                    Log.info(
                        f'User: "{session["userName"]}" avatar resized to 96x96'
                    )
                
                img_byte_arr = BytesIO()
                img.save(img_byte_arr, format="PNG")
                img_byte_arr = img_byte_arr.getvalue()
                
                Log.database(f"Connecting to '{Settings.DB_USERS_ROOT}' database")
                connection = sqlite3.connect(Settings.DB_USERS_ROOT)
                connection.set_trace_callback(Log.database)
                cursor = connection.cursor()
                
                cursor.execute(
                    """update users set customAvatar = ? where userName = ? """,
                    [(img_byte_arr), (session["userName"])],
                )
                connection.commit()
                
                Log.success(
                    f'User: "{session["userName"]}" uploaded custom avatar successfully'
                )
                flashMessage(
                    page="changeProfilePicture",
                    message="uploadSuccess",
                    category="success",
                    language=session["language"],
                )
                
                return redirect("/changeprofilepicture")
                
            except Exception as e:
                Log.error(
                    f'User: "{session["userName"]}" failed to upload avatar: {str(e)}'
                )
                flashMessage(
                    page="changeProfilePicture",
                    message="invalidImage",
                    category="error",
                    language=session["language"],
                )
                return redirect("/changeprofilepicture")
        
        return render_template("changeProfilePicture.html")
    else:
        Log.error(
            f"{request.remote_addr} tried to upload avatar without being logged in"
        )
        return redirect("/")
