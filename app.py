# ╔══════════════════════════════════════════════════════════════╗
# ║                                                              ║
# ║     ▄▄▄▄·       ·▄▄▄▄• ▄▄▄·  ▄▄ •  ▄▄▄·  ▐ ▄               ║
# ║    ▐█ ▀█▪     ▪█·█▌▐█ ▀█▪▐█ ▀█ ▪█·█▌▐█ ▀█ •█▌▐█              ║
# ║    ▐█▀▀█▄     ▐█▐█•▐█▀▀█▄▄█▀▀█ ▐█▐█•▄█▀▀█ ▐█▐▐▌              ║
# ║    ██▄▪▐█      ███  ██▄▪▐█▐█▪ ▐█ ███  ▐█▪ ▐█ ██▐█▌              ║
# ║    ·▀▀▀▀      . ▀   ·▀▀▀▀  ▀  ▀ . ▀    ▀  ▀ ▀▀ █▪              ║
# ║                                                              ║
# ║              >>>  B O S S   G A G A N  <<<                    ║
# ║                     C R E A T E D   B Y                       ║
# ╚══════════════════════════════════════════════════════════════╝

from flask import Flask, request, jsonify
import asyncio
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from google.protobuf.json_format import MessageToJson
import binascii
import aiohttp
import requests
import json
import like_pb2
import like_count_pb2
import uid_generator_pb2
from google.protobuf.message import DecodeError
import logging
from datetime import datetime
import time

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API Key configuration
VALID_API_KEY = "BOSSXGAGAN"

# Global version information with auto-update
CURRENT_VERSION_INFO = {
    'server_url': 'https://clientbp.ggpolarbear.com',
    'latest_release_version': 'OB54',
    'playstore_version': '1.0.0',
    'last_updated': None,
    'cache_expiry': 3600  # Cache for 1 hour
}


def auto_update_version():
    """Fetch the latest version information from Google Play Store and API"""
    try:
        logger.info("Checking for updates from version API...")

        # Try to get Play Store version first
        try:
            from google_play_scraper import app as google_play_app
            result = google_play_app('com.dts.freefireth', lang='fr', country='fr')
            version = result['version']
            logger.info(f"Play Store version: {version}")
        except ImportError:
            logger.warning("google-play-scraper not installed, using default version")
            version = "1.0.0"
        except Exception as e:
            logger.warning(f"Could not fetch Play Store version: {e}")
            version = "1.0.0"

        # Fetch version info from API
        api_url = (
            f'https://version.ggwhitehawk.com/live/ver.php?version={version}'
            f'&lang=en&device=android&channel=android&appsttore=googleplay'
            f'&region=ME&whitelist_version=1.3.0&whitelist_sp_version=1.0.0'
            f'&device_name=google%20G011A&device_CPU=ARMv7%20VFPv3%20NEON%20VMH'
            f'&device_GPU=Adreno%20(TM)%20640&device_mem=1993'
        )

        response = requests.get(api_url, timeout=10)
        response.raise_for_status()

        data = response.json()
        server_url = data.get('server_url', CURRENT_VERSION_INFO['server_url'])
        latest_release_version = data.get('latest_release_version', CURRENT_VERSION_INFO['latest_release_version'])

        CURRENT_VERSION_INFO.update({
            'server_url': server_url,
            'latest_release_version': latest_release_version,
            'playstore_version': version,
            'last_updated': datetime.now().isoformat()
        })

        logger.info("✓ Auto-update successful!")
        logger.info(f"  Server URL: {server_url}")
        logger.info(f"  Release Version: {latest_release_version}")
        logger.info(f"  Play Store Version: {version}")

        return server_url, latest_release_version, version

    except Exception as e:
        logger.error(f"Auto-update failed: {e}")
        logger.info("Using default/cached version information")
        return (
            CURRENT_VERSION_INFO['server_url'],
            CURRENT_VERSION_INFO['latest_release_version'],
            CURRENT_VERSION_INFO.get('playstore_version', '1.0.0')
        )


