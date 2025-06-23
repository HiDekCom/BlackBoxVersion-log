# check_users.py

import psycopg2

# --- Use the credentials you know work ---
DB_NAME = "master_config"
USER = "patchara_si"
PASSWORD = "Pseg6jH4" # Use the password from your original code
HOST = "61.91.5.28"
PORT = "5432"

print(f"Attempting to connect to database '{DB_NAME}' as user '{USER}'...")

try:
    # Establish the connection
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=USER,
        password=PASSWORD,
        host=HOST,
        port=PORT
    )
    
    print("Connection successful!")
    
    # Create a cursor object
    cur = conn.cursor()
    
    # --- SQL query to get all user roles ---
    # This query selects the names from the system table that stores users
    sql_query = "SELECT rolname FROM pg_roles WHERE rolcanlogin = true;"
    
    cur.execute(sql_query)
    
    # Fetch all the results
    user_list = cur.fetchall()
    
    print("\n--- List of Valid Database Users ---")
    if user_list:
        for user in user_list:
            print(f"- {user[0]}") # user[0] gets the first column from the row
            if user[0] == 'patchara_si':
                print("  (Found patchara_si!)")
    else:
        print("No users found.")
        
    # Close the cursor and connection
    cur.close()
    conn.close()

except Exception as e:
    print(f"\nAn error occurred: {e}")