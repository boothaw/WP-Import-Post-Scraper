import requests
from readability import Document
from bs4 import BeautifulSoup
import datetime
import lxml.etree as ET
import re

# ---------- CONFIG ----------
AUTHOR_NAME = "imported_author"
AUTHOR_LOGIN = "imported_user"
AUTHOR_EMAIL = "imported@example.com"
SITE_URL = ""  # Leave blank for generic import
OUTPUT_FILE = "wordpress_import.xml"

# ---------- SAMPLE INPUT ----------
urls = [
  "https://www.example.com/introducing-rabbits-to-eachotehr",
  "https://www.example.com/ovarian-cysts-in-guinea-pigs",
]

# ---------- SCRAPE ARTICLES ----------
def scrape_article(url):
    try:
        # Fetch page with headers to avoid blocking
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status()

        # Parse main content using readability
        doc = Document(response.text)
        html_content = doc.summary()
        
        # Get title from readability first, fallback to BeautifulSoup
        title = doc.title() or "Untitled"
        
        # Parse the extracted content
        soup = BeautifulSoup(html_content, "html.parser")
        
        # Clean up the content while preserving structure
        # Remove script, style, and other unwanted elements
        for unwanted in soup(["script", "style", "nav", "footer", "header", "aside"]):
            unwanted.decompose()
        
        # Define allowed tags for WordPress content
        allowed_tags = {
            "p", "h1", "h2", "h3", "h4", "h5", "h6", 
            "ul", "ol", "li", "strong", "b", "em", "i", 
            "a", "img", "blockquote", "br", "span", "div",
            "table", "tr", "td", "th", "thead", "tbody"
        }
        
        # Clean content but preserve allowed formatting
        def clean_content(element):
            if element.name and element.name not in allowed_tags:
                # Convert disallowed tags to their content, preserving inner elements
                element.unwrap()
            
            # Clean up attributes, keeping only essential ones
            if element.name:
                allowed_attrs = {
                    'a': ['href', 'title'],
                    'img': ['src', 'alt', 'width', 'height'],
                    'blockquote': ['cite']
                }
                if element.name in allowed_attrs:
                    # Keep only allowed attributes
                    attrs_to_keep = {k: v for k, v in element.attrs.items() 
                                   if k in allowed_attrs[element.name]}
                    element.attrs.clear()
                    element.attrs.update(attrs_to_keep)
                else:
                    # Remove all attributes for other elements
                    element.attrs.clear()
        
        # Apply cleaning to all elements
        for element in soup.find_all():
            clean_content(element)
        
        # Get the cleaned content
        # If there's a main content area, use that, otherwise use the whole body
        main_content = soup.find('div') or soup
        
        # Convert to string and clean up
        content_html = str(main_content)
        
        # Remove empty paragraphs and clean up whitespace
        content_html = re.sub(r'<p>\s*</p>', '', content_html)
        content_html = re.sub(r'<div>\s*</div>', '', content_html)
        content_html = re.sub(r'\s+', ' ', content_html)
        
        # If content is wrapped in a single div, unwrap it
        content_soup = BeautifulSoup(content_html, "html.parser")
        if len(content_soup.contents) == 1 and content_soup.contents[0].name == 'div':
            content_html = content_soup.div.decode_contents()
        
        # Ensure we have some content
        if not content_html.strip() or len(content_html.strip()) < 50:
            print(f"⚠️  Warning: Very little content extracted from {url}")
            # Fallback: try to get content from original page
            original_soup = BeautifulSoup(response.text, "html.parser")
            # Look for common content containers
            content_selectors = [
                '.content', '.post-content', '.entry-content', 
                '.article-content', 'article', 'main', '.main'
            ]
            
            for selector in content_selectors:
                fallback_content = original_soup.select_one(selector)
                if fallback_content and len(fallback_content.get_text().strip()) > 100:
                    # Clean this content too
                    for unwanted in fallback_content(["script", "style", "nav", "footer", "header", "aside"]):
                        unwanted.decompose()
                    content_html = str(fallback_content)
                    print(f"✅ Used fallback content extraction for {url}")
                    break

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
        "excerpt": "http://wordpress.org/export/1.2/excerpt/",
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
        
        # Format date properly for RSS
        try:
            post_date = datetime.datetime.strptime(post["date"], "%Y-%m-%d %H:%M:%S")
            formatted_date = post_date.strftime("%a, %d %b %Y %H:%M:%S +0000")
        except:
            formatted_date = datetime.datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")
            
        ET.SubElement(item, "pubDate").text = formatted_date
        ET.SubElement(item, "{http://purl.org/dc/elements/1.1/}creator").text = AUTHOR_LOGIN
        ET.SubElement(item, "guid", isPermaLink="false").text = f"post-{i}"

        # WordPress-specific fields
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_id").text = str(i)
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_date").text = post["date"]
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_date_gmt").text = post["date"]
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}post_type").text = "post"
        ET.SubElement(item, "{http://wordpress.org/export/1.2/}status").text = "publish"
        
        # Add excerpt (optional, uses first 150 chars of content)
        excerpt_text = BeautifulSoup(post["content"], "html.parser").get_text()[:150] + "..."
        ET.SubElement(item, "{http://wordpress.org/export/1.2/excerpt/}encoded").text = ET.CDATA(excerpt_text)

        # Content with proper CDATA wrapping
        content_encoded = ET.SubElement(item, "{http://purl.org/rss/1.0/modules/content/}encoded")
        content_encoded.text = ET.CDATA(post["content"])
        
        print(f"📝 Added post: {post['title']} ({len(post['content'])} chars)")

    # Save XML with declaration and pretty print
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