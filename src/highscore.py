import json

import settings


def load_high_scores(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        raw = data[settings.HIGHSCORE_KEY]
        return {str(name): max(0, int(score)) for name, score in raw.items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def save_high_scores(path, scores):
    try:
        path.write_text(
            json.dumps({settings.HIGHSCORE_KEY: scores}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        return False
    return True
