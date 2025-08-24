import os
import time
import json
import requests
from dotenv import load_dotenv
from itertools import product
from requests.exceptions import ReadTimeout, ConnectionError

class GitHubRepoFetcher:
    def __init__(self, token_env="G_TOKEN", output_file="repos.json", max_repos=100000):
        load_dotenv()
        self.token = os.getenv(token_env)
        self.url = "https://api.github.com/graphql"
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.output_file = output_file
        self.max_repos = max_repos
        self.count = 0 
        self.cursor = None
        self._init_file()

        # Define dimensions
        self.languages = ["jupyter notebook","python", "javascript", "java","html","react", "rust", "dart", "go","r","typescript","c", "c++", "c#", "php"]
        self.stars_ranges = ["0..10", "11..50", "51..100", "101..500", "501..1000", "1001..5000", ">5000"]
        self.created_ranges = ["<2023-01-01",
    "2023-01-01..2023-06-30",
    "2023-07-01..2023-12-31",
    "2024-01-01..2024-06-30",
    "2024-07-01..2024-12-31",
    "2025-01-01..2025-06-30"]
        self.used_combinations = set()

        # GraphQL template
        self.query_template = """
        query ($cursor: String) {{
          search(query: "{search_query}", type: REPOSITORY, first: 100, after: $cursor) {{
            pageInfo {{
              endCursor
              hasNextPage
            }}
            nodes {{
              ... on Repository {{
                nameWithOwner
                stargazerCount
                url
                createdAt
                updatedAt
                owner {{
                  login
                }}
              }}
            }}
          }}
        }}
        """

    def _init_file(self):
        if not os.path.exists(self.output_file):
            with open(self.output_file, "w") as f:
                json.dump([], f)

    def run_query(self, search_query, cursor=None):
        variables = {"cursor": cursor}
        query = self.query_template.format(search_query=search_query)

        for attempt in range(5):  # retry up to 5 times
            try:
                response = requests.post(
                    self.url,
                    json={"query": query, "variables": variables},
                    headers=self.headers,
                    timeout=30  # add timeout
                )
                if response.status_code == 200:
                    return response.json()
                else:
                    raise Exception(f"Query failed ({response.status_code}): {response.text}")

            except (ReadTimeout, ConnectionError):
                wait_time = 10 * (attempt + 1)  # backoff: 10s, 20s, 30s...
                print(f"Timeout/connection error. Sleeping {wait_time}s before retry...")
                time.sleep(wait_time)

        raise Exception("Failed after multiple retries due to timeouts.")

    def save_repos(self, repos):
        with open(self.output_file, "r+") as f:
            data = json.load(f)
            data.extend(repos)
            f.seek(0)
            json.dump(data, f, indent=2)

    def generate_combinations(self):
        for combo in product(self.languages, self.stars_ranges, self.created_ranges):
            combo_key = tuple(combo)
            if combo_key not in self.used_combinations:
                self.used_combinations.add(combo_key)
                yield combo

    def fetch_repos(self):
        for language, stars, created in self.generate_combinations():
            search_query = f"is:public language:{language} stars:{stars} created:{created} sort:stars"
            self.cursor = None  

            while True:
                print(f"Fetching: {search_query} | Total saved: {self.count}")
                try:
                    result = self.run_query(search_query, self.cursor)
                except Exception as e:
                    print(f"Error: {e}, sleeping 60s before retry...")
                    time.sleep(60)
                    continue  

                repos = result["data"]["search"]["nodes"]
                page_info = result["data"]["search"]["pageInfo"]

                if not repos:
                    break

                self.save_repos(repos)
                self.count += len(repos)

                if self.count >= self.max_repos:
                    print("Reached maximum repository limit.")
                    return

                if not page_info["hasNextPage"]:
                    break

                self.cursor = page_info["endCursor"]
                time.sleep(1)
