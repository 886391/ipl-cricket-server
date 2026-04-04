from flask import Flask, jsonify
import requests
from bs4 import BeautifulSoup
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}

IPL_TEAMS = ['CSK', 'MI', 'RCB', 'KKR', 'SRH', 'RR', 'DC', 'PBKS', 'GT', 'LSG']

def is_ipl_match(title):
    title_upper = title.upper()
    count = sum(1 for team in IPL_TEAMS if team in title_upper)
    return count >= 2

@app.route('/')
def home():
    return jsonify({'status': 'IPL Server Running!'})

# ← YAHAN ADD KARO NAYA DEBUG ROUTE
@app.route('/debug')
def debug():
    try:
        url = "https://www.cricbuzz.com/live-cricket-scores/149699/rr-vs-gt-9th-match-indian-premier-league-2026"
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        all_classes = []
        for tag in soup.find_all(['div', 'span'], class_=True):
            for c in tag.get('class', []):
                if any(x in c for x in ['score', 'scr', 'run', 'inn', 'bat', 'tm', 'min']):
                    all_classes.append({'class': c, 'text': tag.text.strip()[:50]})
        
        return jsonify({'classes': all_classes[:50]})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/live-scores')
def live_scores():
    try:
        url = "https://www.cricbuzz.com/cricket-match/live-scores"
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        matches = []
        all_links = soup.find_all('a', href=lambda h: h and '/live-cricket-scores/' in h)

        seen = set()
        for link in all_links:
            href = link['href']
            if href in seen:
                continue
            seen.add(href)

            title = link.text.strip()
            if not title:
                continue

            if not is_ipl_match(title):
                continue

            match_url = 'https://www.cricbuzz.com' + href

            try:
                match_resp = requests.get(match_url, headers=headers, timeout=8)
                match_soup = BeautifulSoup(match_resp.text, 'html.parser')

                # Score scrape - multiple methods
                scores = []

                # Method 1 - min-w-[60px] class (Cricbuzz new structure)
                all_tags = match_soup.find_all(True, class_=True)
                score_texts = []
                for tag in all_tags:
                    classes = ' '.join(tag.get('class', []))
                    if 'min-w-[60px]' in classes:
                        text = tag.text.strip()
                        if text and text not in ['', 'VS', 'vs']:
                            score_texts.append(text)

                # Team names aur scores alag karo
                team_codes = ['CSK', 'MI', 'RCB', 'KKR', 'SRH', 'RR', 'DC', 'PBKS', 'GT', 'LSG']
                for text in score_texts:
                    text_upper = text.upper()
                    is_team = any(tc in text_upper for tc in team_codes)
                    has_digit = any(char.isdigit() for char in text)
                    if has_digit and not is_team:
                        scores.append({'team': '', 'score': text})

                # Method 2 - text-cbItmBkgDark fallback
                if not scores:
                    live_divs = match_soup.find_all(class_=lambda c: c and 'text-cbItmBkgDark' in c)
                    for div in live_divs[:4]:
                        text = div.text.strip()
                        if text and any(char.isdigit() for char in text):
                            scores.append({'team': '', 'score': text})

                # Venue scrape
                venue = ''
                venue_links = match_soup.find_all('a', class_=lambda c: c and 'cb-nav-subhdr' in c)
                for v in venue_links:
                    text = v.text.strip()
                    if text and len(text) > 5:
                        venue = text
                        break

                if not venue:
                    meta = match_soup.find('meta', {'name': 'description'})
                    if meta:
                        content = meta.get('content', '')
                        if ' at ' in content:
                            venue = content.split(' at ')[-1].split('.')[0].strip()

                parts = title.split(' - ')
                teams_part = parts[0].strip()

                matches.append({
                    'title': title,
                    'url': match_url,
                    'teams_str': teams_part,
                    'scores': scores,
                    'status': status,
                    'venue': venue
                })

            except Exception:
                parts = title.split(' - ')
                matches.append({
                    'title': title,
                    'url': match_url,
                    'teams_str': parts[0].strip(),
                    'scores': [],
                    'status': parts[1].strip() if len(parts) > 1 else '',
                    'venue': ''
                })

        return jsonify({
            'success': True,
            'total': len(matches),
            'matches': matches
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
