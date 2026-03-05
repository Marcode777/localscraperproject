import re
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, jsonify
from urllib.parse import urljoin, urlparse

app = Flask(__name__)

EMAIL_REGEX = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')

def scrape_emails(url):
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    headers = {
        'User-Agent': 'Mozilla/5.0 (compatible; EmailScraper/1.0)'
    }

    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, 'html.parser')

    # Search in raw text and mailto links
    emails = set(EMAIL_REGEX.findall(response.text))

    # Also pull from mailto: hrefs
    for tag in soup.select('a[href^="mailto:"]'):
        href = tag.get('href', '')
        email = href.replace('mailto:', '').split('?')[0].strip()
        if email:
            emails.add(email)

    # Filter out common false positives (image/file extensions as domains)
    filtered = {
        e for e in emails
        if not re.search(r'\.(png|jpg|jpeg|gif|svg|css|js|woff|ttf)$', e.split('@')[-1], re.I)
    }

    return sorted(filtered)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/scrape', methods=['POST'])
def scrape():
    data = request.get_json()
    url = (data.get('url') or '').strip()
    if not url:
        return jsonify({'error': 'Please enter a URL.'}), 400

    try:
        emails = scrape_emails(url)
        return jsonify({'emails': emails, 'count': len(emails)})
    except requests.exceptions.ConnectionError:
        return jsonify({'error': 'Could not connect to the website. Check the URL and try again.'}), 400
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Request timed out.'}), 408
    except requests.exceptions.HTTPError as e:
        return jsonify({'error': f'HTTP error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
