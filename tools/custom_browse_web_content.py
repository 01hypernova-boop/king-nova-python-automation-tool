"""
Custom tool: browse_web_content
Description: Fetches and parses the content of a given URL.
Created by Nova: 2026-04-23 11:40 UTC
"""

def run(arg: str) -> str:
    import requests
    from bs4 import BeautifulSoup

    try:
        response = requests.get(arg)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        return soup.prettify()
    except requests.RequestException as e:
        return f'Error fetching the URL: {e}'
    except Exception as e:
        return f'An error occurred: {e}'