def get_latest_version():
    """Get the latest release version, updating if needed (with cache mechanism)"""
    last_updated = CURRENT_VERSION_INFO.get('last_updated')
    if last_updated:
        try:
            last_update_time = datetime.fromisoformat(last_updated)
            time_diff = datetime.now() - last_update_time
            if time_diff.total_seconds() < CURRENT_VERSION_INFO.get('cache_expiry', 3600):
                logger.debug(f"Using cached version: {CURRENT_VERSION_INFO['latest_release_version']}")
                return CURRENT_VERSION_INFO['latest_release_version']
        except Exception as e:
            logger.error(f"Error checking cache: {e}")

    _, latest_version, _ = auto_update_version()
    return latest_version


def get_current_ob_version():
    """Synchronously get the current OB version"""
    try:
        return get_latest_version()
    except Exception as e:
        logger.error(f"Error getting OB version: {e}")
        return "OB54"


def get_previous_ob_version(ob_version):
    """Get the previous OB version (e.g., OB56 -> OB55). Returns None if not possible."""
    try:
        if ob_version and str(ob_version).upper().startswith("OB"):
            num = int(str(ob_version)[2:])
            if num > 1:
                return f"OB{num - 1}"
        return None
    except Exception as e:
        logger.error(f"Error decrementing OB version '{ob_version}': {e}")
        return None


def verify_api_key(api_key):
    """Verify if the provided API key is valid"""
    if not api_key:
        return False, "Missing Api Key Parameter"
    if api_key != VALID_API_KEY:
        return False, "Invalid or Wrong Api key"
    return True, None


def load_tokens(server_name):
    try:
        if server_name == "IND":
            with open("token_ind.json", "r") as f:
                tokens = json.load(f)
        elif server_name in {"BR", "US", "SAC", "NA"}:
            with open("token_br.json", "r") as f:
                tokens = json.load(f)
        else:
            with open("token_bd.json", "r") as f:
                tokens = json.load(f)
        return tokens
    except Exception as e:
        app.logger.error(f"Error loading tokens for server {server_name}: {e}")
        return None


def encrypt_message(plaintext):
    try:
        key = b'4>!?DMF*4U+:T$.4'
        iv = b'tru1*eN!tIC.b}j~'
        cipher = AES.new(key, AES.MODE_CBC, iv)
        padded_message = pad(plaintext, AES.block_size)
        encrypted_message = cipher.encrypt(padded_message)
        return binascii.hexlify(encrypted_message).decode('utf-8')
    except Exception as e:
        app.logger.error(f"Error encrypting message: {e}")
        return None


def create_protobuf_message(user_id, region, ob_version=None):
    try:
        message = like_pb2.like()
        message.uid = int(user_id)
        message.region = region
        if hasattr(message, 'ob_version'):
            message.ob_version = ob_version if ob_version else get_current_ob_version()
        return message.SerializeToString()
    except Exception as e:
        app.logger.error(f"Error creating protobuf message: {e}")
        return None


async def send_request(encrypted_uid, token, url, ob_version=None):
    try:
        edata = bytes.fromhex(encrypted_uid)
        version_to_use = ob_version if ob_version else get_current_ob_version()
        headers = {
            'User-Agent': "Dalvik/2.1.0 (Linux; U; Android 9; ASUS_Z01QD Build/PI)",
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip",
            'Authorization': f"Bearer {token}",
            'Content-Type': "application/x-www-form-urlencoded",
            'Expect': "100-continue",
            'X-Unity-Version': "2018.4.11f1",
            'X-GA': "v1 1",
            'ReleaseVersion': version_to_use
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=edata, headers=headers) as response:
                if response.status != 200:
                    text = await response.text()
                    app.logger.error(
                        f"Request failed with status code: {response.status} "
                        f"and response: {text}"
                    )
                    return None
                return await response.text()
    except Exception as e:
        app.logger.error(f"Exception in send_request: {e}")
        return None


