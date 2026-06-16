import os
import time
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://drs.molaw.gov.pk"
ACTS_URL = "https://drs.molaw.gov.pk/documents?subCategory=Act&pageSize=10&pageNumber="

def scrape_acts(max_pages=1):
    os.makedirs("laws", exist_ok=True)
    print("--- Starting Qanoon Asaan Autonomous Scraper ---")
    
    downloaded_count = 0

    for page_num in range(1, max_pages + 1):
        print(f"\nScanning Page {page_num}...")
        try:
            response = requests.get(f"{ACTS_URL}{page_num}", timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all document links
            links = soup.find_all('a', href=True)
            doc_links = []
            for link in links:
                if "/documents/document-versions?docId=" in link['href']:
                    if link['href'] not in doc_links:
                        doc_links.append(link['href'])
            
            if not doc_links:
                print("No documents found on this page. Stopping.")
                break

            for doc_uri in doc_links:
                time.sleep(2) # Prevent rate-limiting
                
                doc_url = BASE_URL + doc_uri if doc_uri.startswith('/') else doc_uri
                print(f"Visiting document page: {doc_url}")
                
                doc_resp = requests.get(doc_url, timeout=10)
                doc_soup = BeautifulSoup(doc_resp.text, 'html.parser')
                
                # Looking for download links
                pdf_link = None
                for a in doc_soup.find_all('a', href=True):
                    href = a['href']
                    if '.pdf' in href.lower() or 'download' in href.lower():
                        pdf_link = BASE_URL + href if href.startswith('/') else href
                        break
                
                if not pdf_link:
                    # Sometimes it's inside an iframe
                    iframe = doc_soup.find('iframe')
                    if iframe and iframe.has_attr('src'):
                        src = iframe['src']
                        if '.pdf' in src.lower():
                            pdf_link = BASE_URL + src if src.startswith('/') else src

                if pdf_link:
                    print(f"  -> Found PDF! Downloading: {pdf_link}")
                    pdf_resp = requests.get(pdf_link, timeout=15)
                    
                    doc_id = doc_uri.split('docId=')[1].split('&')[0]
                    filename = f"laws/Act_{doc_id}.pdf"
                    
                    with open(filename, 'wb') as f:
                        f.write(pdf_resp.content)
                    
                    print(f"  -> Saved as {filename}")
                    downloaded_count += 1
                else:
                    print("  -> No PDF link found on this page.")
                    
        except Exception as e:
            print(f"Error scraping page {page_num}: {e}")

    print(f"\n✅ Scraping finished! Successfully downloaded {downloaded_count} Acts.")
    print("You can now run 'python ingest_all.py' to upload these to the AI database!")

if __name__ == "__main__":
    # ONLY SCRAPE PAGE 1 (10 Acts max) to test safely.
    # Change max_pages to 175 to scrape everything!
    scrape_acts(max_pages=175)
