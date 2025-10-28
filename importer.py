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
SITE_URL = "https://www.ndsanimalhospital.com"  # Used for stripping internal links
OUTPUT_FILE = "wordpress_import.xml"

# ---------- SAMPLE INPUT ----------
urls = [
"https://cccvetservice.com/respiratory-monitoring-at-home/",
"https://cccvetservice.com/anatomy-of-the-cough/",
]

parsed_site = urlparse(SITE_URL).netloc.lower()

# ---------- EXTRACT SLUG FROM URL ----------
def extract_slug_from_url(url):
    """Extract the slug (last part of path) from URL"""
    parsed = urlparse(url)
    path = parsed.path.strip('/')
    
    if not path:
        return None
    
    # Get the last segment of the path
    slug = path.split('/')[-1]
    
    # Clean the slug (remove any query params or fragments that might have been included)
    slug = slug.split('?')[0].split('#')[0]
    
    return slug if slug else None

# ---------- SCRAPE ARTICLES ----------
def scrape_article(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status()

        # Extract slug from URL
        slug = extract_slug_from_url(url)
        if not slug:
            print(f"⚠️  Warning: Could not extract slug from {url}")
            slug = "untitled-post"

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
        print(f"   Slug: {slug}")
        print(f"   Content length: {len(content_html)} characters")

        return {
            "title": title.strip(),
            "content": content_html,
            "date": publish_date.strftime("%Y-%m-%d %H:%M:%S"),
            "url": url,
            "slug": slug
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
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_name").text = post["slug"]
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_type").text = "post"
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}status").text = "publish"

        # Content
        content_encoded = ET.SubElement(item, "{http://purl.org/rss/1.0/modules/content/}encoded")
        content_encoded.text = ET.CDATA(post["content"])

        print(f"📝 Added post: {post['title']} (slug: {post['slug']}, {len(post['content'])} chars)")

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