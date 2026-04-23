"""
Custom tool: osint_rss_scraper
Description: Scrapes RSS feeds and returns the latest articles.
Created by Nova: 2026-04-22 12:57 UTC
"""

def run(arg: str) -> str:
    import requests
    from bs4 import BeautifulSoup
    import xml.etree.ElementTree as ET

    try:
        response = requests.get(arg)
        response.raise_for_status()
        root = ET.fromstring(response.content)

        items = []
        for item in root.findall('.//item'):
            title = item.find('title').text
            link = item.find('link').text
            pub_date = item.find('pubDate').text if item.find('pubDate') is not None else 'N/A'
            items.append({'title': title, 'link': link, 'pub_date': pub_date})

        return str(items)
    except requests.RequestException as e:
        return f'Error fetching RSS feed: {e}'
    except ET.ParseError as e:
        return f'Error parsing XML: {e}'
    except Exception as e:
        return f'An unexpected error occurred: {e}'