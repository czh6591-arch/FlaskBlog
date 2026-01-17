import sqlite3
from datetime import datetime, timedelta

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


@likeBlueprint.route("/like/<postID>", methods=["POST"])
def like_post(postID=None):
    """
    This function handles the like functionality.
    Each user can like a post once, and can unlike it later.
    """
    
    if "userName" not in session:
        return jsonify({"success": False, "message": "Please login first"}), 401
    
    if not postID:
        return jsonify({"success": False, "message": "Post ID not provided"}), 400
    
    try:
        postID = int(postID)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid post ID"}), 400
    
    userName = session["userName"]
    
    # Check if user has already liked this post
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    
    cursor.execute(
        "SELECT id, pointsAwarded FROM likes WHERE postID = ? AND userName = ?",
        (postID, userName)
    )
    existing_like = cursor.fetchone()
    
    if existing_like:
        # User has already liked this post, unlike it
        like_id = existing_like[0]
        points_awarded = existing_like[1]
        
        # If points were awarded for this like, subtract them if within 24 hours
        if points_awarded:
            # Get today's start and end timestamp
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = today_start + timedelta(days=1)
            
            # Check if this like was created today
            cursor.execute("SELECT timeStamp FROM likes WHERE id = ?", (like_id,))
            like_time = cursor.fetchone()
            
            if like_time:
                like_datetime = datetime.fromtimestamp(like_time[0])
                if today_start <= like_datetime < today_end:
                    # Subtract the points
                    cursor.execute(
                        "UPDATE users SET points = points - 1 WHERE userName = ?",
                        (userName,)
                    )
                    Log.info(f"Removed 1 point from {userName} for unliking post {postID}")
        
        # Delete the like record
        cursor.execute("DELETE FROM likes WHERE id = ?", (like_id,))
        
        # Decrement like count on post
        cursor.execute("UPDATE posts SET likes = likes - 1 WHERE id = ?", (postID,))
        
        # If points were awarded for this like, subtract them if within 24 hours
        if points_awarded:
            # Get today's start and end timestamp
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = today_start + timedelta(days=1)
            
            # Check if this like was created today
            cursor.execute("SELECT timeStamp FROM likes WHERE id = ?", (like_id,))
            like_time = cursor.fetchone()
            
            if like_time:
                like_datetime = datetime.fromtimestamp(like_time[0])
                if today_start <= like_datetime < today_end:
                    # Subtract the points
                    cursor.execute(
                        "UPDATE users SET points = points - 1 WHERE userName = ?",
                        (userName,)
                    )
                    Log.info(f"Removed 1 point from {userName} for unliking post {postID}")
        
        connection.commit()
        connection.close()
        
        # Get updated like count
        connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
        cursor = connection.cursor()
        cursor.execute("SELECT likes FROM posts WHERE id = ?", (postID,))
        likes = cursor.fetchone()
        connection.close()
        
        like_count = likes[0] if likes else 0
        
        Log.success(f'User: "{userName}" unliked post: "{postID}"')
        return jsonify({
            "success": True, 
            "message": "Post unliked successfully",
            "liked": False,
            "likes": like_count
        })
    else:
        # User hasn't liked this post, add the like
        
        # Check if user has already earned points for liking this post before (any time)
        cursor.execute(
            "SELECT id FROM likes WHERE postID = ? AND userName = ? AND pointsAwarded = 1",
            (postID, userName)
        )
        has_earned_points_before = cursor.fetchone() is not None
        
        # Check if user has already earned max points from likes today
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_start_ts = int(today_start.timestamp())
        
        cursor.execute(
            "SELECT COUNT(*) FROM likes WHERE userName = ? AND timeStamp >= ? AND pointsAwarded = 1",
            (userName, today_start_ts)
        )
        today_likes_with_points = cursor.fetchone()[0]
        
        points_to_award = 0
        if not has_earned_points_before and today_likes_with_points < 5:
            points_to_award = 1
        
        # Insert like record
        cursor.execute(
            "INSERT INTO likes(postID, userName, timeStamp, pointsAwarded) VALUES(?, ?, ?, ?)",
            (postID, userName, currentTimeStamp(), points_to_award)
        )
        
        # Increment like count on post
        cursor.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (postID,))
        
        connection.commit()
        connection.close()
        
        # Add points if applicable
        if points_to_award:
            addPoints(points_to_award, userName)
            Log.success(f'User: "{userName}" earned {points_to_award} point(s) for liking post: "{postID}"')
        
        # Get updated like count
        connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
        cursor = connection.cursor()
        cursor.execute("SELECT likes FROM posts WHERE id = ?", (postID,))
        likes = cursor.fetchone()
        connection.close()
        
        like_count = likes[0] if likes else 0
        
        Log.success(f'User: "{userName}" liked post: "{postID}"')
        return jsonify({
            "success": True, 
            "message": "Post liked successfully",
            "liked": True,
            "likes": like_count
        })


@likeBlueprint.route("/check-like/<postID>", methods=["GET"])
def check_like(postID=None):
    """
    Check if the current user has liked a specific post.
    """
    
    if "userName" not in session:
        return jsonify({"success": False, "liked": False})
    
    if not postID:
        return jsonify({"success": False, "liked": False})
    
    try:
        postID = int(postID)
    except ValueError:
        return jsonify({"success": False, "liked": False})
    
    userName = session["userName"]
    
    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    cursor = connection.cursor()
    
    cursor.execute(
        "SELECT id FROM likes WHERE postID = ? AND userName = ?",
        (postID, userName)
    )
    existing_like = cursor.fetchone()
    connection.close()
    
    return jsonify({"success": True, "liked": existing_like is not None})
