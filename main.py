import requests
from lxml import html
import mysql.connector
from mysql.connector import errorcode

# Step 1: Initial connection config (without database)
db_config_no_db = {
    'host': 'localhost',
    'user': 'root',
    'password': 'xbyte'
}

# Final config with database
db_config = {
    **db_config_no_db,
    'database': 'quotes_db'
}

# Step 2: Create database and table if not exists
def initialize_database():
    try:
        conn = mysql.connector.connect(**db_config_no_db)
        cursor = conn.cursor()

        # Create database
        cursor.execute("CREATE DATABASE IF NOT EXISTS quotes_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        print("Database 'quotes_db' ensured.")

        # Connect to new database and create table
        conn.database = 'quotes_db'
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quotes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                quote TEXT NOT NULL,
                author VARCHAR(255) NOT NULL,
                tags TEXT
            );
        """)
        print("Table 'quotes' ensured.")
    except mysql.connector.Error as err:
        print(f"Error during DB init: {err}")
    finally:
        cursor.close()
        conn.close()

# Step 3: Scrape data
def scrape_quotes():
    headers = {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36',
    }
    response = requests.get('https://quotes.toscrape.com/', headers=headers)
    if response.status_code == 200:
        print("Page loaded.")
        tree = html.fromstring(response.text)
        quotes = tree.xpath("//span[@class='text']/text()")
        authors = tree.xpath("//small[@class='author']/text()")
        tag_lists = [div.xpath('.//a[@class="tag"]/text()') for div in tree.xpath('//div[@class="tags"]')]
        return list(zip(quotes, authors, tag_lists))
    else:
        print(f"Failed to load page: {response.status_code}")
        return []

# Step 4: Insert data into MySQL
def insert_into_database(data):
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        for quote, author, tags in data:
            tag_str = '; '.join(tags)
            cursor.execute(
                "INSERT INTO quotes (quote, author, tags) VALUES (%s, %s, %s)",
                (quote, author, tag_str)
            )
        conn.commit()
        print(f"{cursor.rowcount} rows inserted.")
    except mysql.connector.Error as err:
        print(f"MySQL insert error: {err}")
    finally:
        cursor.close()
        conn.close()
        print("MySQL connection closed.")

# Run all
initialize_database()
quote_data = scrape_quotes()
if quote_data:
    insert_into_database(quote_data)

import pandas as pd
df = pd.DataFrame(quote_data, columns=["Quote", "Author", "Tags"])
df['Tags'] = df['Tags'].apply(lambda tags: '; '.join(tags))
df.to_excel("quotes.xlsx", index=True)
print("Data saved to quotes.xlsx")







