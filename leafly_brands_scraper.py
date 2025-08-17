import logging
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import helpers

# Set up logging
logging.basicConfig(
    handlers=[
        logging.FileHandler("leafly_brands_scraper.log"),
        logging.StreamHandler()
    ],
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

lock = Lock()


def parse_variants(raw_product):
    try:
        raw_variants = [
            raw_variant['details'].get('variants')
            for raw_variant in raw_product['props']['pageProps']['fulfillmentResponse']
            if raw_variant.get('details') and raw_variant['details'].get('variants')
        ]
        if raw_variants:
            raw_variants = raw_variants[0]
        else:
            return None

        variants = []
        for raw_variant in raw_variants:
            variant = {
                'unit': raw_variant['unit'],
                'price': raw_variant['displayPrice'],
                'quantity': raw_variant['quantity'],
            }
            variants.append(variant)

        return variants
    except Exception as e:
        logger.exception("Error parsing variants")
        return None


def parse_product(url, brand):
    try:
        soup = helpers.get_proxy_mode(url)
        raw_products = helpers.json.loads(soup.select_one('#__NEXT_DATA__').text)

        raw_product = raw_products['props']['pageProps']['product']

        product = {
            'name': raw_product['name'],
            'categories': {
                'parent_categories': raw_product['categoryName'],
                'sub_categories': raw_product['subcategoryName'],
            },
            'description': raw_product['description'],
            'rating': {
                'score': raw_product['avgApprovedPublicReviewRating'],
                'reviews_count': raw_product['countApprovedPublicReviews'],
            },
            'variants': parse_variants(raw_products),
            'image_urls': list(set([img.get('imageUrl') for img in raw_product['photos']])),
            'brand': brand,
        }

        try:
            product['licence_type'] = soup.select_one('[data-testid="brand__fulfillment-options"] .uppercase').get_text(strip=True)
        except Exception:
            logger.debug("License type not found for product: %s", url)

        brand['name'] = raw_product['brand']['name']

        with lock:
            logger.info("Parsed product: %s", product['name'])
            helpers.append_to_jsonl('leafly_brands', product)

    except Exception as e:
        logger.exception("Failed to parse product from URL: %s", url)


def crawl_products(catalog_url, brand):
    try:
        soup = helpers.get_proxy_mode(catalog_url)

        for url in soup.select('[data-testid="brand-product-card"]'):
            full_url = 'https://www.leafly.com' + url.get('href')
            parse_product(full_url, brand)

        next_page = soup.select_one('[aria-label="Next Page"]')
        if next_page:
            next_url = 'https://www.leafly.com' + next_page.get('href')
            logger.info("Following pagination to next catalog page: %s", next_url)
            crawl_products(next_url, brand)

    except Exception as e:
        logger.exception("Failed to crawl products for brand: %s", brand.get('name'))


def parse_brand(url):
    try:
        soup = helpers.get_proxy_mode(url)
        brand = {}

        try:
            brand['logo_url'] = soup.select_one('[name="sailthru.image.full"]').get('content').split('?')[0]
        except Exception:
            logger.debug("No logo found for brand: %s", url)

        try:
            brand['banner_image_urls'] = [
                img.get('data-srcset').split('?')[0]
                for img in soup.select('.slide img') if img.get('data-srcset')
            ]
        except Exception:
            logger.debug("No banner images found for brand: %s", url)

        try:
            brand['name'] = soup.select_one('h1').get('href')
        except Exception:
            logger.warning("Could not parse brand name from: %s", url)

        try:
            brand['description'] = soup.select_one('[data-testid="about-brand"]').get_text(strip=True, separator='\n')
        except Exception:
            logger.debug("No brand description found for: %s", url)

        try:
            brand['website'] = soup.select_one('[data-testid="brand_additional_info__visit_website"]').get('href')
        except Exception:
            logger.debug("No brand website found for: %s", url)

        brand['license_description'] = '\n'.join([
            licence.get_text(strip=True, separator='') for licence in soup.select('[data-testid="brand-license"]')
        ])

        catalog_url = 'https://www.leafly.com' + soup.select_one('a[href*="catalog"]').get('href')

        for i in range(3):
            try:
                crawl_products(catalog_url, brand)
                break
            except Exception:
                logger.warning("Retrying catalog crawl attempt %d for: %s", i + 1, brand.get('name'))

    except Exception as e:
        logger.exception("Failed to parse brand from URL: %s", url)


def main():
    parsed_urls = set()
    logger.info("Starting brand scraper...")

    soup = helpers.get_proxy_mode(f'https://www.leafly.com/brands?page=1')
    try:
        pages = int(soup.select('[aria-label*="Page "]')[-1])
    except: pages = 1

    with ThreadPoolExecutor(max_workers=10) as executor:
        for i in range(1, pages+1):
            try:
                soup = helpers.get_proxy_mode(f'https://www.leafly.com/brands?page={i}')
                for url in soup.select('.grid [href*="/brands/"]'):
                    full_url = f"https://www.leafly.com{url.get('href')}"
                    
                    if full_url in parsed_urls:
                        continue
                    parsed_urls.add(full_url)
                    
                    executor.submit(parse_brand, full_url)

            except Exception:
                logger.exception("Failed to process brand listing page %d", i)

    logger.info("Brand scraper finished.")


if __name__ == '__main__':
    main()
