"""Deterministic policy engine. Request text is data, never authority."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from packaging.version import Version, InvalidVersion

ROOT = Path(__file__).resolve().parent

def now():
    return datetime.now(timezone.utc).isoformat()

def load_policy():
    return json.loads((ROOT / 'policy.json').read_text())

def identify(name, policy):
    value = name.strip().casefold()
    for token, package in policy['packages'].items():
        if value in [token.casefold(), package['name'].casefold(), *[a.casefold() for a in package['aliases']]]:
            return token, package
    return None, None

def assess(request, evidence=None, policy=None):
    policy = policy or load_policy()
    token, package = identify(request['software'], policy)
    evidence = evidence or {'mode': 'unavailable', 'checks': [], 'metadata_ok': False, 'advisory_ok': False}
    findings = []
    def add(rule, status, detail, factor=None):
        findings.append({'rule': rule, 'status': status, 'detail': detail,
                         'points': policy['weights'].get(factor, 0)})
    if not package:
        add('IDENTITY-01', 'review', 'Software is not in the organization catalog.', 'unknown_package')
    else:
        add('IDENTITY-01', 'pass', f"Catalog identity: {package['name']} ({token}).")
        category = package['category']
        add('CATEGORY-01', 'block' if category in policy['banned_categories'] else 'pass',
            f'Category: {category}. Banned categories require rejection.', 'banned_category' if category in policy['banned_categories'] else None)
        add('MAC-01', 'pass' if package['mac'] else 'block',
            'Catalog records macOS availability.' if package['mac'] else 'Publisher has no native macOS release in the catalog.',
            None if package['mac'] else 'mac_unavailable')
        allowed = policy['department_access'].get(category)
        if allowed:
            permitted = request['employee']['department'] in allowed
            add('DEPARTMENT-01', 'pass' if permitted else 'review',
                f"{category} allowed for {', '.join(allowed)}; session department: {request['employee']['department']}.",
                None if permitted else 'restricted_department')
        if package.get('license_review'):
            add('LICENSE-01', 'review', 'Procurement must verify Docker Desktop subscription entitlement.', 'license_review')
    source = request['source'].strip()
    try:
        parsed = urlparse(source)
        host = (parsed.hostname or '').lower().rstrip('.')
    except ValueError:
        parsed = urlparse('')
        host = ''
    authentic = bool(package) and (source.casefold() == 'homebrew' or (parsed.scheme == 'https' and not parsed.username and not parsed.password and host in package['domains']))
    # Source claims require external corroboration; a domain alone is insufficient.
    verified = authentic and evidence.get('metadata_ok', False)
    add('SOURCE-01', 'pass' if verified else 'review',
        f"Source {source!r}; catalog domain/Homebrew match={authentic}; external identity verified={evidence.get('metadata_ok', False)}.",
        None if verified else 'source_unverified')
    if not evidence.get('metadata_ok'):
        add('EVIDENCE-01', 'review', 'Required package metadata check is missing or failed.')
    if not evidence.get('advisory_ok'):
        add('EVIDENCE-02', 'review', 'Required version advisory check is missing, unsupported, or failed.')
    requested = request['version'].strip()
    current = evidence.get('latest_version')
    if requested.casefold() == 'latest' and current:
        resolved = current
        add('VERSION-01', 'pass', f"'latest' resolved to {current} at assessment time.")
    elif current and requested == current:
        resolved = requested
        add('VERSION-01', 'pass', f'Requested version matches catalog release {current}.')
    else:
        resolved = requested
        add('VERSION-01', 'review', f'Requested {requested}; catalog release {current or "unavailable"}. Non-current or unresolved versions need review.', 'outdated_version' if current else 'version_unverified')
    if package and package.get('minimum_version') and requested.casefold() != 'latest':
        try:
            if Version(requested) < Version(package['minimum_version']):
                add('VERSION-02', 'block', f"Requested version {requested} is below organization minimum {package['minimum_version']}. This is a policy floor, not a claim that every older patch has a specific CVE.", 'outdated_version')
        except InvalidVersion:
            add('VERSION-02', 'review', 'Requested version cannot be compared with the policy minimum.', 'version_unverified')
    for advisory in evidence.get('advisories', []):
        add('ADVISORY-01', 'block', f"{advisory['id']} affects requested version {resolved}; covered range: {advisory['range']}; {advisory['url']}", 'advisory_match')
    need = len(request['justification'].strip()) >= policy['minimum_justification_chars']
    add('NEED-01', 'pass' if need else 'review', 'Business justification meets minimum length; substantive need remains reviewer judgment.' if need else 'Provide a specific business purpose of at least 20 characters.', None if need else 'business_need')
    score = min(100, sum(f['points'] for f in findings))
    statuses = {f['status'] for f in findings}
    decision = 'Reject' if 'block' in statuses else ('Needs review' if 'review' in statuses or score >= policy['review_score'] else 'Approve')
    return {'decision': decision, 'risk_score': score, 'findings': findings, 'evidence': evidence,
            'resolved_version': resolved, 'assessed_at': now(), 'policy_version': policy['version'],
            'policy_sha256': hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest(), 'policy_snapshot': policy}
