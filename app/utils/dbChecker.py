"""
This file contains the database schemas for the app.

The database consists of three tables:
1. Users: stores information about the users, including their username, email, password, profile picture, role, points, creation date, creation time, and verification status.
2. Posts: stores information about the posts, including their title, tags, content, author, date, time, views, last edit date, and last edit time.
3. Comments: stores information about the comments, including the post they are associated with, the comment text, the user who wrote the comment, the date, and the time.

This file contains functions to create the tables if they do not already exist, and to ensure that they have the correct structure.
"""

import sqlite3
from os import mkdir
from os.path import exists

from passlib.hash import sha512_crypt as encryption
from settings import Settings
from utils.log import Log
from utils.time import currentTimeStamp


def dbFolder():
    """
    Checks if the database folder exists, and create it if it does not.

    Returns:
        None
    """

    if exists(Settings.DB_FOLDER_ROOT):
        Log.info(f'Database folder: "/{Settings.DB_FOLDER_ROOT}" found')
    else:
        Log.error(f'Database folder: "/{Settings.DB_FOLDER_ROOT}" not found')

        mkdir(Settings.DB_FOLDER_ROOT)

        Log.success(f'Database folder: "/{Settings.DB_FOLDER_ROOT}" created')


def usersTable():
    """
    Checks if the users' table exists in the database, and create it if it does not.
    Checks if default admin is true create an admin user with custom admin account settings if it is.

    Returns:
        None
    """

    if exists(Settings.DB_USERS_ROOT):
        Log.info(f'Users database: "{Settings.DB_USERS_ROOT}" found')
    else:
        Log.error(f'Users database: "{Settings.DB_USERS_ROOT}" not found')

        open(Settings.DB_USERS_ROOT, "x")

        Log.success(f'Users database: "{Settings.DB_USERS_ROOT}" created')
    Log.database(f"Connecting to '{Settings.DB_USERS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_USERS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()
    try:
        cursor.execute("""select userID from users; """).fetchall()

        Log.info(f'Table: "users" found in "{Settings.DB_USERS_ROOT}"')

        connection.close()
    except Exception:
        Log.error(f'Table: "users" not found in "{Settings.DB_USERS_ROOT}"')

        usersTable = """
        create table if not exists Users(
            "userID"    integer not null unique,
            "userName"  text unique,
            "email" text unique,
            "password"  text,
            "profilePicture" text,
            "role"  text,
            "points"    integer,
            "timeStamp" integer,
            "isVerified"    text,
            primary key("userID" autoincrement)
        );"""

        cursor.execute(usersTable)

        if Settings.DEFAULT_ADMIN:
            password = encryption.hash(Settings.DEFAULT_ADMIN_PASSWORD)

            cursor.execute(
                """
                insert into Users(userName,email,password,profilePicture,role,points,timeStamp,isVerified) \
                values(?,?,?,?,?,?,?,?)
                """,
                (
                    Settings.DEFAULT_ADMIN_USERNAME,
                    Settings.DEFAULT_ADMIN_EMAIL,
                    password,
                    Settings.DEFAULT_ADMIN_PROFILE_PICTURE,
                    "admin",
                    Settings.DEFAULT_ADMIN_POINT,
                    currentTimeStamp(),
                    "True",
                ),
            )

            connection.commit()

            Log.success(
                f'Admin: "{Settings.DEFAULT_ADMIN_USERNAME}" added to database as initial admin',
            )

        connection.commit()

        connection.close()

        Log.success(f'Table: "users" created in "{Settings.DB_USERS_ROOT}"')


def postsTable():
    """
    Checks if the posts table exists in the database, and creates it if it does not.

    Returns:
        None
    """

    if exists(Settings.DB_POSTS_ROOT):
        Log.info(f'Posts database: "{Settings.DB_POSTS_ROOT}" found')
    else:
        Log.error(f'Posts database: "{Settings.DB_POSTS_ROOT}" not found')

        open(Settings.DB_POSTS_ROOT, "x")

        Log.success(f'Posts database: "{Settings.DB_POSTS_ROOT}" created')
    Log.database(f"Connecting to '{Settings.DB_POSTS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_POSTS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()
    try:
        cursor.execute("""select id from posts; """).fetchall()

        Log.info(f'Table: "posts" found in "{Settings.DB_POSTS_ROOT}"')

        connection.close()
    except Exception:
        Log.error(f'Table: "posts" not found in "{Settings.DB_POSTS_ROOT}"')

        postsTable = """
        CREATE TABLE "posts" (
            "id"    integer not null unique,
            "title" text not null,
            "tags"  text not null,
            "content"   text not null,
            "banner"    BLOB not null,
            "author"    text not null,
            "views" integer,
            "timeStamp" integer,
            "lastEditTimeStamp" integer,
            "category"  text not null,
            "urlID" TEXT NOT NULL,
            "abstract" text not null default "",
            primary key("id" autoincrement)
        );"""

        cursor.execute(postsTable)

        connection.commit()

        connection.close()

        Log.success(f'Table: "posts" created in "{Settings.DB_POSTS_ROOT}"')


def commentsTable():
    """
    Checks if the comments table exists in the database, and creates it if it does not.

    Returns:
        None
    """

    if exists(Settings.DB_COMMENTS_ROOT):
        Log.info(f'Comments database: "{Settings.DB_COMMENTS_ROOT}" found')
    else:
        Log.error(f'Comments database: "{Settings.DB_COMMENTS_ROOT}" not found')

        open(Settings.DB_COMMENTS_ROOT, "x")

        Log.success(f'Comments database: "{Settings.DB_COMMENTS_ROOT}" created')
    Log.database(f"Connecting to '{Settings.DB_COMMENTS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_COMMENTS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()
    try:
        cursor.execute("""select id from comments; """).fetchall()

        Log.info(f'Table: "comments" found in "{Settings.DB_COMMENTS_ROOT}"')

        connection.close()
    except Exception:
        Log.error(f'Table: "comments" not found in "{Settings.DB_COMMENTS_ROOT}"')

        commentsTable = """
        create table if not exists comments(
            "id"    integer not null,
            "post"  integer,
            "comment"   text,
            "user"  text,
            "timeStamp" integer,
            primary key("id" autoincrement)
        );"""

        cursor.execute(commentsTable)

        connection.commit()

        connection.close()

        Log.success(f'Table: "comments" created in "{Settings.DB_COMMENTS_ROOT}"')


def analyticsTable():
    """
    Checks if the analytics table exists in the database, and creates it if it does not.

    Returns:
        None
    """

    if exists(Settings.DB_ANALYTICS_ROOT):
        Log.info(f'Analytics database: "{Settings.DB_ANALYTICS_ROOT}" found')
    else:
        Log.error(f'Analytics database: "{Settings.DB_ANALYTICS_ROOT}" not found')

        open(Settings.DB_ANALYTICS_ROOT, "x")

        Log.success(f'Analytics database: "{Settings.DB_ANALYTICS_ROOT}" created')
    Log.database(f"Connecting to '{Settings.DB_ANALYTICS_ROOT}' database")

    connection = sqlite3.connect(Settings.DB_ANALYTICS_ROOT)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()
    try:
        cursor.execute("""select id from postsAnalytics; """).fetchall()

        Log.info(f'Table: "postsAnalytics" found in "{Settings.DB_ANALYTICS_ROOT}"')

        connection.close()
    except Exception:
        Log.error(
            f'Table: "postsAnalytics" not found in "{Settings.DB_ANALYTICS_ROOT}"'
        )

        analyticsTable = """
        create table if not exists postsAnalytics(
            "id"    integer not null,
            "postID"  integer,
            "visitorUserName"  text,
            "country" text,
            "os" text,
            "continent" text,
            "timeSpendDuration" int default 0,
            "timeStamp" integer,
            primary key("id" autoincrement)
        );"""

        cursor.execute(analyticsTable)

        connection.commit()

        connection.close()

        Log.success(
            f'Table: "postsAnalytics" created in "{Settings.DB_ANALYTICS_ROOT}"'
        )


def likesTable():
    """
    Checks if the likes table exists in the database, and creates it if it does not.

    Returns:
        None
    """

    likes_db_path = Settings.DB_FOLDER_ROOT + "likes.db"
    
    if exists(likes_db_path):
        Log.info(f'Likes database: "{likes_db_path}" found')
    else:
        Log.error(f'Likes database: "{likes_db_path}" not found')

        open(likes_db_path, "x")

        Log.success(f'Likes database: "{likes_db_path}" created')
    
    Log.database(f"Connecting to '{likes_db_path}' database")

    connection = sqlite3.connect(likes_db_path)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()
    try:
        cursor.execute("""select id from likes; """).fetchall()

        Log.info(f'Table: "likes" found in "{likes_db_path}"')

        connection.close()
    except Exception:
        Log.error(f'Table: "likes" not found in "{likes_db_path}"')

        likesTable = """
        create table if not exists likes(
            "id"    integer not null,
            "postID"  integer not null,
            "userName"  text not null,
            "timeStamp" integer not null,
            primary key("id" autoincrement),
            unique(postID, userName)
        );"""

        cursor.execute(likesTable)

        connection.commit()

        connection.close()

        Log.success(f'Table: "likes" created in "{likes_db_path}"')


def pointsHistoryTable():
    """
    Checks if the pointsHistory table exists in the database, and creates it if it does not.
    This table tracks points earned from likes to enforce daily limits.

    Returns:
        None
    """

    points_history_db_path = Settings.DB_FOLDER_ROOT + "pointsHistory.db"
    
    if exists(points_history_db_path):
        Log.info(f'PointsHistory database: "{points_history_db_path}" found')
    else:
        Log.error(f'PointsHistory database: "{points_history_db_path}" not found')

        open(points_history_db_path, "x")

        Log.success(f'PointsHistory database: "{points_history_db_path}" created')
    
    Log.database(f"Connecting to '{points_history_db_path}' database")

    connection = sqlite3.connect(points_history_db_path)
    connection.set_trace_callback(Log.database)
    cursor = connection.cursor()
    try:
        cursor.execute("""select id from pointsHistory; """).fetchall()

        Log.info(f'Table: "pointsHistory" found in "{points_history_db_path}"')

        connection.close()
    except Exception:
        Log.error(f'Table: "pointsHistory" not found in "{points_history_db_path}"')

        pointsHistoryTable = """
        create table if not exists pointsHistory(
            "id"    integer not null,
            "userName"  text not null,
            "postID"  integer not null,
            "points"  integer not null,
            "date"  text not null,  -- Format: YYYY-MM-DD
            "timeStamp" integer not null,
            primary key("id" autoincrement)
        );"""

        cursor.execute(pointsHistoryTable)

        connection.commit()

        connection.close()

        Log.success(f'Table: "pointsHistory" created in "{points_history_db_path}"')
