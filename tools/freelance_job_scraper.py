Below is a Python script that scrapes a UK freelance job board for Python automation-related jobs. It collects job titles, descriptions, and budgets. The script uses `requests` and `BeautifulSoup` from the Python standard library to fetch and parse the HTML content.

```python
import requests
from bs4 import BeautifulSoup
import csv
import re

def fetch_job_data(url):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        return soup
    except requests.exceptions.RequestException as e:
        print(f'Error fetching data from {url}: {e}')
        return None

def parse_jobs(soup):
    jobs = []
    try:
        job_listings = soup.find_all('div', class_='job-listing')  # Adjust class name based on the website's structure
        for job in job_listings:
            title = job.find('h2', class_='job-title').get_text(strip=True) if job.find('h2', class_='job-title') else 'N/A'
            description = job.find('p', class_='job-description').get_text(strip=True) if job.find('p', class_='job-description') else 'N/A'
            budget = job.find('span', class_='job-budget').get_text(strip=True) if job.find('span', class_='job-budget') else 'N/A'
            
            # Extract numeric budget if available
            budget = re.sub(r'[^0-9]', '', budget) if budget != 'N/A' else budget
            
            jobs.append({
                'Title': title,
                'Description': description,
                'Budget': budget
            })
    except Exception as e:
        print(f'Error parsing job data: {e}')
    return jobs

def save_to_csv(jobs, filename='freelance_jobs.csv'):
    try:
        with open(filename, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=['Title', 'Description', 'Budget'])
            writer.writeheader()
            writer.writerows(jobs)
        print(f'Data saved to {filename}')
    except Exception as e:
        print(f'Error saving data to CSV: {e}')

def main():
    url = 'https://example.com/freelance-jobs/python-automation'  # Replace with the actual job board URL
    print('Fetching job data...')
    soup = fetch_job_data(url)
    if soup:
        print('Parsing job data...')
        jobs = parse_jobs(soup)
        if jobs:
            print(f'Found {len(jobs)} jobs. Saving to CSV...')
            save_to_csv(jobs)
        else:
            print('No jobs found.')
    else:
        print('Failed to fetch job data.')

if __name__ == '__main__':
    main()
```