import requests
from bs4 import BeautifulSoup
import json
import csv
import time
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse

# --- OBJECTIVE 5 (Partial): Support multiple sources ---
# Define the news sources with their URLs and the specific HTML selectors for parsing.
# For educational purposes, this example uses a highly structured site.
# You will need to inspect the HTML of any actual news site to find its selectors.
NEWS_SOURCES = [
    {
        'name': 'Hacker News (Newest)',
        'url': 'https://news.ycombinator.com/newest',
        'parsing_rules': {
            'container_tag': 'tr',
            'container_class': 'athing',
            'title_tag': 'span',
            'title_class': 'titleline',
            'link_tag': 'a',
            'time_container_selector': 'span.subtext'
        }
    }
]

# --- OBJECTIVE 4: Respect robots.txt / add delays and error handling ---
def can_fetch(url, user_agent="*"):
    """Checks robots.txt for the given URL."""
    parsed_url = urlparse(url)
    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        rp.set_url(base_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception as e:
        print(f"Error checking robots.txt for {url}: {e}")
        return True # Continue if robots.txt cannot be read, but with caution

# --- OBJECTIVE 1: Fetch headlines from a news website with requests + BeautifulSoup ---
# --- OBJECTIVE 4 (Part): Add delays and error handling ---
def fetch_headlines_from_source(source, user_agent="*"):
    """Scrapes news headlines from a single source."""
    url = source['url']
    if not can_fetch(url, user_agent):
        print(f"Scraping '{source['name']}' is disallowed by its robots.txt file.")
        return []

    print(f"Scraping headlines from '{source['name']}'...")
    
    headers = {'User-Agent': user_agent}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        # Raise an exception for HTTP error status codes (like 404 or 500)
        response.raise_for_status() 
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from '{source['name']}': {e}")
        return []

    soup = BeautifulSoup(response.content, 'html.parser')
    headlines = []
    
    # --- OBJECTIVE 2: Parse and display title, URL, and time (if available) ---
    rules = source['parsing_rules']
    
    # For Hacker News, stories are in one 'tr' and metadata is in the next.
    # This structure is unique and demonstrates parsing challenges.
    story_rows = soup.find_all(rules['container_tag'], class_=rules['container_class'])
    
    for story_row in story_rows:
        try:
            # 1. Parse Title and URL
            title_container = story_row.find(rules['title_tag'], class_=rules['title_class'])
            if title_container:
                link = title_container.find(rules['link_tag'])
                if link:
                    title_text = link.get_text(strip=True)
                    url_text = link['href']
                    
                    # Ensure full URL for relative links
                    if url_text.startswith('/'):
                        url_text = f"https://news.ycombinator.com{url_text}"
                    
                    # 2. Parse Time (Metadata is in the next 'tr' row)
                    metadata_row = story_row.find_next_sibling('tr')
                    time_str = "Time not available"
                    if metadata_row:
                        # Use CSS selector for the inner relative-time tag
                        time_container = metadata_row.select_one('span.subtext span.age relative-time')
                        if time_container and 'datetime' in time_container.attrs:
                            time_str = time_container['datetime']
                    
                    # Create article dictionary
                    headlines.append({
                        'title': title_text,
                        'url': url_text,
                        'time': time_str,
                        'source': source['name']
                    })
        except Exception as e:
            # Continue scraping even if one article fails
            print(f"Error parsing article in '{source['name']}': {e}")
            continue
            
    # Add a polite delay after fetching
    time.sleep(2) 
    return headlines

# --- OBJECTIVE 5 (Part): Optionally filter by keyword ---
def filter_headlines(headlines, keyword):
    """Filters headlines containing the specific keyword."""
    if not keyword:
        return headlines
    print(f"Filtering headlines for keyword: '{keyword}'...")
    filtered = [h for h in headlines if keyword.lower() in h['title'].lower()]
    return filtered

# --- OBJECTIVE 3: Save results to JSON ---
def save_to_json(data, filename='news_data.json'):
    """Saves the data list to a JSON file."""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"Successfully saved data to '{filename}'.")
    except Exception as e:
        print(f"Error saving to JSON file: {e}")

# --- OBJECTIVE 3: Save results to CSV ---
def save_to_csv(data, filename='news_data.csv'):
    """Saves the data list to a CSV file."""
    if not data:
        print("No data to save to CSV.")
        return
    keys = data[0].keys()
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(data)
        print(f"Successfully saved data to '{filename}'.")
    except Exception as e:
        print(f"Error saving to CSV file: {e}")

# ==========================================
# Main execution part
# ==========================================
def main():
    print("--- Starting Web Scraper for Headlines Project ---")
    
    # --- Project Configuration ---
    KEYWORD_TO_FILTER = 'AI' # Set your keyword filter here, or leave as ''
    USER_AGENT = "EducationalHeadlineScraper/1.0"
    
    all_scraped_data = []

    # 1. Fetch data from each source
    for source in NEWS_SOURCES:
        source_headlines = fetch_headlines_from_source(source, user_agent=USER_AGENT)
        all_scraped_data.extend(source_headlines)

    if not all_scraped_data:
        print("No data was scraped from any source. Exiting.")
        return

    # 2. Optionally filter by keyword
    filtered_data = filter_headlines(all_scraped_data, KEYWORD_TO_FILTER)

    # 3. Parse and display results
    print(f"\nFound {len(filtered_data)} headlines (keyword: '{KEYWORD_TO_FILTER or 'none'}'):")
    print("-" * 40)
    for idx, article in enumerate(filtered_data):
        print(f"{idx + 1}. Title: {article['title']}")
        print(f"   URL: {article['url']}")
        print(f"   Time: {article['time']}")
        print(f"   Source: {article['source']}")
        print("-" * 20)
    print("-" * 40 + "\n")

    # 4. Save results to JSON or CSV
    print("Choose an output format:")
    print("1. JSON")
    print("2. CSV")
    print("3. Both")
    
    # In a real tool, you could parse this from command line arguments.
    choice = input("Enter choice (1-3): ")
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    json_filename = f"news_headlines_{timestamp}.json"
    csv_filename = f"news_headlines_{timestamp}.csv"

    if choice == '1':
        save_to_json(filtered_data, json_filename)
    elif choice == '2':
        save_to_csv(filtered_data, csv_filename)
    elif choice == '3':
        save_to_json(filtered_data, json_filename)
        save_to_csv(filtered_data, csv_filename)
    else:
        print("Invalid choice. Data not saved.")

    print("\n--- Project complete! ---")

if __name__ == "__main__":
    main()