async def send_multiple_requests(uid, server_name, url, ob_version=None):
    try:
        region = server_name
        protobuf_message = create_protobuf_message(uid, region, ob_version)
        if protobuf_message is None:
            app.logger.error("Failed to create protobuf message.")
            return None
        encrypted_uid = encrypt_message(protobuf_message)
        if encrypted_uid is None:
            app.logger.error("Encryption failed.")
            return None
        tasks = []
        tokens = load_tokens(server_name)
        if tokens is None:
            app.logger.error("Failed to load tokens.")
            return None
        for i in range(1000):
            token = tokens[i % len(tokens)]["token"]
            tasks.append(send_request(encrypted_uid, token, url, ob_version))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return results
    except Exception as e:
        app.logger.error(f"Exception in send_multiple_requests: {e}")
        return None


def create_protobuf(uid):
    try:
        message = uid_generator_pb2.uid_generator()
        message.saturn_ = int(uid)
        message.garena = 1

        if hasattr(message, 'ob_version'):
            message.ob_version = get_current_ob_version()
        return message.SerializeToString()
    except Exception as e:
        app.logger.error(f"Error creating uid protobuf: {e}")
        return None


def enc(uid):
    protobuf_data = create_protobuf(uid)
    if protobuf_data is None:
        return None
    encrypted_uid = encrypt_message(protobuf_data)
    return encrypted_uid


def make_request_with_url(encrypt, url, token, ob_version=None):
    """Make request with custom URL and optional OB version override"""
    try:
        edata = bytes.fromhex(encrypt)
        version_to_use = ob_version if ob_version else get_current_ob_version()
        headers = {
            'User-Agent': "Dalvik/2.1.0 (Linux; U; Android 9; ASUS_Z01QD Build/PI)",
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip",
            'Authorization': f"Bearer {token}",
            'Content-Type': "application/x-www-form-urlencoded",
            'Expect': "100-continue",
            'X-Unity-Version': "2018.4.11f1",
            'X-GA': "v1 1",
            'ReleaseVersion': version_to_use
        }
        response = requests.post(url, data=edata, headers=headers, verify=False)
        if response.status_code != 200:
            app.logger.error(
                f"Request failed with status code: {response.status_code} "
                f"and response: {response.text}"
            )
            return None
        binary = response.content
        decode = decode_protobuf(binary)
        if decode is None:
            app.logger.error("Protobuf decoding returned None.")
        return decode
    except Exception as e:
        app.logger.error(f"Error in make_request: {e}")
        return None


def decode_protobuf(binary):
    try:
        items = like_count_pb2.Info()
        items.ParseFromString(binary)
        return items
    except DecodeError as e:
        app.logger.error(f"Error decoding Protobuf data: {e}")
        return None
    except Exception as e:
        app.logger.error(f"Unexpected error during protobuf decoding: {e}")
        return None


