import os
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv
from helpers import init_db, get_top_n, get_popular_recommendations, update_feedback

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

init_db()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        user_tags = request.form.getlist('tags')  # from multi-select
        if not user_tags:
            # if no tags selected, treat as empty input
            user_tags = []
        # also get optional text input
        prompt = request.form.get('prompt', '').strip()
        if prompt:
            user_tags.append(prompt)
        if user_tags:
            recommendations = get_top_n(user_tags)
        else:
            recommendations = get_popular_recommendations()
        # store last query in session for regeneration
        session['last_tags'] = user_tags
        return render_template('index.html', recommendations=recommendations, tags=user_tags)
    # GET: show empty state with popular recommendations
    popular = get_popular_recommendations()
    return render_template('index.html', recommendations=popular, tags=[])

@app.route('/feedback', methods=['POST'])
def feedback():
    item_id = request.json.get('item_id')
    thumbs_up = request.json.get('thumbs_up')  # boolean
    if item_id is None or thumbs_up is None:
        return jsonify({'error': 'Invalid request'}), 400
    update_feedback(int(item_id), bool(thumbs_up))
    return jsonify({'status': 'ok'})

@app.route('/regenerate')
def regenerate():
    # pick random tags from catalog
    import random
    from catalog import ITEMS
    all_tags = list(set(tag for item in ITEMS for tag in item['tags']))
    random_tags = random.sample(all_tags, min(3, len(all_tags)))
    recommendations = get_top_n(random_tags)
    return render_template('index.html', recommendations=recommendations, tags=random_tags)

if __name__ == '__main__':
    app.run(debug=True)
# works
# hmm
# adjust
