import requests
from lxml import html
import mysql.connector
import pandas as pd
#step 1
# Headers for the request
headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'en-US,en;q=0.9',
        'cache-control': 'max-age=0',
        'priority': 'u=0, i',
        'referer': 'https://www.google.com/',
        'sec-ch-ua': '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'cross-site',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36',
    }
data = []
response = requests.get('https://quotes.toscrape.com/', headers=headers)

#ste 2
# parse data
if response.status_code == 200:
    print("Page loaded.")
    tree = html.fromstring(response.text)
    quotes = tree.xpath("//span[@class='text']/text()")
    authors = tree.xpath("//small[@class='author']/text()")
    tag_lists = [div.xpath('.//a[@class="tag"]/text()') for div in tree.xpath('//div[@class="tags"]')]
    data = list(zip(quotes, authors, tag_lists))
else:
    print(f"Failed to load page: {response.status_code}")
    data = []
print(data)
#step 3
# DB setup (without database)
db_config_no_db = {'host': 'localhost', 'user': 'root', 'password': 'xbyte'}
db_name = 'quotes_db'
db_config = {**db_config_no_db, 'database': db_name}
# Create DB and table
cursor = None
conn = None
try:
    conn = mysql.connector.connect(**db_config_no_db)
    cursor = conn.cursor()

    cursor.execute(f"DROP DATABASE IF EXISTS {db_name};")
    print(f"Database '{db_name}' dropped.")
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name};")
    print(f"Database '{db_name}' ensured.")

    conn.database = db_name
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
    if cursor:
        cursor.close()
    if conn:
        conn.close()
#step 4
# Insert data
cursor = None
conn = None
try:
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor()
    for quote, author, tags in data:
        tag_str = '| '.join(tags)
        cursor.execute(
            "INSERT INTO quotes (quote, author, tags) VALUES (%s, %s, %s)",
            (quote, author, tag_str)
        )
    conn.commit()
    print(f"{cursor.rowcount} rows inserted.")

except mysql.connector.Error as err:
    print(f"MySQL insert error: {err}")
finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()
    print("MySQL connection closed.")


#step 5
# Save to Excel
df = pd.DataFrame(data, columns=["Quote", "Author", "Tags"])
df['Tags'] = df['Tags'].apply(lambda tags: '| '.join(tags))
df.to_excel("quotes.xlsx", index=False)
print("Data saved to quotes.xlsx")
