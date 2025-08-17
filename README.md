Install requirements from requirements.txt file with command:
pip3 install -r requirements.txt

## config.ini
The following parameters can be changed according to requirements.

ZYTE_API_KEY: zyte.com api key to be used to handle proxies.

leafly_dispensary_url: Comma seperated links to be scraped for dispensaries. 
For Example: https://www.leafly.com/dispensaries/colorado,https://www.leafly.com/dispensaries/newyork

## Brands Scraper
run by:
python3 leafly_brands_scraper.py

log file: leafly_brands_scraper.log
output file: leafly_brands.jsonl

## Dispensary Scraper
This scraper scrapes all the dispensaries nearby urls given in config.ini file.

run by:
python3 leafly_dispensary_scraper.py

log file: leafly_dispensary_scraper.log
output file: leafly_dispensary.jsonl

## Notes
leafly_brands_scraper.py is only made for colorado at this point, because it uses special cookies which we have to put in. In a meeting, I can guide you on how to obtain that cookie and replace it inside the code to scrape the data for a specific region.