@app.route('/like', methods=['GET'])
def handle_requests():
    # Get parameters
    uid = request.args.get("uid")
    server_name = request.args.get("server_name", "").upper()
    api_key = request.args.get("apikey")

    # Validate required parameters
    if not uid or not server_name:
        return jsonify({"error": "UID and server_name are required"}), 400

    # Validate API key
    is_valid, error_message = verify_api_key(api_key)
    if not is_valid:
        return jsonify({"error": error_message}), 401

    try:
        def process_request_with_version(ob_version):
            """Process like request using a specific OB version."""
            tokens = load_tokens(server_name)
            if tokens is None:
                raise Exception("Failed to load tokens.")
            token = tokens[0]['token']
            encrypted_uid = enc(uid)
            if encrypted_uid is None:
                raise Exception("Encryption of UID failed.")

            # Get dynamic URLs based on server
            if server_name == "IND":
                url_prefix = "https://client.ind.freefiremobile.com"
            elif server_name in {"BR", "US", "SAC", "NA"}:
                url_prefix = "https://client.us.freefiremobile.com"
            else:
                url_prefix = "https://clientbp.ppmainecoonghj.com"

            player_show_url = f"{url_prefix}/GetPlayerPersonalShow"
            like_profile_url = f"{url_prefix}/LikeProfile"

            before = make_request_with_url(encrypted_uid, player_show_url, token, ob_version)
            if before is None:
                raise Exception("Failed to retrieve initial player info.")

            try:
                jsone = MessageToJson(before)
            except Exception as e:
                raise Exception(f"Error converting 'before' protobuf to JSON: {e}")
            data_before = json.loads(jsone)
            before_like = data_before.get('AccountInfo', {}).get('Likes', 0)
            try:
                before_like = int(before_like)
            except Exception:
                before_like = 0
            app.logger.info(f"[OB {ob_version}] Likes before command: {before_like}")

            # Send multiple like requests
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(
                    send_multiple_requests(uid, server_name, like_profile_url, ob_version)
                )
            finally:
                loop.close()

            after = make_request_with_url(encrypted_uid, player_show_url, token, ob_version)
            if after is None:
                raise Exception("Failed to retrieve player info after like requests.")

            try:
                jsone_after = MessageToJson(after)
            except Exception as e:
                raise Exception(f"Error converting 'after' protobuf to JSON: {e}")
            data_after = json.loads(jsone_after)
            after_like = int(data_after.get('AccountInfo', {}).get('Likes', 0))
            player_uid = int(data_after.get('AccountInfo', {}).get('UID', 0))
            player_name = str(data_after.get('AccountInfo', {}).get('PlayerNickname', ''))
            like_given = after_like - before_like
            status = 1 if like_given != 0 else 2

            return {
                "LikesGivenByAPI": like_given,
                "LikesafterCommand": after_like,
                "LikesbeforeCommand": before_like,
                "PlayerNickname": player_name,
                "UID": player_uid,
                "status": status,
                "ob_version_used": ob_version,
                "made_by": "TZR"
            }

        # ---- Main flow: try current OB version first ----
        current_ob = get_current_ob_version()
        used_ob_version = current_ob
        fallback_used = False

        try:
            result = process_request_with_version(current_ob)
        except Exception as primary_error:
            app.logger.warning(
                f"Primary request failed with OB {current_ob}: {primary_error}"
            )

            # Only fallback if it's a player-info retrieval failure
            if "Failed to retrieve initial player info" in str(primary_error):
                prev_ob = get_previous_ob_version(current_ob)
                if prev_ob:
                    app.logger.info(f"Retrying with previous OB version: {prev_ob}")
                    try:
                        result = process_request_with_version(prev_ob)
                        used_ob_version = prev_ob
                        fallback_used = True
                        app.logger.info(f"Fallback request succeeded with OB {prev_ob}")
                    except Exception as fallback_error:
                        app.logger.error(
                            f"Fallback also failed with OB {prev_ob}: {fallback_error}"
                        )
                        raise Exception("Failed to retrieve initial player info")
                else:
                    raise primary_error
            else:
                raise primary_error

        # Log results instead of Telegram notifications
        if result["status"] == 1 and result["LikesGivenByAPI"] > 0:
            app.logger.info(
                f"Like request successful for UID {result['UID']} "
                f"({result['PlayerNickname']}) on {server_name} - "
                f"Likes given: {result['LikesGivenByAPI']} "
                f"(OB {used_ob_version}{' fallback' if fallback_used else ''})"
            )
        elif result["status"] == 2:
            app.logger.info(
                f"Like request failed (no likes given) for UID {result['UID']} "
                f"on {server_name} (OB {used_ob_version}{' fallback' if fallback_used else ''})"
            )

        return jsonify(result)

    except Exception as e:
        app.logger.error(f"Error processing request: {e}")
        return jsonify({"error": str(e), "made_by": "TZR"}), 500


