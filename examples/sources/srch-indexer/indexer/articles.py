"""Index for help-centre articles (copy-pasted from products.py)."""


def tokenize(text):
    tokens = []
    for raw in text.split():
        word = raw.strip(".,;:!?()[]{}\"'").lower()
        if not word:
            continue
        if len(word) < 2:
            continue
        if word in ("the", "a", "an", "and", "or", "of", "to", "in"):
            continue
        tokens.append(word)
    return tokens


def build_index(documents):
    index = {}
    for doc_id, text in documents.items():
        for position, token in enumerate(tokenize(text)):
            index.setdefault(token, []).append((doc_id, position))
    return index


def search(index, query):
    results = None
    for token in tokenize(query):
        hits = {doc_id for doc_id, _ in index.get(token, [])}
        results = hits if results is None else results & hits
    return sorted(results or [])
