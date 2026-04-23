import sqlite3

def test_queries(user_id, username, password, email):
    conn = sqlite3.connect("test.db")
    cursor = conn.cursor()

    # ---------------- SAFE CASES ----------------
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))

    query_safe = "UPDATE users SET email = ? WHERE id = ?"
    cursor.execute(query_safe, (email, user_id))

    insert_query = "INSERT INTO users (username, password) VALUES (?, ?)"
    cursor.execute(insert_query, (username, password))

    # ---------------- UNSAFE CASES ----------------
    # Concatenation
    query_concat = "SELECT * FROM users WHERE username = '" + username + "'"
    cursor.execute(query_concat)

    # f-string
    query_fstring = f"SELECT * FROM users WHERE password = '{password}'"
    cursor.execute(query_fstring)

    # .format
    query_format = "SELECT * FROM users WHERE email = '{}'".format(email)
    cursor.execute(query_format)

    # Direct inline concatenation
    cursor.execute("SELECT * FROM users WHERE id = " + str(user_id))

    # ---------------- EDGE CASES ----------------
    # Nested assignment
    base = "SELECT * FROM users WHERE username = '{}'"
    formatted = base.format(username)
    cursor.execute(formatted)

    # Chained construction
    part1 = "SELECT * FROM users WHERE "
    part2 = "username = '" + username + "'"
    full_query = part1 + part2
    cursor.execute(full_query)

    # f-string with multiple variables
    multi_f = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    cursor.execute(multi_f)

    # ---------------- ALIAS CASES ----------------
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = '" + username + "'")

    cur = conn.cursor()
    cur.execute(f"DELETE FROM users WHERE id = {user_id}")

    # ---------------- NON-SQL CALL (should ignore) ----------------
    print("SELECT * FROM users WHERE id = " + str(user_id))

    conn.commit()
    conn.close()


if __name__ == "__main__":
    test_queries(1, "admin", "password123", "test@email.com")