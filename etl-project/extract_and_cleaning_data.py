import requests

query = "Data Engineer"
url = f"https://openlibrary.org/search.json?q={query.replace(' ', '+')}"

response = requests.get(url)
data = response.json()

data['docs'][:10]