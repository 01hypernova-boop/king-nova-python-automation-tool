"""
Custom tool: shadow_get_text
Description: Extracts text content from a given URL using BeautifulSoup and requests.
Created by Nova: 2026-04-23 13:57 UTC
"""

def run(arg: str) -> str:
    import requests
    from bs4 import BeautifulSoup

    try:
        response = requests.get(arg)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'lxml')
            text = soup.get_text()
            return text.strip()
        else:
            return f'Failed to retrieve content. Status code: {response.status_code}'
    except Exception as e:
        return str(e)