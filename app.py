from flask import Flask, request, jsonify
import requests
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

GARENA_URL = "https://ff.garena.com/api/antihack/check_banned"
REGION_URL = "https://nr-codex-apis.onrender.com/REGION-API/check"

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
})


def request_api(url, params, timeout=20):
    try:
        r = SESSION.get(
            url,
            params=params,
            timeout=(5, timeout)
        )

        if r.status_code != 200:
            return None, f"HTTP_{r.status_code}"

        return r.json(), "SUCCESS"

    except requests.exceptions.Timeout:
        return None, "TIMEOUT"

    except requests.exceptions.RequestException as e:
        logging.error("Request error: %s", e)
        return None, "REQUEST_FAILED"

    except ValueError:
        return None, "INVALID_JSON"


@app.route("/")
def home():
    return jsonify({
        "name": "FF ACCOUNT BAN CHECK API",
        "developer": "HASIB",
        "status": "ONLINE",
        "endpoint": "/checkbanned?id=PLAYER_UID"
    })


@app.route("/checkbanned")
def check_banned():

    uid = request.args.get("id", "").strip()

    if not uid or not uid.isdigit():
        return jsonify({
            "error": "Valid Player UID is required"
        }), 400

    # Garena ban information
    ban_data, ban_status = request_api(
        GARENA_URL,
        {"lang": "en", "uid": uid},
        20
    )

    banned = None
    period = None

    if ban_status == "SUCCESS":
        info = ban_data.get("data", {})

        if isinstance(info, dict) and "is_banned" in info:
            raw_banned = info["is_banned"]
            if isinstance(raw_banned, bool):
                banned = raw_banned
            elif raw_banned in (0, 1, "0", "1"):
                banned = raw_banned in (1, "1")
            elif isinstance(raw_banned, str) and raw_banned.strip().lower() in ("true", "false"):
                banned = raw_banned.strip().lower() == "true"
            period = info.get("period")

    # Player profile information
    profile_data, profile_status = request_api(
        REGION_URL,
        {"uid": uid},
        40
    )

    nickname = None
    region = None
    level = None
    likes = None

    if profile_status == "SUCCESS":
        formatted = profile_data.get(
            "formatted_response", {}
        )

        raw = profile_data.get(
            "raw_api_response", {}
        )

        basic = raw.get("basicInfo", {})

        nickname = formatted.get("nickname")
        region = formatted.get("region")
        level = basic.get("level")
        likes = basic.get("liked")

    # Final status
    status = (
        "Banned" if banned is True
        else "Not Banned" if banned is False
        else "Unknown"
    )

    result = {
        "player_id": uid,
        "username": nickname,
        "region": region,
        "level": level,
        "likes": likes,
        "status": status,
        "ban_period": period,
        "api_status": {
            "garena": ban_status,
            "region": profile_status
        }
    }

    return jsonify(result), 200


@app.route("/check_key")
def check_key():
    return jsonify({
        "status": "no_key_required"
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True
    )