@app.route('/update_version', methods=['GET'])
def update_version():
    """Manually trigger version update"""
    try:
        api_key = request.args.get("apikey")
        is_valid, error_message = verify_api_key(api_key)
        if not is_valid:
            return jsonify({"error": error_message}), 401

        server_url, release_version, playstore_version = auto_update_version()
        return jsonify({
            "status": "success",
            "server_url": server_url,
            "release_version": release_version,
            "playstore_version": playstore_version,
            "last_updated": CURRENT_VERSION_INFO['last_updated'],
            "message": "Version updated successfully",
            "made_by": "TZR"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/current_version', methods=['GET'])
def current_version():
    """Get current version information"""
    api_key = request.args.get("apikey")
    is_valid, error_message = verify_api_key(api_key)
    if not is_valid:
        return jsonify({"error": error_message}), 401

    return jsonify({
        "current_version": CURRENT_VERSION_INFO['latest_release_version'],
        "playstore_version": CURRENT_VERSION_INFO.get('playstore_version', '1.0.0'),
        "server_url": CURRENT_VERSION_INFO['server_url'],
        "last_updated": CURRENT_VERSION_INFO.get('last_updated', 'Never'),
        "cache_expiry_seconds": CURRENT_VERSION_INFO.get('cache_expiry', 3600),
        "status": "cached" if CURRENT_VERSION_INFO.get('last_updated') else "not_updated",
        "made_by": "TZR"
    })


@app.route('/version_status', methods=['GET'])
def version_status():
    """Simple version status endpoint without API key requirement"""
    return jsonify({
        "current_ob_version": get_current_ob_version(),
        "server_url": CURRENT_VERSION_INFO['server_url'],
        "last_updated": CURRENT_VERSION_INFO.get('last_updated', 'Never'),
        "made_by": "TZR"
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "ob_version": get_current_ob_version(),
        "timestamp": datetime.now().isoformat(),
        "made_by": "TZR"
    })


# Initialize version on startup
def initialize_app():
    """Initialize the app with version information"""
    try:
        logger.info("╔" + "═" * 48 + "╗")
        logger.info("║" + " " * 48 + "║")
        logger.info("║              B O S S   G A G A N             ║")
        logger.info("║                    C R E A T E D             ║")
        logger.info("║" + " " * 48 + "║")
        logger.info("╚" + "═" * 48 + "╝")
        logger.info("Starting application with auto-version detection...")
        auto_update_version()
        logger.info(f"Initial OB Version: {CURRENT_VERSION_INFO['latest_release_version']}")
        logger.info(f"Initial Server URL: {CURRENT_VERSION_INFO['server_url']}")
        logger.info("─" * 50)
    except Exception as e:
        logger.warning(f"Could not fetch version on startup: {e}")
        logger.info(f"Using fallback version: {CURRENT_VERSION_INFO['latest_release_version']}")


# Run initialization
initialize_app()

if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     ▄▄▄▄·       ·▄▄▄▄• ▄▄▄·  ▄▄ •  ▄▄▄·  ▐ ▄               ║
║    ▐█ ▀█▪     ▪█·█▌▐█ ▀█▪▐█ ▀█ ▪█·█▌▐█ ▀█ •█▌▐█              ║
║    ▐█▀▀█▄     ▐█▐█•▐█▀▀█▄▄█▀▀█ ▐█▐█•▄█▀▀█ ▐█▐▐▌              ║
║    ██▄▪▐█      ███  ██▄▪▐█▐█▪ ▐█ ███  ▐█▪ ▐█ ██▐█▌              ║
║    ·▀▀▀▀      . ▀   ·▀▀▀▀  ▀  ▀ . ▀    ▀  ▀ ▀▀ █▪              ║
║                                                              ║
║              >>>  B O S S   G A G A N  <<<                    ║
║                     C R E A T E D   B Y                       ║
╚══════════════════════════════════════════════════════════════╝
    """)
    app.run(debug=True, use_reloader=False)