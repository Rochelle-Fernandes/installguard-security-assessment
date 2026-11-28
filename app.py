import streamlit as st
from engine import assess, load_policy
from storage import save, list_requests, override, audit
from evidence import lookup

st.set_page_config(page_title='InstallGuard · Security Engineering', page_icon='🛡️', layout='wide')
st.title('InstallGuard')
st.caption('SOFTWARE INSTALL APPROVAL • SECURITY ENGINEERING')
with st.sidebar:
    st.header('Assessment workspace')
    st.write('Mock employee session')
    department = st.selectbox('Department', ['Engineering', 'Finance', 'Network Engineering', 'Security Engineering'])
    st.caption('Demo session switcher. Production identity must come from SSO.')
    mode = st.radio('Evidence mode', ['live', 'fixture'], help='Fixtures are simulated for a repeatable demo; live checks may require review.')
    if mode == 'fixture':
        st.warning('DEMO FIXTURES · not current evidence')
    st.caption(f"Policy {load_policy()['version']}")
employee = {'id': 'EMP-1042', 'name': 'Alex Morgan', 'department': department}

def submit(request):
    with st.spinner('Checking public software evidence…'):
        assessment = assess(request, lookup(request, mode))
    return save(request, assessment), assessment

def show_assessment(a):
    st.subheader(a['decision'])
    st.metric('Risk score / 100', a['risk_score'])
    st.caption(f"Policy {a['policy_version']} • Assessed {a['assessed_at']}")
    st.info(f"Evidence: {a['evidence']['mode']} • version: {a['resolved_version']}")
    for check in a['evidence'].get('checks', []):
        st.caption(f"{check['service']} · {check['status']} · {check.get('checked_at', a['assessed_at'])}")
        if check.get('url'):
            st.link_button('Open evidence source', check['url'])
    st.dataframe(a['findings'], use_container_width=True, hide_index=True)
    with st.expander('Evidence and policy snapshot'):
        st.json(a)

intake, dashboard = st.tabs(['New request', 'Reviewer dashboard'])
with intake:
    st.subheader('Request software for your managed Mac')
    with st.form('request'):
        software = st.text_input('Software name', 'Visual Studio Code')
        version = st.text_input('Requested version', 'latest')
        source = st.text_input('Download source (HTTPS URL or Homebrew)', 'Homebrew')
        justification = st.text_area('Business justification', 'Develop and debug the internal billing service.')
        sent = st.form_submit_button('Assess and submit', type='primary')
    if sent:
        if not all(x.strip() for x in [software, version, source, justification]):
            st.error('Complete all four fields.')
        else:
            rid, a = submit(dict(software=software, version=version, source=source, justification=justification, employee=employee))
            st.success(f'Request #{rid} saved')
            show_assessment(a)
with dashboard:
    st.subheader('Reviewer dashboard')
    if st.button('Load nine demo scenarios'):
        from scenarios import run
        run(seed=True)
        st.success('Nine labeled fixture requests added.')
    rows = list_requests()
    if not rows:
        st.info('No requests yet. Submit a request to begin.')
    else:
        st.dataframe([{'ID': r['id'], 'Software': r['request']['software'], 'Department': r['request']['employee']['department'], 'Decision': r['current_decision'], 'Risk': r['assessment']['risk_score']} for r in rows], use_container_width=True, hide_index=True)
        chosen = st.selectbox('Open request', [r['id'] for r in rows])
        row = next(r for r in rows if r['id'] == chosen)
        st.write(row['request'])
        show_assessment(row['assessment'])

        st.subheader('Reviewer action')
        st.write(f"Current decision: **{row['current_decision']}** · Original policy decision: **{row['assessment']['decision']}**")
        st.caption('Mock reviewer: Sam Patel · Security Engineering. This action changes the recorded review decision; it does not install software.')
        with st.form(f'override_{chosen}'):
            new_decision = st.selectbox('New decision', ['Needs review', 'Approve', 'Reject'])
            reason = st.text_area('Required override reason (at least 10 characters)')
            changed = st.form_submit_button('Record override')
        if changed:
            try:
                override(chosen, new_decision, 'Sam Patel (mock reviewer)', reason)
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
        st.subheader('Override audit trail')
        history = audit(chosen)
        if history:
            st.dataframe(history, use_container_width=True, hide_index=True)
        else:
            st.caption('No reviewer overrides recorded.')
