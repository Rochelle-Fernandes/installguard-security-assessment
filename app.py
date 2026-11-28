import streamlit as st
from chat import extract, missing, QUESTIONS, redact, normalize_with_model
from engine import assess, load_policy
from storage import save, list_requests, override, audit
from evidence import lookup

st.set_page_config(page_title='InstallGuard · Security Engineering', page_icon='🛡️', layout='wide')
st.title('InstallGuard')
st.caption('SOFTWARE INSTALL APPROVAL • SECURITY ENGINEERING')
with st.sidebar:
    st.header('Assessment workspace')
    st.write('Mock employee session')
    department = st.selectbox('Department', ['Engineering', 'Finance', 'Sales', 'HR', 'Marketing', 'Network Engineering', 'Security Engineering'])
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

def show_assessment(a, context):
    st.subheader(a['decision'])
    st.metric('Risk score / 100', a['risk_score'])
    st.caption(f"Policy {a['policy_version']} • Assessed {a['assessed_at']}")
    st.info(f"Evidence: {a['evidence']['mode']} • version: {a['resolved_version']}")
    for index, check in enumerate(a['evidence'].get('checks', [])):
        st.caption(f"{check['service']} · {check['status']} · {check.get('checked_at', a['assessed_at'])}")
        if check.get('url'):
            st.link_button('Open evidence source', check['url'], key=f'{context}_source_{index}')
    st.dataframe(a['findings'], width='stretch', hide_index=True)
    with st.expander('Evidence and policy snapshot'):
        st.json(a)

intake, dashboard, chat_tab = st.tabs(['New request', 'Reviewer dashboard', 'Chat intake'])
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
            show_assessment(a, 'form')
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
        counts = [sum(r['current_decision'] == label for r in rows) for label in ['Approve', 'Needs review', 'Reject']]
        for column, label, value in zip(st.columns(3), ['Approved', 'Needs review', 'Rejected'], counts):
            column.metric(label, value)
        st.dataframe([{'ID': r['id'], 'Software': r['request']['software'], 'Department': r['request']['employee']['department'], 'Evidence': r['assessment']['evidence']['mode'], 'Decision': r['current_decision'], 'Risk': r['assessment']['risk_score']} for r in rows], width='stretch', hide_index=True)
        chosen = st.selectbox('Open request', [r['id'] for r in rows])
        row = next(r for r in rows if r['id'] == chosen)
        request = row['request']
        st.write(f"**{request['software']}** · Version: {request['version']} · {request['employee']['name']} ({request['employee']['department']})")
        st.text('Source: ' + request['source'])
        st.text('Business purpose: ' + request['justification'])
        show_assessment(row['assessment'], 'dashboard')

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
            st.dataframe(history, width='stretch', hide_index=True)
        else:
            st.caption('No reviewer overrides recorded.')

with chat_tab:
    st.subheader('Tell us what you need')
    st.caption('Example: I need VS Code latest via Homebrew for developing the internal billing service.')
    st.caption('Guided intake runs locally. The optional model receives only catalog software ID and validated version; business purpose and identity stay local.')
    use_model = st.checkbox('Use configured model to normalize public software identifiers', value=False)
    if 'chat_draft' not in st.session_state:
        st.session_state.chat_draft = {}
        st.session_state.chat_messages = []
    if st.button('Start a new chat request'):
        st.session_state.chat_draft = {}
        st.session_state.chat_messages = []
        for key in ['software', 'version', 'source', 'justification']:
            st.session_state.pop('chat_' + key, None)
        st.rerun()
    for role, message in st.session_state.chat_messages:
        with st.chat_message(role):
            st.write(message)
    draft = st.session_state.chat_draft
    field = missing(draft)
    if field:
        st.info(QUESTIONS[field])
    message = st.chat_input('Describe your request or answer the question', disabled=field is None, max_chars=4000)
    if message:
        if draft:
            draft[field] = message.strip()
        else:
            draft.update(extract(message))
        st.session_state.chat_messages.append(('user', redact(message)))
        if use_model:
            draft, note = normalize_with_model(draft)
            st.session_state.chat_messages.append(('assistant', note))
        next_field = missing(draft)
        st.session_state.chat_messages.append(('assistant', QUESTIONS[next_field] if next_field else 'Please confirm or edit the proposed request below.'))
        st.session_state.chat_draft = draft
        st.rerun()
    if missing(draft) is None:
        st.subheader('Proposed request — confirm before submitting')
        st.caption(f"Identity from session: {employee['name']} · {employee['department']}")
        with st.form('chat_confirmation'):
            proposed = {key: st.text_area(label, draft[key], key='chat_' + key) for key, label in [('software', 'Software'), ('version', 'Version'), ('source', 'Source'), ('justification', 'Business purpose')]}
            confirmed = st.form_submit_button('Confirm and submit request', type='primary')
        if confirmed:
            if not all(value.strip() for value in proposed.values()):
                st.error('All fields are required.')
            else:
                rid, a = submit(proposed | {'employee': employee.copy()})
                st.success(f'Chat request #{rid} saved through the same policy workflow.')
                show_assessment(a, 'chat')
