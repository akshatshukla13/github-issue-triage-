# Text cleaning + label extraction, ported 1:1 from the original notebook
# (sections 2 and 3 of GitHub_Issue_Triage_Final.ipynb / the supplied PDF).
#
# Difference on purpose: the notebook used NLTK stopwords + RegexpTokenizer.
# Here we use a built-in English stopword set so the API never needs a
# network download (nltk.download) just to start.
import re

# Maintainers' kind/* tags in fixed priority order (first match wins).
KIND_ORDER = ['kind/bug', 'kind/feature', 'kind/documentation', 'kind/regression',
              'kind/failing-test', 'kind/cleanup', 'kind/support', 'kind/flake']
KINDS = [k.replace('kind/', '') for k in KIND_ORDER]

STOP_WORDS = set("a about above after again against all am an and any are as at be because been before being below between both but by could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself let me more most my nor of on once only or other our ours ourselves out over own s same she should so some such t than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why with would you your yours yourself yourselves".split())

_TOKEN_RE = re.compile(r'\b[a-z]+\b')

def get_kind(labels_str):
    # 'kind/bug, sig/node' -> 'bug'; None if the issue has no kind tag
    labs = [l.strip() for l in str(labels_str).split(',') if l.strip()]
    for k in KIND_ORDER:
        if k in labs:
            return k.replace('kind/', '')
    return None

def clean_text(text):
    # Strip markdown / code / HTML boilerplate that would drown out real words
    text = re.sub(r'<details>.*?</details>', ' ', str(text), flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'```.*?```', ' ', text, flags=re.DOTALL)
    text = re.sub(r'<!--.*?-->', ' ', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = text.lower()
    text = re.sub(r'http\S+|www\.\S+', ' ', text)   # URLs are unique noise
    text = re.sub(r'[^a-z\s]', ' ', text)             # drop numbers + punctuation
    tokens = _TOKEN_RE.findall(text)
    tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 2]
    return ' '.join(tokens)

def issue_text(title, body):
    # title + body is the model's whole view of an issue (notebook, section 3)
    return clean_text(f'{title or ""} {body or ""}')
