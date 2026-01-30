import sqlite3
from datetime import datetime

from flask import (
    Blueprint,
    jsonify,
    request,
    session,
)
from settings import Settings
from utils.log import Log
from utils.time import currentTimeStamp

likeBlueprint = Blueprint("like", __name__)


def init_likes_db():
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            postID INTEGER NOT NULL,
            userName TEXT NOT NULL,
            timeStamp INTEGER NOT NULL,
            UNIQUE(postID, userName)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS like_points_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            userName TEXT NOT NULL,
            postID INTEGER NOT NULL,
            date TEXT NOT NULL,
            timeStamp INTEGER NOT NULL,
            UNIQUE(userName, postID)
        )
    """)
    connection.commit()
    connection.close()


init_likes_db()


def get_like_count(postID):
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM likes WHERE postID = ?", (postID,))
    count = cursor.fetchone()[0]
    connection.close()
    return count


def has_user_liked(postID, userName):
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM likes WHERE postID = ? AND userName = ?",
        (postID, userName)
    )
    count = cursor.fetchone()[0]
    connection.close()
    return count > 0


def get_daily_like_points(userName):
    today = datetime.now().strftime("%Y-%m-%d")
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM like_points_history WHERE userName = ? AND date = ?",
        (userName, today)
    )
    count = cursor.fetchone()[0]
    connection.close()
    return count


def has_earned_points_for_post(userName, postID):
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM like_points_history WHERE userName = ? AND postID = ?",
        (userName, postID)
    )
    count = cursor.fetchone()[0]
    connection.close()
    return count > 0


@likeBlueprint.route("/api/like/<int:postID>", methods=["POST"])
def toggle_like(postID):
    if "userName" not in session:
        return jsonify({"success": False, "message": "请先登录"}), 401

    userName = session["userName"]
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()

    cursor.execute("SELECT id FROM posts WHERE id = ?", (postID,))
    if not cursor.fetchone():
        connection.close()
        return jsonify({"success": False, "message": "博客不存在"}), 404

    cursor.execute(
        "SELECT id FROM likes WHERE postID = ? AND userName = ?",
        (postID, userName)
    )
    existing_like = cursor.fetchone()

    points_earned = 0

    if existing_like:
        cursor.execute(
            "DELETE FROM likes WHERE postID = ? AND userName = ?",
            (postID, userName)
        )
        action = "unliked"
    else:
        cursor.execute(
            "INSERT INTO likes (postID, userName, timeStamp) VALUES (?, ?, ?)",
            (postID, userName, currentTimeStamp())
        )
        action = "liked"

        if not has_earned_points_for_post(userName, postID):
            daily_points = get_daily_like_points(userName)
            if daily_points < 5:
                today = datetime.now().strftime("%Y-%m-%d")
                cursor.execute(
                    "INSERT INTO like_points_history (userName, postID, date, timeStamp) VALUES (?, ?, ?, ?)",
                    (userName, postID, today, currentTimeStamp())
                )

                users_conn = sqlite3.connect(Settings.DB_USERS_ROOT)
                users_cursor = users_conn.cursor()
                users_cursor.execute(
                    "UPDATE users SET points = points + 1 WHERE userName = ?",
                    (userName,)
                )
                users_conn.commit()
                users_conn.close()
                points_earned = 1

    connection.commit()
    connection.close()

    like_count = get_like_count(postID)
    user_liked = action == "liked"

    Log.success(f'User: "{userName}" {action} post: "{postID}"')

    return jsonify({
        "success": True,
        "likeCount": like_count,
        "userLiked": user_liked,
        "pointsEarned": points_earned
    })


@likeBlueprint.route("/api/like/<int:postID>/status", methods=["GET"])
def get_like_status(postID):
    userName = session.get("userName", None)
    like_count = get_like_count(postID)
    user_liked = has_user_liked(postID, userName) if userName else False

    return jsonify({
        "success": True,
        "likeCount": like_count,
        "userLiked": user_liked
    })
