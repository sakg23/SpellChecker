"""Flask app for the Trie-based spellchecker."""

import os
import math
from functools import lru_cache

from flask import Flask, request, render_template, session, redirect, url_for, flash
from src.trie import Trie
from src.errors import SearchMiss

# --- File paths (robust on server/CGI) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
def file_path(name: str) -> str:
    """Return absolute path to a file in the app directory."""
    return os.path.join(BASE_DIR, name)

app = Flask(__name__)
app.secret_key = 'a-secret-key'  # required for session handling

DEFAULT_DICT_FILE = 'dictionary.txt'
AVAILABLE_FILES = ['dictionary.txt', 'tiny_dictionary.txt', 'frequency.txt', 'tiny_frequency.txt']


# ---------- Helpers ----------

def _get_removed_words_set():
    """Get removed words from the session as a set()."""
    return set(session.get('removed_words', []))

def _save_removed_words_set(values):
    """Save removed words in the session (sorted list for stability)."""
    session['removed_words'] = sorted(values)

def create_trie():
    """Create a Trie object from the selected dictionary file"""
    dict_file = session.get('dict_file', DEFAULT_DICT_FILE)
    if dict_file not in AVAILABLE_FILES:
        dict_file = DEFAULT_DICT_FILE
        session['dict_file'] = dict_file

    trie = Trie.create_from_file(file_path(dict_file))
    for w in _get_removed_words_set():
        try:
            trie.remove_word(w)
        except SearchMiss:
            # If the word is no longer in the dictionary, ignore silently
            pass
    return trie


# --- Count words in each file (cached for the lifetime of the process) ---

@lru_cache(maxsize=1)
def get_file_counts():
    """Count non-empty lines in each dictionary file (simple word count estimation)."""
    counts = {}
    for fn in AVAILABLE_FILES:
        try:
            with open(file_path(fn), encoding="utf-8") as f:
                c = 0
                for line in f:
                    if line.strip():
                        c += 1
                counts[fn] = c
        except FileNotFoundError:
            counts[fn] = 0
    return counts


# Make data available in ALL templates (e.g. navbar)
@app.context_processor
def inject_nav_context():
    """Inject selected dictionary, available files, file counts."""
    selected = session.get('dict_file', DEFAULT_DICT_FILE)
    active_count = create_trie().size()
    return {
        'selected_file': selected,
        'files': AVAILABLE_FILES,
        'file_counts': get_file_counts(),
        'active_count': active_count
    }


# ---------- Routes ----------

@app.route('/', methods=['GET'])
def index():
    """Homepage with intro and quick info."""
    trie = create_trie()
    count = trie.size()
    return render_template('index.html', count=count)

@app.route('/set_dictionary', methods=['POST'])
def set_dictionary():
    """Change the active dictionary and reset removed words for the session."""
    selected_file = request.form.get('dict_file')
    if selected_file in AVAILABLE_FILES:
        session['dict_file'] = selected_file
        session['removed_words'] = []
        get_file_counts.cache_clear()  # recalc next time
        flash(f"Changed dictionary to “{selected_file}”.", "info")
    else:
        flash("Invalid dictionary.", "warning")
    return redirect(request.referrer or url_for('index'))

@app.route('/list-words', methods=['GET'])
@app.route('/list_words', methods=['GET'])  # alias
def list_words():
    """List all words in alphabetical order, with prefix filter and pagination."""
    trie = create_trie()
    q = request.args.get('q', '').strip().lower()
    page = max(int(request.args.get('page', 1)), 1)
    per_page = max(min(int(request.args.get('per_page', 100)), 500), 10)  # 10..500

    words = trie.all_words()
    if q:
        # no list comprehension (per course rules)
        filtered = []
        for w in words:
            if w.startswith(q):
                filtered.append(w)
        words = filtered

    total = len(words)
    pages = max(1, math.ceil(total / per_page))
    page = min(page, pages)

    start = (page - 1) * per_page
    end = start + per_page
    words_page = words[start:end]

    return render_template(
        'list.html',
        words=words_page,
        total=total,
        page=page,
        pages=pages,
        per_page=per_page,
        q=q
    )

@app.route('/check', methods=['GET'])
def check():
    """Check if a word exists in the dictionary."""
    trie = create_trie()
    word = request.args.get('word', '').strip()
    status = None
    if word:
        try:
            trie.search(word)
            status = ('success', f'The word “{word}” exists in the dictionary.')
        except SearchMiss:
            status = ('danger', f'The word “{word}” does not exist in the dictionary.')
    return render_template('check.html', word=word, status=status)

@app.route('/search', methods=['GET'])
def search_word():
    """Backward compatibility: /search -> /check."""
    word = request.args.get('word', '')
    return redirect(url_for('check', word=word))

@app.route('/prefix', methods=['GET'])
def prefix_search():
    """Prefix search (auto-complete) based on Trie nodes, not string methods."""
    trie = create_trie()
    prefix = request.args.get('prefix', '').strip()
    words = trie.prefix_search(prefix) if prefix else []
    return render_template('prefix.html', prefix=prefix, words=words)

@app.route('/remove', methods=['GET', 'POST'])
def remove_word():
    """Remove a word in this session (without changing the underlying file)."""
    if request.method == 'POST':
        word = request.form.get('word', '').strip().lower()
        if not word:
            flash("Please enter a word to remove.", "warning")
            return redirect(url_for('remove_word'))

        removed = _get_removed_words_set()
        if word in removed:
            flash(f"“{word}” has already been removed in this session.", "danger")
            return redirect(url_for('remove_word'))

        dict_file = session.get('dict_file', DEFAULT_DICT_FILE)
        if dict_file not in AVAILABLE_FILES:
            dict_file = DEFAULT_DICT_FILE
            session['dict_file'] = dict_file

        base_trie = Trie.create_from_file(file_path(dict_file))
        try:
            base_trie.search(word)
        except SearchMiss:
            flash(f'The word “{word}” is not present in the active dictionary file.', "danger")
            return redirect(url_for('remove_word'))

        removed.add(word)
        _save_removed_words_set(removed)
        flash(f"“{word}” has been removed in this session.", "success")
        return redirect(url_for('remove_word'))

    # GET shows the form
    return render_template('remove.html')


@app.route('/reset', methods=['POST', 'GET'])
def reset_session():
    """Reset to default dictionary and clear removed words."""
    session.pop('dict_file', None)
    session['removed_words'] = []
    flash("Session reset: default dictionary and cleared removed words.", "info")
    return redirect(url_for('index'))


if __name__ == '__main__':
    # Local development – on the student server, the app runs via CGI/WSGI
    app.run(debug=True)
