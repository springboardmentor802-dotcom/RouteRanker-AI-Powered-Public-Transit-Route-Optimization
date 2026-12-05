"""RouteRanker local launcher: one-time Maps setup; accounts are managed in the browser."""
import argparse
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = Path(os.environ.get('LOCALAPPDATA') or (Path.home() / '.config')) / 'RouteRanker'
CONFIG_FILE = CONFIG_DIR / 'local_credentials.json'


def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=CONFIG_DIR, prefix='credentials-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(config, handle)
        os.replace(tmp, CONFIG_FILE)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_config(reset=False):
    config = {}
    if CONFIG_FILE.exists():
        try:
            config = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
            if not isinstance(config, dict):
                raise ValueError('Invalid configuration')
        except (OSError, ValueError):
            if not reset:
                raise SystemExit('Cannot read Maps configuration. Run: python app_launcher.py --reset-credentials')
            config = {}
    key = config.get('google_maps_api_key')
    if not reset and isinstance(key, str) and key.strip():
        print('Saved Google Maps API key loaded. No setup needed.')
        return config
    while True:
        key = getpass.getpass('Google Maps API key (one-time setup): ').strip()
        if key:
            break
        print('Please enter your Maps API key.')
    config['google_maps_api_key'] = key
    # Preserve any earlier email/password hash for migration. Do not request passwords here.
    save_config(config)
    print('Maps key saved. Create or sign in to your account in the browser.')
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reset-credentials', action='store_true', help='Replace saved Maps API key; account database is unchanged')
    args = parser.parse_args()
    if not (BASE_DIR / 'app.py').is_file():
        raise SystemExit('app.py not found. Put this launcher in the project folder.')
    config = load_config(args.reset_credentials)
    env = os.environ.copy()
    env['GOOGLE_MAPS_API_KEY'] = config['google_maps_api_key']
    for key in ('ROUTERANKER_AUTH', 'ROUTERANKER_EMAIL'):
        env.pop(key, None)
        value = config.get(key.lower())
        if isinstance(value, str):
            env[key] = value
    print('Starting RouteRanker AI at http://127.0.0.1:8501')
    try:
        return subprocess.call([
            sys.executable, '-m', 'streamlit', 'run', 'app.py',
            '--theme.base', 'dark', '--theme.primaryColor', '#38BDF8',
            '--server.address', '127.0.0.1', '--server.port', '8501',
        ], cwd=BASE_DIR, env=env)
    except KeyboardInterrupt:
        return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (KeyboardInterrupt, EOFError):
        raise SystemExit('\nSetup cancelled.')
