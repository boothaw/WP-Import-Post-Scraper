# Complete Guide: Running WordPress Importer Script

## Step 1: Check if Python is Installed
Open your terminal/command prompt and check if Python is installed:

**On Windows:**
```bash
python --version
# or
python3 --version
On Mac/Linux:

bash
Copy
Edit
python3 --version
If Python isn't installed, download it from python.org.

Step 2: Create a Project Directory
Create a folder for your project:

Windows:

bash
Copy
Edit
mkdir wordpress-importer
cd wordpress-importer
Mac/Linux:

bash
Copy
Edit
mkdir wordpress-importer
cd wordpress-importer
Step 3: Save the Script
Create a new file called importer.py in your project folder.

Copy the entire improved script code and paste it into this file.

Save the file.

Alternative using terminal:

bash
Copy
Edit
# Create the file
touch importer.py

# Edit with nano (or use your preferred text editor)
nano importer.py
# Paste the code, then press Ctrl+X, then Y, then Enter to save
Step 4: Install Required Libraries
The script needs several Python libraries. Install them using pip:

Windows:

bash
Copy
Edit
pip install requests readability-lxml beautifulsoup4 lxml
Mac/Linux:

bash
Copy
Edit
pip3 install requests readability-lxml beautifulsoup4 lxml
If you get permission errors on Mac/Linux:

bash
Copy
Edit
pip3 install --user requests readability-lxml beautifulsoup4 lxml
Step 5: Customize Your URLs
Edit the importer.py file to add your specific URLs:

python
Copy
Edit
urls = [
    "https://your-website.com/page1",
    "https://your-website.com/page2",
    "https://your-website.com/page3",
    # Add more URLs as needed
]
Save the file.

Step 6: Run the Script
Make sure you're in the wordpress-importer directory, then run:

Windows:

bash
Copy
Edit
python importer.py
Mac/Linux:

bash
Copy
Edit
python3 importer.py
Step 7: Monitor the Output
You should see output like this:

yaml
Copy
Edit
🚀 Starting WordPress import script...

📄 Processing 1/4: https://example.com/page1
✅ Successfully scraped: Page Title
   Content length: 2847 characters

📄 Processing 2/4: https://example.com/page2
✅ Successfully scraped: Another Title
   Content length: 1923 characters

🎉 Successfully scraped 4 posts
📝 Added post: Page Title (2847 chars)
📝 Added post: Another Title (1923 chars)
✅ WXR file saved as wordpress_import.xml
📊 Total posts exported: 4

✨ Import complete! Upload wordpress_import.xml to WordPress.
Step 8: Import to WordPress
The script creates a file called wordpress_import.xml in your project folder.

In your WordPress admin panel, go to Tools → Import.

Choose WordPress importer (install it if needed).

Upload the wordpress_import.xml file.

Follow the import wizard to complete the process.

Troubleshooting Common Issues
"Python not found"

Make sure Python is installed and added to your PATH.

Try python3 instead of python.

"pip not found"

Try pip3 instead of pip.

On some systems: python -m pip install or python3 -m pip install.

"Permission denied"

On Mac/Linux: Add sudo before the pip command.

Or use --user flag: pip3 install --user package-name.

"Module not found" errors

Make sure all packages installed successfully.

Try running the pip install command again.

Script runs but no content extracted

Check the URLs are accessible in your browser.

Some sites may block automated requests.

Look for warning messages in the output.

Need to modify the script?

Edit importer.py with any text editor.

Common changes: URLs list, output filename, author info.

Quick Reference Commands
bash
Copy
Edit
# Navigate to project folder
cd wordpress-importer

# Install dependencies
pip3 install requests readability-lxml beautifulsoup4 lxml

# Run the script
python3 importer.py

# Check what files were created
ls -la
# or on Windows:
dir
