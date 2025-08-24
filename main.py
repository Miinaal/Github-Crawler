from github_api import GitHubRepoFetcher
from database import Database

fetcher = GitHubRepoFetcher()   
fetcher.fetch_repos()

db = Database()
db.create_db()
db.insert_repos("repos.json")
db.close()

print("Data fetching and insertion completed.")
