"""Outbound calls contain catalog identifiers only, never requester text or URLs."""
import copy
import json
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import requests
from packaging.version import Version, InvalidVersion
from engine import ROOT, identify, load_policy, now

KEV = 'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'
CHROME_ADVISORY = 'https://chromereleases.googleblog.com/2023/06/stable-channel-update-for-desktop.html'


def get_public(url, limit=6_000_000):
    with requests.get(url, timeout=(2, 4), allow_redirects=False, stream=True) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError('Expected HTTP 200; redirects are not followed')
        chunks, size = [], 0
        for chunk in response.iter_content(65536):
            size += len(chunk)
            if size > limit:
                raise ValueError('Evidence response exceeded size limit')
            chunks.append(chunk)
        return b''.join(chunks)


def lookup(request, mode='live', policy=None):
    policy = policy or load_policy()
    token, package = identify(request['software'], policy)
    if mode == 'fixture':
        data = json.loads((ROOT / 'fixtures' / 'evidence.json').read_text())
        result = copy.deepcopy(data.get(token, data['unknown']))
        result.update(mode='DEMO FIXTURE — simulated evidence, not a live security check', checked_at=now())
        if token == 'google-chrome':
            try:
                if request['version'].count('.') == 3 and Version(request['version']) < Version('114.0.5735.106'):
                    result['advisories'] = [{'id': 'CVE-2023-3079', 'range': '<114.0.5735.106 on macOS', 'url': CHROME_ADVISORY}]
            except InvalidVersion:
                pass
        return result
    result = {'mode': 'LIVE', 'checked_at': now(), 'checks': [], 'metadata_ok': False, 'advisory_ok': False, 'advisories': []}
    if not package or not package['mac']:
        result['checks'].append({'service': 'Homebrew', 'status': 'unavailable', 'checked_at': now(), 'detail': 'No supported cask mapping; no user-provided URL was fetched.'})
        return result
    cask = package.get('cask', token)
    metadata_url = f'https://formulae.brew.sh/api/cask/{cask}.json'
    urls = [metadata_url, KEV]
    if token == 'google-chrome':
        urls.append(CHROME_ADVISORY)
    fetched = {}
    def fetch(url):
        try:
            return url, get_public(url), None
        except (requests.RequestException, ValueError) as exc:
            return url, None, type(exc).__name__
    with ThreadPoolExecutor(max_workers=3) as pool:
        for url, body, error in pool.map(fetch, urls):
            fetched[url] = body
            result['checks'].append({'service': 'Homebrew' if url == metadata_url else 'Advisory source', 'url': url, 'checked_at': now(), 'status': 'failed' if error else 'retrieved', 'detail': error or 'Public feed retrieved; interpretation below.'})
    try:
        meta = json.loads(fetched[metadata_url])
        if not isinstance(meta, dict) or any(not isinstance(meta.get(key), str) or not meta[key] for key in ['token', 'homepage', 'version']):
            raise ValueError('Invalid Homebrew identity/version fields')
        if meta.get('depends_on') is not None and not isinstance(meta['depends_on'], dict):
            raise ValueError('Invalid macOS metadata')
        homepage = meta['homepage']
        host = (urlparse(homepage).hostname or '').lower()
        publisher_match = host in package['domains']
        result['metadata_ok'] = meta['token'] == cask and publisher_match and not meta.get('disabled', False) and not meta.get('deprecated', False)
        result.update(latest_version=meta['version'], publisher_url=homepage, download_url=meta.get('url'), cask_url=metadata_url,
                      macos_requirements=(meta.get('depends_on') or {}).get('macos'), metadata_names=meta.get('name', []))
        result['checks'].append({'service': 'Identity validation', 'status': 'pass' if result['metadata_ok'] else 'failed', 'checked_at': now(), 'detail': 'Exact cask token, enabled package, and catalog publisher domain checked.'})
    except (ValueError, TypeError, KeyError):
        result['checks'].append({'service': 'Identity validation', 'status': 'failed', 'checked_at': now(), 'detail': 'Missing or invalid metadata schema.'})
    try:
        kev = json.loads(fetched[KEV])
        entries = kev['vulnerabilities']
        if not isinstance(entries, list) or not entries or any(not isinstance(v, dict) for v in entries):
            raise ValueError('Invalid KEV schema')
        terms = package['advisory_terms']
        matches = [v for v in entries if any(term in (str(v.get('vendorProject', '')) + ' ' + str(v.get('product', ''))).casefold() for term in terms)]
        result['kev_matches'] = [{'id': v.get('cveID'), 'product': v.get('product'), 'action': v.get('requiredAction')} for v in matches]
        result['coverage'] = 'CISA known-exploited catalog only. Absence is not proof of safety. Version applicability of matched entries needs analyst review unless explicitly mapped.'
        result['advisory_ok'] = not matches
        if token == 'google-chrome' and fetched.get(CHROME_ADVISORY):
            page = fetched[CHROME_ADVISORY].decode(errors='replace')
            resolved = result.get('latest_version') if request['version'].casefold() == 'latest' else request['version']
            if 'CVE-2023-3079' in page and '114.0.5735.106' in page:
                try:
                    if resolved.count('.') == 3 and Version(resolved) < Version('114.0.5735.106'):
                        result['advisories'].append({'id': 'CVE-2023-3079', 'range': '<114.0.5735.106 on macOS', 'url': CHROME_ADVISORY})
                except (InvalidVersion, TypeError):
                    pass
        if matches:
            result['checks'].append({'service': 'Advisory applicability', 'status': 'unavailable', 'checked_at': now(), 'detail': f'{len(matches)} product-level KEV entries; complete version mapping unavailable. Required review.'})
    except (ValueError, TypeError, KeyError):
        result['checks'].append({'service': 'Advisory validation', 'status': 'failed', 'checked_at': now(), 'detail': 'Missing or invalid KEV feed.'})
    return result
