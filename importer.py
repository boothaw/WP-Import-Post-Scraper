import requests
from readability import Document
from bs4 import BeautifulSoup
import datetime
import lxml.etree as ET
import re
from urllib.parse import urlparse

# ---------- CONFIG ----------
AUTHOR_NAME = "imported_author"
AUTHOR_LOGIN = "imported_user"
AUTHOR_EMAIL = "imported@example.com"
SITE_URL = "https://cccvetservice.com"  # Used for stripping internal links
OUTPUT_FILE = "wordpress_import.xml"

# ---------- SAMPLE INPUT ----------
urls = [
"https://cccvetservice.com/why-early-cardiac-screenings-can-save-your-pets-life/",
    "https://cccvetservice.com/the-power-of-the-pulse-what-your-pets-pulse-can-reveal-about-their-heart-and-circulation/",
    "https://cccvetservice.com/how-heat-affects-your-dogs-heart-health-and-how-to-protect-them/",
    "https://cccvetservice.com/using-ecgs-to-fine-tune-anesthesia-in-dogs-what-the-latest-research-says/",
    "https://cccvetservice.com/can-cats-get-heartworm-too/",
    "https://cccvetservice.com/how-to-recognize-signs-of-heart-problems-in-your-pet/",
    "https://cccvetservice.com/the-link-between-oral-hygiene-and-your-pets-heart-health/",
    "https://cccvetservice.com/clearing-the-air-secondhand-smokes-impact-on-your-pets-heart/",
    "https://cccvetservice.com/how-kidney-disease-can-affect-your-pets-heart-health/",
    "https://cccvetservice.com/taking-a-breath-palpitations-and-anxiety-in-your-pet/",
    "https://cccvetservice.com/understanding-your-pets-heart-murmur/",
    "https://cccvetservice.com/understanding-the-stages-of-heart-disease-in-cats/",
    "https://cccvetservice.com/cor-triatriatum-a-congenital-heart-condition-in-pets/",
    "https://cccvetservice.com/what-is-pulmonic-stenosis-in-dogs/",
    "https://cccvetservice.com/what-is-atrial-fibrillation-afib-in-pets/",
    "https://cccvetservice.com/senior-pet-heart-care-a-guide-for-owners/",
    "https://cccvetservice.com/should-you-be-worried-about-your-pets-lack-of-energy/",
    "https://cccvetservice.com/heart-valve-disease-in-dogs-and-cats/",
    "https://cccvetservice.com/yes-your-pets-illness-can-lead-to-heart-complications/",
    "https://cccvetservice.com/canine-congestive-heart-failure-management-strategies-for-a-stronger-heartbeat/",
    "https://cccvetservice.com/sweet-dreams-for-a-healthy-heart-why-sleep-matters-for-your-dog/",
    "https://cccvetservice.com/3-heart-problem-warning-signs-to-observe-when-your-pet-is-sleeping/",
    "https://cccvetservice.com/how-your-pets-dental-health-affects-their-heart/",
    "https://cccvetservice.com/heart-healthy-diet-tips-for-dogs-and-cats/",
    "https://cccvetservice.com/heart-to-heart-the-cardiac-comparisons-between-cats-and-humans/",
    "https://cccvetservice.com/walking-your-pet-the-paw-printed-path-to-a-healthy-heart/",
    "https://cccvetservice.com/7-signs-of-heart-disease-in-your-dog/",
    "https://cccvetservice.com/decoding-dilated-cardiomyopathy-dcm-in-dogs-diagnosis-treatment-and-home-monitoring/",
    "https://cccvetservice.com/living-long-and-strong-caring-for-your-pet-with-heart-disease/",
    "https://cccvetservice.com/keep-an-eye-on-your-pets-heart-health-with-alivecor-at-home-monitoring/",
    "https://cccvetservice.com/systolic-anterior-motion-sam-in-cats-what-you-should-know/",
    "https://cccvetservice.com/arvc-in-dogs-and-cats-what-to-know-and-how-to-help/",
    "https://cccvetservice.com/acting-early-to-help-dogs-with-aortic-stenosis/",
    "https://cccvetservice.com/pulmonary-hypertension-in-dogs-understanding-diagnosis-and-treatment/",
    "https://cccvetservice.com/heartworm-harms-dogs-but-we-can-help/",
    "https://cccvetservice.com/veterinary-cardiology-101/",
    "https://cccvetservice.com/anatomy-of-the-cough/",
    "https://cccvetservice.com/respiratory-monitoring-at-home/"
]

