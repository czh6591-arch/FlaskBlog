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
    Also migrates existing tables:
    - Adds customAvatar column at the end if it doesn't exist
    - Removes UNIQUE constraint from userName (allows duplicate usernames)
    - Ensures column order is correct for compatibility
    
    Correct column order (matches original for compatibility):
    userID, userName, email, password, profilePicture, role, points, timeStamp, isVerified, customAvatar
    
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
        
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        Log.info(f"Current columns: {column_names}")
        
        has_custom_avatar = "customAvatar" in column_names
        
        if not has_custom_avatar:
            Log.info(f'Adding "customAvatar" column to existing users table')
            cursor.execute("""alter table users add column customAvatar BLOB; """)
            connection.commit()
            Log.success(f'Column "customAvatar" added to users table')
            cursor.execute("PRAGMA table_info(users)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
        
        expected_order = [
            "userID", "userName", "email", "password", "profilePicture",
            "role", "points", "timeStamp", "isVerified", "customAvatar"
        ]
        
        column_order_correct = column_names == expected_order[:len(column_names)]
        
        has_unique_username = True
        try:
            cursor.execute("""
                insert into users(userName, email, password, profilePicture, role, points, timeStamp, isVerified)
                values ('test_dup_check', 'test_dup_check@test.com', 'test', 'test', 'user', 0, 0, 'True')
            """)
            cursor.execute("""
                insert into users(userName, email, password, profilePicture, role, points, timeStamp, isVerified)
                values ('test_dup_check', 'test_dup_check2@test.com', 'test', 'test', 'user', 0, 0, 'True')
            """)
            connection.commit()
            cursor.execute("""delete from users where userName = 'test_dup_check'""")
            connection.commit()
            has_unique_username = False
            Log.info(f'UNIQUE constraint on userName already removed')
        except sqlite3.IntegrityError:
            cursor.execute("""delete from users where userName = 'test_dup_check'""")
            connection.commit()
            has_unique_username = True
            Log.info(f'UNIQUE constraint on userName detected')
        
        needs_migration = has_unique_username or not column_order_correct
        
        if needs_migration:
            Log.info(f'Migrating table (has_unique: {has_unique_username}, order_correct: {column_order_correct})')
            
            cursor.execute("""
                create table if not exists Users_new(
                    "userID"    integer not null unique,
                    "userName"  text,
                    "email" text unique,
                    "password"  text,
                    "profilePicture" text,
                    "role"  text,
                    "points"    integer,
                    "timeStamp" integer,
                    "isVerified"    text,
                    "customAvatar" BLOB,
                    primary key("userID" autoincrement)
                );
            """)
            
            cursor.execute("PRAGMA table_info(users)")
            old_columns = [col[1] for col in cursor.fetchall()]
            
            new_columns = [
                "userID", "userName", "email", "password", "profilePicture",
                "role", "points", "timeStamp", "isVerified", "customAvatar"
            ]
            
            select_columns = []
            for col in new_columns:
                if col in old_columns:
                    select_columns.append(col)
                else:
                    select_columns.append("NULL")
            
            select_str = ", ".join(select_columns)
            
            Log.info(f"Migrating data, selecting columns: {select_str}")
            
            cursor.execute(f"""
                insert into Users_new({', '.join(new_columns)})
                select {select_str} from users
            """)
            
            cursor.execute("""drop table users""")
            cursor.execute("""alter table Users_new rename to users""")
            connection.commit()
            Log.success(f'Table migrated successfully')

        connection.close()
    except Exception:
        Log.error(f'Table: "users" not found in "{Settings.DB_USERS_ROOT}"')

        usersTable = """
        create table if not exists Users(
            "userID"    integer not null unique,
            "userName"  text,
            "email" text unique,
            "password"  text,
            "profilePicture" text,
            "role"  text,
            "points"    integer,
            "timeStamp" integer,
            "isVerified"    text,
            "customAvatar" BLOB,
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
