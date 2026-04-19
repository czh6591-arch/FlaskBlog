import sqlite3
from datetime import datetime

from settings import Settings
from utils.log import Log
from utils.time import currentTimeStamp


def getLikeCount(postID):
    """
    Get the number of likes for a specific post.
    
    Args:
        postID (int): The ID of the post
        
    Returns:
        int: The number of likes
    """
    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    cursor.execute(
        """select count(*) from likes where postID = ? and isLiked = 1""",
        [(postID)],
    )
    count = cursor.fetchone()[0]
    connection.close()

    return count


def isUserLikedPost(userName, postID):
    """
    Check if a user has liked a specific post.
    
    Args:
        userName (str): The username of the user
        postID (int): The ID of the post
        
    Returns:
        bool: True if user has liked the post, False otherwise
    """
    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    cursor.execute(
        """select isLiked from likes where userName = ? and postID = ?""",
        [(userName), (postID)],
    )
    result = cursor.fetchone()
    connection.close()

    if result is None:
        return False
    return result[0] == 1


def _canEarnPointFromLikeWithCursor(cursor, userName, postID):
    """
    Internal helper function to check if user can earn a point using an existing cursor.
    
    Args:
        cursor: SQLite cursor
        userName (str): The username of the user
        postID (int): The ID of the post
        
    Returns:
        bool: True if user can earn a point, False otherwise
    """
    cursor.execute(
        """select id from likePointsHistory where userName = ? and postID = ?""",
        [(userName), (postID)],
    )
    postHistory = cursor.fetchone()

    if postHistory is not None:
        Log.info(f'User: "{userName}" already earned point from post: "{postID}"')
        return False

    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute(
        """select count(*) from likePointsHistory where userName = ? and date = ?""",
        [(userName), (today)],
    )
    todaysCount = cursor.fetchone()[0]

    if todaysCount >= 5:
        Log.info(f'User: "{userName}" already earned 5 points today')
        return False

    return True


def _recordLikePointWithCursor(cursor, userName, postID):
    """
    Internal helper function to record point using an existing cursor.
    
    Args:
        cursor: SQLite cursor
        userName (str): The username of the user
        postID (int): The ID of the post
    """
    today = datetime.now().strftime("%Y-%m-%d")
    currentTime = currentTimeStamp()

    cursor.execute(
        """insert into likePointsHistory (postID, userName, date, timeStamp) values (?, ?, ?, ?)""",
        [(postID), (userName), (today), (currentTime)],
    )

    Log.success(
        f'User: "{userName}" earned 1 point from liking post: "{postID}"'
    )


def _getLikeCountWithCursor(cursor, postID):
    """
    Internal helper function to get like count using an existing cursor.
    
    Args:
        cursor: SQLite cursor
        postID (int): The ID of the post
        
    Returns:
        int: The number of likes
    """
    cursor.execute(
        """select count(*) from likes where postID = ? and isLiked = 1""",
        [(postID)],
    )
    return cursor.fetchone()[0]


def toggleLike(userName, postID):
    """
    Toggle the like status for a user on a post.
    
    Args:
        userName (str): The username of the user
        postID (int): The ID of the post
        
    Returns:
        tuple: (isLiked: bool, likeCount: int, earnedPoint: bool)
            - isLiked: New like status
            - likeCount: Updated like count
            - earnedPoint: Whether user earned a point from this like
    """
    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    try:
        cursor.execute(
            """select isLiked from likes where userName = ? and postID = ?""",
            [(userName), (postID)],
        )
        result = cursor.fetchone()

        earnedPoint = False
        currentTime = currentTimeStamp()

        if result is None:
            newIsLiked = True
            cursor.execute(
                """insert into likes (postID, userName, isLiked, timeStamp) values (?, ?, ?, ?)""",
                [(postID), (userName), (1), (currentTime)],
            )
            if _canEarnPointFromLikeWithCursor(cursor, userName, postID):
                _recordLikePointWithCursor(cursor, userName, postID)
                earnedPoint = True
        else:
            currentIsLiked = result[0] == 1
            newIsLiked = not currentIsLiked
            cursor.execute(
                """update likes set isLiked = ?, timeStamp = ? where userName = ? and postID = ?""",
                [(1 if newIsLiked else 0), (currentTime), (userName), (postID)],
            )
            if newIsLiked and _canEarnPointFromLikeWithCursor(cursor, userName, postID):
                _recordLikePointWithCursor(cursor, userName, postID)
                earnedPoint = True

        likeCount = _getLikeCountWithCursor(cursor, postID)

        connection.commit()

        Log.success(
            f'User: "{userName}" {"liked" if newIsLiked else "unliked"} post: "{postID}"'
        )

        return newIsLiked, likeCount, earnedPoint
    except Exception as e:
        connection.rollback()
        Log.error(f"Error in toggleLike: {str(e)}")
        raise
    finally:
        connection.close()


def canEarnPointFromLike(userName, postID):
    """
    Check if a user can earn a point from liking a specific post.
    Conditions:
    1. User hasn't earned a point from this post before
    2. User hasn't earned 5 points from likes today
    
    Args:
        userName (str): The username of the user
        postID (int): The ID of the post
        
    Returns:
        bool: True if user can earn a point, False otherwise
    """
    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    result = _canEarnPointFromLikeWithCursor(cursor, userName, postID)
    connection.close()
    return result


def recordLikePoint(userName, postID):
    """
    Record that a user earned a point from liking a post.
    
    Args:
        userName (str): The username of the user
        postID (int): The ID of the post
    """
    Log.database(f"Connecting to '{Settings.DB_LIKES_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_LIKES_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()

    _recordLikePointWithCursor(cursor, userName, postID)
    connection.commit()
    connection.close()
