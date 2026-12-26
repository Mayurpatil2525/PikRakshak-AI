import hashlib
import hmac
import os
import sqlite3
from contextlib import closing

import streamlit as st

DB = "users.db"


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt BLOB, hash BLOB)")
        return con.execute(sql, args).fetchone()


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def register(name, password):
    salt = os.urandom(16)
    try:
        query("INSERT INTO users VALUES (?, ?, ?)", (name, salt, digest(password, salt)))
        return True
    except sqlite3.IntegrityError:
        return False


def verify(name, password):
    row = query("SELECT salt, hash FROM users WHERE name = ?", (name,))
    return bool(row) and hmac.compare_digest(row[1], digest(password, row[0]))


def require_login():
    if "user" in st.session_state:
        st.sidebar.write(f"Logged in as **{st.session_state.user}**")
        if st.sidebar.button("Log out"):
            del st.session_state.user
            st.rerun()
        return

    st.title("PikRakshak AI")
    mode = st.radio("Account", ["Log in", "Create account"], horizontal=True)
    name = st.text_input("Username").strip().lower()
    password = st.text_input("Password", type="password")

    if st.button(mode, type="primary"):
        if not name or len(password) < 6:
            st.error("Enter a username and a password of at least 6 characters.")
        elif mode == "Create account":
            if register(name, password):
                st.success("Account created. Choose Log in to continue.")
            else:
                st.error("That username is taken. Try another one.")
        elif verify(name, password):
            st.session_state.user = name
            st.rerun()
        else:
            st.error("Wrong username or password.")
    st.stop()
