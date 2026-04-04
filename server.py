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

                # Method 1
                score_divs = match_soup.find_all('div', class_=lambda c: c and 'cb-hmscg-inn-detls' in c)
                team_divs = match_soup.find_all('div', class_=lambda c: c and 'cb-hmscg-tm-nm' in c)

                if score_divs and team_divs:
                    for i, score_div in enumerate(score_divs):
                        score_text = score_div.text.strip()
                        team_name = team_divs[i].text.strip() if i < len(team_divs) else ''
                        if score_text and team_name:
                            scores.append({'team': team_name, 'score': score_text})

                # Method 2
                if not scores:
                    scrd_items = match_soup.find_all('div', class_=lambda c: c and 'cb-scrd-itms' in c)
                    for item in scrd_items[:2]:
                        text = item.text.strip()
                        if text:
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
