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
        url = "https://www.cricbuzz.com/api/cricket-match/live-scores"
        resp = requests.get(url, headers=headers, timeout=10)
        data = resp.json()

        matches = []
        for type_match in data.get('typeMatches', []):
            for series_wrapper in type_match.get('seriesMatches', []):
                series = series_wrapper.get('seriesAdWrapper', {})
                series_name = series.get('seriesName', '')
                if 'Indian Premier League' not in series_name:
                    continue
                for match in series.get('matches', []):
                    info = match.get('matchInfo', {})
                    score_data = match.get('matchScore', {})

                    team1 = info.get('team1', {}).get('teamSName', '')
                    team2 = info.get('team2', {}).get('teamSName', '')
                    status = info.get('status', '')
                    venue = info.get('venueInfo', {}).get('ground', '')

                    scores = []
                    t1s = score_data.get('team1Score', {})
                    t2s = score_data.get('team2Score', {})

                    if t1s and t1s.get('inngs1'):
                        inn = t1s['inngs1']
                        scores.append({
                            'team': team1,
                            'score': f"{inn.get('runs',0)}/{inn.get('wickets',0)} ({inn.get('overs',0)} ov)"
                        })
                    if t2s and t2s.get('inngs1'):
                        inn = t2s['inngs1']
                        scores.append({
                            'team': team2,
                            'score': f"{inn.get('runs',0)}/{inn.get('wickets',0)} ({inn.get('overs',0)} ov)"
                        })

                    matches.append({
                        'title': f"{team1} vs {team2}",
                        'url': '',
                        'teams_str': f"{team1} vs {team2}",
                        'scores': scores,
                        'status': status,
                        'venue': venue
                    })

        return jsonify({'success': True, 'total': len(matches), 'matches': matches})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
