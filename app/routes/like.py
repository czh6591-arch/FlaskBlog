from flask import Blueprint, make_response, request, session

from utils.addPoints import addPoints
from utils.likeManager import getLikeCount, isUserLikedPost, toggleLike
from utils.log import Log

likeBlueprint = Blueprint("like", __name__)


@likeBlueprint.route("/api/v1/like", methods=["POST"])
def togglePostLike():
    """
    Toggle the like status for a post.
    
    This API allows logged-in users to like or unlike a post.
    It also handles points:
    - Users earn 1 point per like
    - Maximum 5 points per day from likes
    - No points for re-liking the same post
    
    Request Data (JSON):
        `postID (int)`: ID of the post to like/unlike
        
    Returns:
        `200 OK`: Successfully toggled like status
            - isLiked (bool): New like status
            - likeCount (int): Updated like count
            - earnedPoint (bool): Whether user earned a point
            - message (str): Status message
        `401 Unauthorized`: User not logged in
        `400 Bad Request`: Missing postID
        `405 Method Not Allowed`: Invalid HTTP method
    """
    if request.method == "POST":
        if "userName" not in session:
            return make_response(
                {
                    "message": "User not logged in",
                    "error": "Authentication required",
                },
                401,
            )

        likeData = request.json
        postID = likeData.get("postID")

        if not postID:
            return make_response(
                {
                    "message": "Missing postID",
                    "error": "postID is required",
                },
                400,
            )

        userName = session["userName"]
        isLiked, likeCount, earnedPoint = toggleLike(userName, postID)

        if earnedPoint:
            addPoints(1, userName)
            Log.success(f'User: "{userName}" earned 1 point from liking post')

        return make_response(
            {
                "isLiked": isLiked,
                "likeCount": likeCount,
                "earnedPoint": earnedPoint,
                "message": "Success" if isLiked else "Unliked",
            },
            200,
        )
    else:
        return make_response({"message": "Method not allowed"}, 405)


@likeBlueprint.route("/api/v1/like/status", methods=["GET"])
def getLikeStatus():
    """
    Get the like status and count for a post.
    
    Request Data (Query Parameters):
        `postID (int)`: ID of the post
        
    Returns:
        `200 OK`: Successfully retrieved status
            - isLiked (bool): Whether current user has liked the post
            - likeCount (int): Total number of likes
        `400 Bad Request`: Missing postID
    """
    postID = request.args.get("postID", type=int)

    if not postID:
        return make_response(
            {
                "message": "Missing postID",
                "error": "postID is required",
            },
            400,
        )

    likeCount = getLikeCount(postID)
    isLiked = False

    if "userName" in session:
        isLiked = isUserLikedPost(session["userName"], postID)

    return make_response(
        {
            "isLiked": isLiked,
            "likeCount": likeCount,
        },
        200,
    )
