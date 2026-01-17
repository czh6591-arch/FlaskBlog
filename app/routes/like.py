import sqlite3
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request, session
from settings import Settings
from utils.addPoints import addPoints
from utils.log import Log
from utils.time import currentTimeStamp

likeBlueprint = Blueprint("like", __name__)


@likeBlueprint.route("/like/<postID>", methods=["POST"])
def like(postID):
    if "userName" not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 401

    userName = session["userName"]
    today = datetime.now().strftime("%Y-%m-%d")

    Log.database(f"Connecting to '{Settings.DB_ANALYTICS_ROOT}' database")
    connection = sqlite3.connect(Settings.DB_ANALYTICS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    cursor.execute(
        """select id from likes where postID = ? and userName = ?""",
        [(postID), (userName)],
    )
    existing_like = cursor.fetchone()

    if existing_like:
        cursor.execute(
            """delete from likes where postID = ? and userName = ?""",
            [(postID), (userName)],
        )
        connection.commit()

        cursor.execute(
            """select count(*) from likes where postID = ?""",
            [(postID)],
        )
        like_count = cursor.fetchone()[0]

        connection.close()

        Log.info(f'User: "{userName}" unliked post: "{postID}"')

        return jsonify({"success": True, "liked": False, "likeCount": like_count})
    else:
        cursor.execute(
            """insert into likes(postID, userName, timeStamp) values(?, ?, ?)""",
            [(postID), (userName), currentTimeStamp()],
        )
        connection.commit()

        Log.info(f'User: "{userName}" liked post: "{postID}"')

        cursor.execute(
            """select count(*) from likes where postID = ?""",
            [(postID)],
        )
        like_count = cursor.fetchone()[0]

        connection.close()

        points_earned = checkAndAddPointsForLike(userName, postID, today)

        return jsonify({
            "success": True,
            "liked": True,
            "likeCount": like_count,
            "pointsEarned": points_earned
        })


@likeBlueprint.route("/like/status/<postID>", methods=["GET"])
def like_status(postID):
    if "userName" not in session:
        return jsonify({"liked": False, "likeCount": 0}), 200

    userName = session["userName"]

    Log.database(f"Connecting to '{Settings.DB_ANALYTICS_ROOT}' database")
    connection = sqlite3.connect(Settings.DB_ANALYTICS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    cursor.execute(
        """select count(*) from likes where postID = ? and userName = ?""",
        [(postID), (userName)],
    )
    user_liked = cursor.fetchone()[0] > 0

    cursor.execute(
        """select count(*) from likes where postID = ?""",
        [(postID)],
    )
    like_count = cursor.fetchone()[0]

    connection.close()

    return jsonify({"liked": user_liked, "likeCount": like_count})


def checkAndAddPointsForLike(userName, postID, today):
    Log.database(f"Connecting to '{Settings.DB_ANALYTICS_ROOT}' database")
    connection = sqlite3.connect(Settings.DB_ANALYTICS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    cursor.execute(
        """select id from points_history where userName = ? and reason = ? and postID = ?""",
        [(userName), ("like_" + str(postID)), (postID)],
    )
    existing_record = cursor.fetchone()

    if existing_record:
        connection.close()
        return 0

    cursor.execute(
        """select sum(points) from points_history where userName = ? and reason like 'like_%' and date(timeStamp/1000, 'unixepoch') = ?""",
        [(userName), (today)],
    )
    today_like_points = cursor.fetchone()[0] or 0

    if today_like_points >= 5:
        connection.close()
        return 0

    points_to_add = 1
    addPoints(points_to_add, userName)

    cursor.execute(
        """insert into points_history(userName, points, reason, timeStamp) values(?, ?, ?, ?)""",
        [(userName), (points_to_add), ("like_" + str(postID)), currentTimeStamp()],
    )
    connection.commit()
    connection.close()

    Log.info(f'User: "{userName}" earned {points_to_add} points for liking post: "{postID}"')

    return points_to_add