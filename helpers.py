from base64 import b64decode
import configparser
import json
import os
import requests
from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup


def config():
    _config = configparser.ConfigParser()
    _config.read('config.ini')

    return _config['settings']


def get(url, _json=False):
    api_key = config()['ZYTE_API_KEY'].strip()

    api_response = requests.post(
        "https://api.zyte.com/v1/extract",
        auth=(api_key, ""),
        json={
            "url": url, 
            "httpResponseBody": True,
        }
    )
    if not api_response.json().get("httpResponseBody"):
        return get(url, _json)
    
    response: bytes = b64decode(
    api_response.json()["httpResponseBody"])
    
    if _json:
        return json.loads(response)
    
    return BeautifulSoup(response, 'html.parser')


def get_proxy_mode(url, _json=False):
    api_key = config()['ZYTE_API_KEY'].strip()

    response = requests.get(
        url,
        cookies={
            'leafly-location': '%7B%22city%22%3A%22Denver%22%2C%22coordinates%22%3A%7B%22latitude%22%3A39.7392358%2C%22longitude%22%3A-104.990251%7D%2C%22country%22%3A%22United%20States%22%2C%22countryCode%22%3A%22US%22%2C%22county%22%3A%22Denver%20County%22%2C%22formattedLocation%22%3A%22Denver%2C%20CO%22%2C%22geoSlug%22%3A%22denver-co-us%22%2C%22place_id%22%3A%22ChIJzxcfI6qAa4cR1jaKJ_j0jhE%22%2C%22state%22%3A%22Colorado%22%2C%22state_code%22%3A%22CO%22%2C%22street%22%3A%7B%22name%22%3A%22%22%2C%22number%22%3A%22%22%7D%2C%22zip%22%3A%22%22%2C%22country_code%22%3A%22US%22%2C%22formatted_location%22%3A%22Denver%2C%20CO%22%2C%22slug%22%3A%22denver-co-us%22%7D'
        },
        proxies={
            "http": f"http://{api_key}:@api.zyte.com:8011/",
            "https": f"http://{api_key}:@api.zyte.com:8011/",
        },
        verify='zyte-ca.crt' 
    )

    if _json:
        return response.json()
    
    return BeautifulSoup(response.text, 'html.parser')


def build_url(base_url, params):
    """
    Constructs a URL by appending query parameters.

    :param base_url: The base URL (e.g., 'https://example.com/search')
    :param params: A dictionary of query parameters (e.g., {'q': 'python', 'page': 2})
    :return: A full URL with encoded query parameters
    """
    return f"{base_url}?{urlencode(params)}" if params else base_url


def append_to_jsonl(filename, new_data):
    with open(f"{filename}.jsonl", 'a') as file:
        file.write(json.dumps(new_data) + '\n')


def make_valid_json(filename):
    with open(f"{filename}.jsonl", "r") as infile:
        data = [json.loads(line) for line in infile]

    with open(f"{filename}.json", "w") as outfile:
        json.dump(data, outfile, indent=4)


if __name__ == '__main__':
    with open('a.html', 'w') as f:
        f.write(str(get('https://www.leafly.com/dispensaries/colorado/alamo-placita')))