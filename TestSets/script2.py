import sqlite3

conn = sqlite3.connect("test.db")
cursor = conn.cursor()

# Fake user input (simulate real-world input)
username = "user1"
password = "pass1"
user_id = "42"
email = "user@example.com"
price = "19.99"
order_id = "1001"
name = "product1"

# ---------------------------
# ✅ SAFE QUERIES
# ---------------------------

# 1
cursor.execute("SELECT * FROM Users WHERE username = ? AND password = ?", (username, password))

# 2
cursor.execute("INSERT INTO Products(name, price) VALUES(?, ?)", (name, price))

# 3
cursor.execute("DELETE FROM Orders WHERE order_id = ?", (order_id,))

# 4
cursor.execute("UPDATE Users SET email = ? WHERE id = ?", (email, user_id))

# 5
query = "SELECT * FROM Users WHERE username = ?"
cursor.execute(query, (username,))


# ---------------------------
# ❌ UNSAFE QUERIES (SQL INJECTION)
# ---------------------------

# 6 - concatenation
cursor.execute("SELECT * FROM Users WHERE username = '" + username + "'")

# 7 - concatenation (multiple)
cursor.execute("SELECT * FROM Users WHERE username = '" + username + "' AND password = '" + password + "'")

# 8 - f-string
cursor.execute(f"SELECT * FROM Users WHERE username = '{username}'")

# 9 - f-string numeric (still unsafe)
cursor.execute(f"DELETE FROM Orders WHERE order_id = {order_id}")

# 10 - .format()
cursor.execute("SELECT * FROM Users WHERE username = '{}'".format(username))

# 11 - .format() multiple
cursor.execute("SELECT * FROM Users WHERE username = '{}' AND password = '{}'".format(username, password))

# 12 - concatenation insert
cursor.execute("INSERT INTO Products(name, price) VALUES('" + name + "', '" + price + "')")

# 13 - mixed concat
query = "DELETE FROM Orders WHERE order_id = " + order_id
cursor.execute(query)


# ---------------------------
# ⚠️ TRICKY / EDGE CASES
# ---------------------------

# 14 - safe but assigned first
query = "SELECT * FROM Users WHERE username = ?"
cursor.execute(query, (username,))

# 15 - unsafe assigned first
query = "SELECT * FROM Users WHERE username = '" + username + "'"
cursor.execute(query)

# 16 - nested execute (wrong usage, but safe query inside)
cursor.execute(cursor.execute("SELECT * FROM Users WHERE username = ?", (username,)))

# 17 - nested execute with unsafe query
cursor.execute(cursor.execute("SELECT * FROM Users WHERE username = '" + username + "'"))

# 18 - eval (very unsafe, your checker should catch this)
eval("cursor.execute(\"SELECT * FROM Users\")")

# 19 - dynamic table name (unsafe pattern)
table = "Users"
cursor.execute(f"SELECT * FROM {table} WHERE username = '{username}'")

# 20 - partial safe (but still unsafe overall)
cursor.execute("SELECT * FROM Users WHERE username = ? AND password = '" + password + "'", (username,))


# ---------------------------
# CLEANUP
# ---------------------------
conn.commit()
conn.close()