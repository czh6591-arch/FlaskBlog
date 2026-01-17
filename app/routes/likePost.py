import sqlite3
from flask import (
    Blueprint,
    redirect,
    request,
    session,
    url_for,
)
from settings import Settings
from utils.flashMessage import flashMessage
from utils.log import Log
from utils.time import currentTimeStamp
from utils.addPoints import addPoints

likePostBlueprint = Blueprint("likePost", __name__)


@likePostBlueprint.route("/like-post/<int:post_id>", methods=["POST"])
def like_post(post_id):
    if "userName" not in session:
        flashMessage(
            page="post",
            message="Please login first",
            category="error",
            language=session.get("language", "en"),
        )
        return redirect(url_for("post.post", urlID=get_post_urlid(post_id)))

    user_name = session["userName"]
    connection = sqlite3.connect(Settings.DB_COMMENTS_ROOT)
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM likes WHERE postID = ? AND userName = ?",
            (post_id, user_name)
        )
        existing_like = cursor.fetchone()

        if existing_like:
            cursor.execute("DELETE FROM likes WHERE postID = ? AND userName = ?", (post_id, user_name))
            cursor.execute("UPDATE posts SET likes = likes - 1 WHERE id = ?", (post_id,))
            connection.commit()
        else:
            cursor.execute(
                "INSERT INTO likes (postID, userName, timeStamp) VALUES (?, ?, ?)",
                (post_id, user_name, currentTimeStamp())
            )

            cursor.execute(
                "SELECT COUNT(*) FROM likes WHERE userName = ? AND hasEarnedPoints = 1 AND timeStamp >= ?",
                (user_name, currentTimeStamp() - 86400)
            )
            today_points = cursor.fetchone()[0]

            if today_points < 5:
                cursor.execute(
                    "SELECT hasEarnedPoints FROM likes WHERE postID = ? AND userName = ?",
                    (post_id, user_name)
                )
                earned_before = cursor.fetchone()[0]

                if earned_before == 0:
                    addPoints(1, user_name)
                    cursor.execute(
                        "UPDATE likes SET hasEarnedPoints = 1 WHERE postID = ? AND userName = ?",
                        (post_id, user_name)
                    )

            cursor.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
            connection.commit()

        url_id = get_post_urlid(post_id)
        return redirect(url_for("post.post", urlID=url_id)), 301

    except sqlite3.Error as e:
        Log.error(f"Database error while processing like: {e}")
        return redirect(url_for("post.post", urlID=get_post_urlid(post_id)))
    finally:
        connection.close()


def get_post_urlid(post_id):
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    cursor.execute("SELECT urlID FROM posts WHERE id = ?", (post_id,))
    result = cursor.fetchone()
    connection.close()
    return result[0] if result else None

