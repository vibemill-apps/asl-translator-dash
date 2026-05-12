import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from catalog import ITEMS
import sqlite3
import os

DB_PATH = 'feedback.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS feedback
                 (item_id INTEGER PRIMARY KEY, score REAL)''')
    conn.commit()
    conn.close()

def load_feedback():
    conn = get_db()
    rows = conn.execute('SELECT item_id, score FROM feedback').fetchall()
    conn.close()
    feedback = {row['item_id']: row['score'] for row in rows}
    return feedback

def update_feedback(item_id, thumbs_up):
    conn = get_db()
    existing = conn.execute('SELECT score FROM feedback WHERE item_id=?', (item_id,)).fetchone()
    if existing:
        new_score = existing['score'] + (1 if thumbs_up else -1)
        conn.execute('UPDATE feedback SET score=? WHERE item_id=?', (new_score, item_id))
    else:
        new_score = 1 if thumbs_up else -1
        conn.execute('INSERT INTO feedback (item_id, score) VALUES (?,?)', (item_id, new_score))
    conn.commit()
    conn.close()

# prepare corpus: combine tags and description
corpus = [item['tags'] + [item['description']] for item in ITEMS]  # list of lists
# flatten into strings
corpus_strs = [' '.join(tokens) for tokens in corpus]

vectorizer = TfidfVectorizer()
tfidf_matrix = vectorizer.fit_transform(corpus_strs)

def compute_similarities(user_tags, feedback_boost=True):
    # user_tags is a list of strings
    query = ' '.join(user_tags)
    query_vec = vectorizer.transform([query])
    sims = cosine_similarity(query_vec, tfidf_matrix)[0]  # 1D array
    # apply feedback boost
    if feedback_boost:
        feedback = load_feedback()
        for i, item in enumerate(ITEMS):
            fb = feedback.get(item['id'], 0)
            # boost by 10% per feedback point, capped
            if fb > 0:
                sims[i] *= (1 + min(fb * 0.1, 0.5))
            elif fb < 0:
                sims[i] *= max(1 + fb * 0.1, 0.5)  # reduce up to 50%
    # clip negative to 0
    sims = np.maximum(sims, 0)
    # get sorted indices
    indices = np.argsort(sims)[::-1]
    return indices, sims

def get_top_n(user_tags, n=10):
    indices, sims = compute_similarities(user_tags)
    results = []
    for idx in indices[:n]:
        item = ITEMS[idx]
        explanation = f"You might like {item['title']} because it {item['explanation']}."
        results.append({
            'item': item,
            'score': round(float(sims[idx]), 3),
            'explanation': explanation
        })
    return results

# Pre-defined popular items for empty state
POPULAR_ITEMS = [1, 2, 5, 8, 11]  # IDs of items to show when no input
def get_popular_recommendations():
    results = []
    for pid in POPULAR_ITEMS:
        item = next(i for i in ITEMS if i['id'] == pid)
        results.append({
            'item': item,
            'score': 1.0,  # placeholder
            'explanation': f"This is a popular project in the sign language translation space. {item['explanation']}."
        })
    return results
