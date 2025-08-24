import psycopg2
import json
import config

class Database:
    def __init__(self):
        self.conn = psycopg2.connect(
            host=config.hostname,
            dbname=config.database,
            user=config.username,
            password=config.pwd,
            port=config.port_id
        )
        self.cur = self.conn.cursor()

    def create_db(self):
        create_script = """
            CREATE TABLE IF NOT EXISTS stars (
                name VARCHAR(800) PRIMARY KEY,
                stargazer_count INT,
                url VARCHAR(300),
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                owner VARCHAR(100)
            );
        """
        self.cur.execute(create_script)
        self.conn.commit()

    def insert_repos(self, json_file="repos.json"):
        insert_script = """
            INSERT INTO stars (name, stargazer_count, url, created_at, updated_at, owner)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (name) DO NOTHING;
        """

        insert_query = """
            INSERT INTO stars (name, stargazer_count, url, created_at, updated_at, owner)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (name) DO UPDATE SET
                stargazer_count = EXCLUDED.stargazer_count,
                url = EXCLUDED.url,
                created_at = EXCLUDED.created_at,
                updated_at = EXCLUDED.updated_at,
                owner = EXCLUDED.owner;
        """

        with open(json_file, "r") as f:
            repos = json.load(f)

        for repo in repos:
            self.cur.execute(insert_script, (
                repo["nameWithOwner"],
                repo["stargazerCount"],
                repo["url"],
                repo["createdAt"],
                repo["updatedAt"],
                repo["owner"]["login"]
            ))

            name = repo["nameWithOwner"]
            stars = repo["stargazerCount"]
            url = repo["url"]
            created_at = repo["createdAt"]
            updated_at = repo["updatedAt"]
            owner = repo["owner"]["login"]

            self.cur.execute(insert_query, (name, stars, url, created_at, updated_at, owner))

        self.conn.commit()

    def close(self):
        if self.cur is not None:
            self.cur.close()
        if self.conn is not None:
            self.conn.close()
