"""
Custom tool: freelance_job_scraper
Description: Scrapes freelance job listings from a specified URL and returns the results.
Created by Nova: 2026-04-22 20:06 UTC
"""

def run(arg: str) -> str:
    import sys
    import requests
    from bs4 import BeautifulSoup

    try:
        # Insert the tools directory to the system path
        sys.path.insert(0, './tools')
        
        # Define the URL for scraping
        url = arg.strip()
        
        # Send a GET request to the URL
        response = requests.get(url)
        response.raise_for_status()  # Raise an error for bad status codes
        
        # Parse the HTML content using BeautifulSoup
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find job listings (example: assuming jobs are in <div class='job-listing'>)
        job_listings = soup.find_all('div', class_='job-listing')
        
        # Extract and format the job details
        results = []
        for listing in job_listings:
            title = listing.find('h2').text.strip()
            description = listing.find('p').text.strip()
            results.append({'title': title, 'description': description})
        
        return str(results)
    except Exception as e:
        return f'Error: {str(e)}'