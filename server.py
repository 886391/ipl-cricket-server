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
    'Connection': 'keep-alive',
}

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
        
        # Naya method - saare match containers dhundo
        match_containers = soup.find_all('div', class_=lambda c: c and 'cb-col' in c and 'cb-col-100' in c)
        
        for container in match_containers:
            # Team names
            team_divs = container.find_all('div', class_=lambda c: c and 'cb-hmscg-tm-nm' in c)
            if not team_divs:
                continue
                
            match = {}
            
            teams = [t.text.strip() for t in team_divs if t.text.strip()]
            if teams:
                match['teams'] = teams
            
            # Scores
            score_divs = container.find_all('div', class_=lambda c: c and 'cb-hmscg-inn-detls' in c)
            scores = [s.text.strip() for s in score_divs if s.text.strip()]
            if scores:
                match['scores'] = scores
            
            # Match status/title
            status_div = container.find('div', class_=lambda c: c and ('cb-text-live' in c or 
                                                                         'cb-text-complete' in c or 
                                                                         'cb-text-stumps' in c or
                                                                         'cb-text-inprogress' in c))
            if status_div:
                match['status'] = status_div.text.strip()
            
            # Match header
            header = container.find('a', class_=lambda c: c and 'cb-lv-scr-mtch-hdr' in c)
            if header:
                match['title'] = header.text.strip()
                
            if 'teams' in match:
                matches.append(match)
        
        # Agar abhi bhi empty hai toh raw HTML se try karo
        if not matches:
            all_links = soup.find_all('a', href=lambda h: h and '/live-cricket-scores/' in h)
            for link in all_links:
                matches.append({
                    'title': link.text.strip(),
                    'url': 'https://cricbuzz.com' + link['href']
                })
        
        return jsonify({
            'success': True,
            'total': len(matches),
            'matches': matches
        })
        
    except Exception as e:
        return jsonify({
            'success': False, 
            'error': str(e)
        })

@app.route('/debug')
def debug():
    try:
        url = "https://www.cricbuzz.com/cricket-match/live-scores"
        response = requests.get(url, headers=headers, timeout=10)
        # Saari classes dikhao
        soup = BeautifulSoup(response.text, 'html.parser')
        all_divs = soup.find_all('div', class_=True)
        classes = list(set([' '.join(d.get('class', [])) for d in all_divs]))[:50]
        return jsonify({'classes': classes, 'status': response.status_code})
    except Exception as e:
        return jsonify({'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)