"""Create test database if it doesn't exist"""
import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

password = os.environ.get("DATABASE_PASSWORD", "postgres")
conn = psycopg2.connect(host='localhost', port=5432, user='postgres', password=password)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn.cursor()

cur.execute("SELECT 1 FROM pg_database WHERE datname = 'amazon_agent_test'")
exists = cur.fetchone()

if not exists:
    cur.execute('CREATE DATABASE amazon_agent_test')
    print('Created amazon_agent_test database')
else:
    print('amazon_agent_test already exists')

cur.close()
conn.close()
