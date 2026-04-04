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

                
                # Method 1 - miniscore
                mini_teams = match_soup.find_all('div', class_=lambda c: c and 'cb-hmscg-tm-nm' in c)
                mini_scores = match_soup.find_all('div', class_=lambda c: c and 'cb-hmscg-inn-detls' in c)

                if mini_teams and mini_scores:
                    for i in range(min(len(mini_teams), len(mini_scores))):
                        team_name = mini_teams[i].text.strip()
                        score_text = mini_scores[i].text.strip()
                        if team_name and score_text:
                            scores.append({'team': team_name, 'score': score_text})

                # Method 2 - livescore strip
                if not scores:
                    bat_teams = match_soup.find_all('div', class_=lambda c: c and 'cb-min-tm' in c)
                    bat_scores = match_soup.find_all('div', class_=lambda c: c and 'cb-min-itm-rw' in c)
                    for i in range(min(len(bat_teams), len(bat_scores))):
                        t = bat_teams[i].text.strip()
                        s = bat_scores[i].text.strip()
                        if t and s:
                            scores.append({'team': t, 'score': s})

                # Method 3 - fallback, koi bhi score text
                if not scores:
                    all_score_spans = match_soup.find_all('span', class_=lambda c: c and 'cb-font-20' in c)
                    for span in all_score_spans[:4]:
                        text = span.text.strip()
                        if text and any(char.isdigit() for char in text):
                            scores.append({'team': '', 'score': text})

                # Status scrape
                status_div = (
                    match_soup.find('div', class_=lambda c: c and 'cb-text-live' in c) or
                    match_soup.find('div', class_=lambda c: c and 'cb-text-complete' in c) or
                    match_soup.find('div', class_=lambda c: c and 'cb-text-stumps' in c) or
                    match_soup.find('div', class_=lambda c: c and 'cb-text-preview' in c) or
                    match_soup.find('div', class_=lambda c: c and 'cb-text-inprogress' in c)
                )
                status = status_div.text.strip() if status_div else ''

                if not status:
                    parts = title.split(' - ')
                    status = parts[1].strip() if len(parts) > 1 else ''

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