parsed_site = urlparse(SITE_URL).netloc.lower()

# ---------- SCRAPE ARTICLES ----------
def scrape_article(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status()

        # First, try to get title from original HTML before Readability processing
        original_soup = BeautifulSoup(response.text, "html.parser")
        title = None
        
        # Look for h1 in original HTML first
        original_h1 = original_soup.find('h1')
        if original_h1 and original_h1.get_text(strip=True):
            title = original_h1.get_text(strip=True)
        else:
            # If no h1 in original, look for h2 in original
            original_h2 = original_soup.find('h2')
            if original_h2 and original_h2.get_text(strip=True):
                title = original_h2.get_text(strip=True)

        # Process with Readability
        doc = Document(response.text)
        html_content = doc.summary()
        soup = BeautifulSoup(html_content, "html.parser")

        # If we still don't have a title, try from processed content
        if not title:
            title_tag = soup.find('h1')
            if not title_tag or not title_tag.get_text(strip=True):
                title_tag = soup.find('h2')
            
            if title_tag and title_tag.get_text(strip=True):
                title = title_tag.get_text(strip=True)
            else:
                title = doc.title() or "Untitled"

        # Remove script, style, and other unwanted elements
        for unwanted in soup(["script", "style", "nav", "footer", "header", "aside"]):
            unwanted.decompose()

        # Define allowed tags
        allowed_tags = {
            "p", "h1", "h2", "h3", "h4", "h5", "h6",
            "ul", "ol", "li", "strong", "b", "em", "i",
            "a", "blockquote", "br", "span", "div",
            "table", "tr", "td", "th", "thead", "tbody"
        }

        def is_phone_or_email_link(href):
            """Check if link is a phone number or email"""
            if not href:
                return False
            href = href.lower()
            return href.startswith('tel:') or href.startswith('mailto:')

        def clean_content(element):
            if element.name and element.name not in allowed_tags:
                element.unwrap()

            if element.name:
                allowed_attrs = {
                    'a': ['href', 'title', 'target'],
                    'blockquote': ['cite']
                }
                if element.name in allowed_attrs:
                    attrs_to_keep = {k: v for k, v in element.attrs.items()
                                    if k in allowed_attrs[element.name]}
                    element.attrs.clear()
                    element.attrs.update(attrs_to_keep)
                else:
                    element.attrs.clear()

                # Handle links
                if element.name == "a" and "href" in element.attrs:
                    link = element['href']
                    parsed_link = urlparse(link)
                    
                    # Remove internal links
                    if (parsed_link.netloc and parsed_link.netloc.lower() == parsed_site) or (link.startswith("/")):
                        element.unwrap()
                    else:
                        # Add target="_blank" to external links that aren't phone or email
                        if not is_phone_or_email_link(link):
                            element['target'] = '_blank'

        for element in soup.find_all():
            clean_content(element)

        main_content = soup.find('div') or soup
        content_html = str(main_content)

        # Cleanup
        content_html = re.sub(r'<p>\s*</p>', '', content_html)
        content_html = re.sub(r'<div>\s*</div>', '', content_html)
        content_html = re.sub(r'\s+', ' ', content_html)

        content_soup = BeautifulSoup(content_html, "html.parser")
        if len(content_soup.contents) == 1 and content_soup.contents[0].name == 'div':
            content_html = content_soup.div.decode_contents()

        if not content_html.strip() or len(content_html.strip()) < 50:
            print(f"⚠️  Warning: Very little content extracted from {url}")

        publish_date = datetime.datetime.now()

        print(f"✅ Successfully scraped: {title}")
        print(f"   Content length: {len(content_html)} characters")

        return {
            "title": title.strip(),
            "content": content_html,
            "date": publish_date.strftime("%Y-%m-%d %H:%M:%S"),
            "url": url,
        }

    except Exception as e:
        print(f"❌ Failed to scrape {url}: {e}")
        return None

# ---------- GENERATE WXR ----------
def generate_wxr(posts):
    NSMAP = {
        "content": "http://purl.org/rss/1.0/modules/content/",
        "wfw": "http://wellformedweb.org/CommentAPI/",
        "dc": "http://purl.org/dc/elements/1.1/",
        "wp": "http://wordpress.org/export/1.2/"
    }

    rss = ET.Element("rss", nsmap=NSMAP, version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Imported Site"
    ET.SubElement(channel, "link").text = SITE_URL
    ET.SubElement(channel, "description").text = "Imported posts"
    ET.SubElement(channel, "pubDate").text = datetime.datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")
    ET.SubElement(channel, "language").text = "en"
    ET.SubElement(channel, "generator").text = "Python WXR Exporter"
    ET.SubElement(channel, "{http://wordpress.org/export/1.2/}wxr_version").text = "1.2"

    # Author
    author = ET.SubElement(channel, "{http://wordpress.org/export/1.2/}author")
    ET.SubElement(author, "{http://wordpress.org/export/1.2/}author_id").text = "1"
    ET.SubElement(author, "{http://wordpress.org/export/1.2/}author_login").text = AUTHOR_LOGIN
    ET.SubElement(author, "{http://wordpress.org/export/1.2/}author_email").text = AUTHOR_EMAIL
    ET.SubElement(author, "{http://wordpress.org/export/1.2/}author_display_name").text = AUTHOR_NAME
    ET.SubElement(author, "{http://wordpress.org/export/1.2/}author_first_name").text = ""
    ET.SubElement(author, "{http://wordpress.org/export/1.2/}author_last_name").text = ""

    # Posts
    for i, post in enumerate(posts, start=1):
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = post["title"]
        ET.SubElement(item, "link").text = post["url"]

        try:
            post_date = datetime.datetime.strptime(post["date"], "%Y-%m-%d %H:%M:%S")
            formatted_date = post_date.strftime("%a, %d %b %Y %H:%M:%S +0000")
        except:
            formatted_date = datetime.datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")

        ET.SubElement(item, "pubDate").text = formatted_date
        ET.SubElement(item, "{http://purl.org/dc/elements/1.1/}creator").text = AUTHOR_LOGIN
        ET.SubElement(item, "guid", isPermaLink="false").text = f"post-{i}"

        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_id").text = str(i)
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_date").text = post["date"]
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_date_gmt").text = post["date"]
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_type").text = "post"
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}status").text = "publish"

        # Content
        content_encoded = ET.SubElement(item, "{http://purl.org/rss/1.0/modules/content/}encoded")
        content_encoded.text = ET.CDATA(post["content"])

        print(f"📝 Added post: {post['title']} ({len(post['content'])} chars)")

    tree = ET.ElementTree(rss)
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True, pretty_print=True)
    print(f"✅ WXR file saved as {OUTPUT_FILE}")
    print(f"📊 Total posts exported: {len(posts)}")

# ---------- MAIN ----------
if __name__ == "__main__":
    print("🚀 Starting WordPress import script...")
    scraped_posts = []

    for i, url in enumerate(urls, 1):
        print(f"\n📄 Processing {i}/{len(urls)}: {url}")
        result = scrape_article(url)
        if result:
            scraped_posts.append(result)

    if scraped_posts:
        print(f"\n🎉 Successfully scraped {len(scraped_posts)} posts")
        generate_wxr(scraped_posts)
        print(f"\n✨ Import complete! Upload {OUTPUT_FILE} to WordPress.")
    else:
        print("❌ No posts were successfully scraped.")