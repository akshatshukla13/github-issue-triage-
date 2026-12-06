import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ml.preprocessing import clean_text, get_kind

def test_get_kind_priority():
    assert get_kind('kind/feature, kind/bug') == 'bug'  # fixed order: bug wins
    assert get_kind('sig/node, kind/flake') == 'flake'
    assert get_kind('sig/node') is None

def test_clean_text_strips_noise():
    out = clean_text('```code``` <b>Pod</b> CRASHED!! https://x.io/abc 123')
    assert 'pod' in out and 'crashed' in out
    assert 'code' not in out and 'http' not in out and '123' not in out
