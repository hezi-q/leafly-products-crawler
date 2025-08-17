import logging
from math import ceil
from concurrent.futures import ThreadPoolExecutor
import re
from threading import Lock

import helpers

# Setup logging
logging.basicConfig(
    handlers=[
        logging.FileHandler("leafly_dispensary_scraper.log"),
        logging.StreamHandler()
    ],
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

lock = Lock()
parsed_urls = set()


def parse_dispensary(raw_dispensary):
    raw_dispensary['url'] = raw_dispensary['url'].replace('//', '/')
    if raw_dispensary['url'] in parsed_urls: 
        return
    
    parsed_urls.add(raw_dispensary['url'])
    logger.info("Parsing dispensary: %s", raw_dispensary['url'])

    try:
        soup = helpers.get(raw_dispensary['url'])
    except Exception:
        logger.exception("Failed to fetch dispensary URL: %s", raw_dispensary['url'])
        return

    dispensary = {}

    try:
        dispensary['banner_image_url'] = soup.select_one('[property="og:image"]').get('content')
    except Exception:
        logger.debug("No banner image found for: %s", raw_dispensary['url'])

    try:
        dispensary['logo_url'] = soup.select_one('link[as="image"]').get('href').split('?')[0]
    except Exception:
        logger.debug("No logo image found for: %s", raw_dispensary['url'])

    dispensary['name'] = soup.select_one('h1').get_text(strip=True)

    dispensary['dispensary'] = {}

    try:
        dispensary['description'] = soup.select_one('#about-dispensary h4 + .bg-white').get_text(strip=True)
    except Exception:
        logger.debug("No description found for: %s", raw_dispensary['url'])

    address = raw_dispensary['address']
    try:
        dispensary['dispensary']['address'] = address['streetAddress']
    except: pass
    try:
        dispensary['dispensary']['state'] = address['addressRegion']
    except: pass
    try:
        dispensary['dispensary']['city'] = address['addressLocality']
    except: pass
    try:
        dispensary['dispensary']['country'] = address['addressCountry']
    except: pass
    try:
        dispensary['dispensary']['zip_code'] = address['postalCode']
    except: pass

    dispensary['contact'] = {}
    try:
        dispensary['contact']['email'] = soup.select_one('[href*="mailto:"]').get('href').replace('mailto:', '')
    except: pass
    try:
        dispensary['contact']['phone_number'] = soup.select_one('[href*="tel:"]').get('href').replace('tel:', '')
    except: pass

    try:
        if soup.select('[data-testid="about_dispensary__visit_website"]'):
            dispensary['contact']['website'] = soup.select_one('[data-testid="about_dispensary__visit_website"]').get('href').split('?')[0]
    except Exception:
        logger.debug("No website link for: %s", raw_dispensary['url'])

    reviews = soup.select_one('span:-soup-contains("reviews")')
    if reviews:
        reviews = reviews.get_text(strip=True)

    dispensary['rating'] = {}
    try:
        dispensary['rating']['score'] = reviews.split('(')[1].replace('reviews', '').replace('review', '').replace(')', '')
    except: pass
    try:
        dispensary['rating']['reviews_count'] = reviews.split('(')[0]
    except: pass

    dispensary['license'] = {}

    try:
        if soup.select_one('#about-dispensary:-soup-contains("Recreational")') and soup.select_one('#about-dispensary:-soup-contains("Medical")'):
            dispensary['license']['license_type'] = 'Recreational and Medical'
        elif soup.select_one('#about-dispensary:-soup-contains("Recreational")'):
            dispensary['license']['license_type'] = 'Recreational'
        elif soup.select_one('#about-dispensary:-soup-contains("Medical")'):
            dispensary['license']['license_type'] = 'Medical'
    except Exception:
        logger.debug("Failed to parse license type for: %s", raw_dispensary['url'])

    try:
        dispensary['license']['license_number'] = re.findall(r'"licenseNumber":"(.*?)"', str(soup))[0]
    except Exception:
        logger.debug("No license number found for: %s", raw_dispensary['url'])

    try:
        soup = helpers.get(raw_dispensary['url'] + '/menu')
        raw_dispensary = helpers.json.loads(soup.select_one('#__NEXT_DATA__').text)['props']['pageProps']['menuData']['availableFilters']

        raw_brands = [raw_brand for raw_brand in raw_dispensary if raw_brand['label'] == 'Brands' and raw_brand['label'].strip()]
        if raw_brands:
            dispensary['brands'] = [brand['value'] for brand in raw_brands[0]['values']]
    except Exception:
        logger.debug("Failed to get brand list from menu for: %s", raw_dispensary['url'])

    with lock:
        logger.info("Finished parsing dispensary: %s", dispensary['name'])
        helpers.append_to_jsonl('leafly_dispensary', dispensary)


def parse_cities(url, page=1):
    logger.info("Parsing city page: %s?page=%d", url, page)

    try:
        soup = helpers.get(f'{url}?page={page}')
        raw_dispensaries = helpers.json.loads(soup.select_one('script:-soup-contains("context")').get_text(strip=True))

        with ThreadPoolExecutor(max_workers=20) as executor:
            for raw_dispensary in raw_dispensaries['mainEntity']['itemListElement']:
                executor.submit(parse_dispensary, raw_dispensary)

        if soup.select('[aria-label="Next Page"]'):
            parse_cities(url, page=page + 1)

    except Exception:
        logger.exception("Failed to parse city page: %s?page=%d", url, page)


def crawl_cities():
    _config = helpers.config()
    
    urls = _config['leafly_dispensary_url'].split(',')

    logger.info("Starting crawl for cities")

    for url in urls:
        parse_cities(url)

    logger.info("Finished crawling all cities")


if __name__ == '__main__':
    crawl_cities()
