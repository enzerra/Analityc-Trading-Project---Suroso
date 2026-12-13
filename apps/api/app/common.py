import json
from decimal import Decimal
from hashlib import sha256


def digest(data):
    def canonical(value):
        if isinstance(value, float):
            return format(Decimal(str(value)).normalize(), "f") if value else "0"
        if isinstance(value, dict):
            return {k: canonical(v) for k, v in value.items()}
        if isinstance(value, list):
            return [canonical(v) for v in value]
        return value

    return sha256(
        json.dumps(
            canonical(data), sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()
