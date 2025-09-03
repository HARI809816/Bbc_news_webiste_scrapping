from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time
import pandas as pd
import chromedriver_autoinstaller
from bs4 import BeautifulSoup
import requests

# Auto-install ChromeDriver
chromedriver_autoinstaller.install()

# Headless Chrome setup
chrome_options = Options()
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])

driver = webdriver.Chrome(options=chrome_options)
driver.get("https://www.bbc.com/news")
time.sleep(3)  # allow page to load

# Scroll to load more articles
for _ in range(8):  # increase scroll count
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)

# Parse page HTML with BeautifulSoup
soup = BeautifulSoup(driver.page_source, "html.parser")
driver.quit()

# Collect all possible article links
links = []
for a_tag in soup.select("h2 a, h3 a, a[data-testid='internal-link']"):
    headline = a_tag.get_text(strip=True)
    url = a_tag.get("href", "")

    if len(headline) > 15 and "/news" in url:  # filter out non-news
        if url.startswith("/"):
            url = "https://www.bbc.com" + url
        links.append((headline, url))

print(f"Found {len(links)} candidate articles before deduplication")

# Remove duplicates by URL
links = list(dict.fromkeys(links))
print(f"{len(links)} unique articles to scrape")

# Visit each link and get summary
articles = []
for headline, url in links:
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if resp.status_code != 200:
            continue

        page_soup = BeautifulSoup(resp.text, "html.parser")
        summary_tag = page_soup.select_one("p, div[data-component='summary'], div[data-testid='card-description']")
        summary = summary_tag.get_text(strip=True) if summary_tag else "N/A"

        articles.append({"Headline": headline, "Summary": summary, "URL": url})
        print(f"✅ Scraped: {headline[:50]}...")

        time.sleep(0.5)  # polite delay
    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")

# Save to CSV
df = pd.DataFrame(articles).drop_duplicates(subset=["Headline"])
df.to_csv("bbc_full_headlines_1.csv", index=False, encoding="utf-8")
print(f"✅ Finished! Saved {len(df)} unique headlines to bbc_full_headlines.csv")
