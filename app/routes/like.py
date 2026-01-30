import sqlite3
from datetime import datetime

from flask import (
    Blueprint,
    jsonify,
    request,
    session,
)
from settings import Settings
from utils.addPoints import addPoints
from utils.log import Log
from utils.time import currentTimeStamp

likeBlueprint = Blueprint("like", __name__)


@likeBlueprint.route("/like", methods=["POST"])
def like():
    """
    This function handles the like route.

    It allows a user to like or unlike a post.
    If a user likes a post, they will earn 1 point, but can only earn up to 5 points per day from likes.
    If a user has already liked a post, they can unlike it.

    Returns:
    JSON response with the updated like count and like status.
    """
    if "userName" not in session:
        return jsonify({"error": "User not logged in"}), 401

    data = request.get_json()
    post_id = data.get("postID")
    user_name = session["userName"]

    if not post_id:
        return jsonify({"error": "Post ID is required"}), 400

    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")
    likes_connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    likes_connection.set_trace_callback(Log.database)
    likes_cursor = likes_connection.cursor()

    # Check if user has already liked this post
    likes_cursor.execute(
        "SELECT id FROM likes WHERE postID = ? AND userName = ?",
        (post_id, user_name)
    )
    existing_like = likes_cursor.fetchone()

    # Get current like count
    likes_cursor.execute("SELECT COUNT(*) FROM likes WHERE postID = ?", (post_id,))
    like_count = likes_cursor.fetchone()[0]

    if existing_like:
        # User has already liked, so unlike the post
        likes_cursor.execute(
            "DELETE FROM likes WHERE postID = ? AND userName = ?",
            (post_id, user_name)
        )
        likes_connection.commit()
        like_count -= 1
        is_liked = False
        Log.success(f'User: "{user_name}" unliked post: "{post_id}"')
    else:
        # User hasn't liked yet, so like the post
        likes_cursor.execute(
            "INSERT INTO likes (postID, userName, timeStamp) VALUES (?, ?, ?)",
            (post_id, user_name, currentTimeStamp())
        )
        likes_connection.commit()
        like_count += 1
        is_liked = True
        Log.success(f'User: "{user_name}" liked post: "{post_id}"')

        # Award points for liking (1 point per like, max 5 per day)
        today = datetime.now().strftime("%Y-%m-%d")
        
        Log.database(f"Connecting to '{Settings.DB_POINTS_HISTORY_ROOT}' database")
        points_connection = sqlite3.connect(Settings.DB_POINTS_HISTORY_ROOT)
        points_connection.set_trace_callback(Log.database)
        points_cursor = points_connection.cursor()
        
        # Check how many points the user has earned from likes today
        points_cursor.execute(
            "SELECT SUM(points) FROM pointsHistory WHERE userName = ? AND date = ?",
            (user_name, today)
        )
        today_points = points_cursor.fetchone()[0] or 0
        
        # Check if user has already earned points from liking this specific post
        points_cursor.execute(
            "SELECT id FROM pointsHistory WHERE userName = ? AND postID = ? AND points > 0",
            (user_name, post_id)
        )
        already_earned_for_post = points_cursor.fetchone()
        
        # Award points if user hasn't reached daily limit and hasn't already earned for this post
        if today_points < 5 and not already_earned_for_post:
            addPoints(1, user_name)
            
            # Record the points earned
            points_cursor.execute(
                "INSERT INTO pointsHistory (userName, postID, points, date, timeStamp) VALUES (?, ?, ?, ?, ?)",
                (user_name, post_id, 1, today, currentTimeStamp())
            )
            points_connection.commit()
            Log.success(f'User: "{user_name}" earned 1 point for liking post: "{post_id}"')
        
        points_connection.close()

    likes_connection.close()

    return jsonify({
        "likeCount": like_count,
        "isLiked": is_liked
    })


@likeBlueprint.route("/like/status", methods=["GET"])
def like_status():
    """
    This function returns the like status and count for a post.

    Returns:
    JSON response with the like count and whether the current user has liked the post.
    """
    post_id = request.args.get("postID")
    
    if not post_id:
        return jsonify({"error": "Post ID is required"}), 400

    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")
    connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    # Get like count
    cursor.execute("SELECT COUNT(*) FROM likes WHERE postID = ?", (post_id,))
    like_count = cursor.fetchone()[0]

    # Check if current user has liked this post
    is_liked = False
    if "userName" in session:
        user_name = session["userName"]
        cursor.execute(
            "SELECT id FROM likes WHERE postID = ? AND userName = ?",
            (post_id, user_name)
        )
        is_liked = cursor.fetchone() is not None

    connection.close()

    return jsonify({
        "likeCount": like_count,
        "isLiked": is_liked
    })