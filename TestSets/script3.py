import sqlite3

conn = sqlite3.connect("test.db")
cursor = conn.cursor()

# ---------------------------
# Fake user inputs
# ---------------------------
member_name = "alice"
member_id = "10"
file_name = "report.pdf"
file_id = "55"
flower_name = "rose"
flower_id = "3"
email = "alice@example.com"
amount = "99.99"
log_id = "777"
search = "summer"
password = "pass123"

# ---------------------------
# SAFE QUERIES
# ---------------------------

# 1 - members safe login
cursor.execute(
    "SELECT * FROM members WHERE name = ? AND password = ?",
    (member_name, password)
)

# 2 - files safe insert
cursor.execute(
    "INSERT INTO files(name, file_id) VALUES(?, ?)",
    (file_name, file_id)
)

# 3 - flowers safe update
cursor.execute(
    "UPDATE flowers SET name = ? WHERE id = ?",
    (flower_name, flower_id)
)

# 4 - payments safe delete
cursor.execute(
    "DELETE FROM payments WHERE id = ?",
    (member_id,)
)

# 5 - logs safe select
query = "SELECT * FROM logs WHERE log_id = ?"
cursor.execute(query, (log_id,))


# ---------------------------
# ❌ UNSAFE QUERIES (SQLi)
# ---------------------------

# 6 - members concat
cursor.execute("SELECT * FROM members WHERE name = '" + member_name + "'")

# 7 - members multi concat
cursor.execute(
    "SELECT * FROM members WHERE name = '" + member_name +
    "' AND password = '" + password + "'"
)

# 8 - files f-string
cursor.execute(f"SELECT * FROM files WHERE file_id = '{file_id}'")

# 9 - flowers f-string numeric injection
cursor.execute(f"DELETE FROM flowers WHERE id = {flower_id}")

# 10 - logs format injection
cursor.execute("SELECT * FROM logs WHERE log_id = '{}'".format(log_id))

# 11 - payments format multi
cursor.execute(
    "SELECT * FROM payments WHERE id = '{}' AND amount = '{}'".format(
        member_id, amount
    )
)

# 12 - insert concat (files)
cursor.execute(
    "INSERT INTO files(name, file_id) VALUES('" + file_name + "', '" + file_id + "')"
)

# 13 - dynamic table injection (flowers)
table = "flowers"
cursor.execute(f"SELECT * FROM {table} WHERE name = '{flower_name}'")

# 14 - logs concat assignment first
query = "SELECT * FROM logs WHERE log_id = '" + log_id + "'"
cursor.execute(query)

# 15 - members LIKE injection
cursor.execute("SELECT * FROM members WHERE name LIKE '%" + search + "%'")

# 16 - files unsafe update
cursor.execute(
    "UPDATE files SET name = '" + file_name + "' WHERE file_id = '" + file_id + "'"
)

# 17 - payments unsafe delete
cursor.execute("DELETE FROM payments WHERE id = " + member_id)

# 18 - flowers unsafe select
cursor.execute(f"SELECT * FROM flowers WHERE name = '{flower_name}'")


# ---------------------------
# ⚠️ EDGE CASES
# ---------------------------

# 19 - nested execute safe
cursor.execute(cursor.execute(
    "SELECT * FROM members WHERE name = ?",
    (member_name,)
))

# 20 - nested execute unsafe
cursor.execute(
    cursor.execute("SELECT * FROM files WHERE file_id = '" + file_id + "'")
)

# 21 - eval SQL execution (very unsafe)
eval("cursor.execute('SELECT * FROM members')")

# 22 - partially safe query mixing
cursor.execute(
    "SELECT * FROM members WHERE name = ? AND email = '" + email + "'",
    (member_name,)
)

# 23 - string replace SQL building
query = "SELECT * FROM flowers WHERE name = '{}'"
query = query.replace("{}", flower_name)
cursor.execute(query)

# 24 - chained f-string misuse
query = f"SELECT * FROM logs WHERE log_id = '{log_id}'"
cursor.execute(query)

# 25 - mixed concatenation + f-string
query = "SELECT * FROM payments WHERE id = '" + f"{member_id}" + "'"
cursor.execute(query)


# ---------------------------
# CLEANUP
# ---------------------------
conn.commit()
conn.close()