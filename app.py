import streamlit as st
from engine import assess, load_policy
from storage import save, list_requests

st.set_page_config(page_title='InstallGuard · Security Engineering', page_icon='🛡️', layout='wide')
st.title('InstallGuard')
st.caption('SOFTWARE INSTALL APPROVAL • SECURITY ENGINEERING')
with st.sidebar:
    st.header('Assessment workspace')
    st.write('Mock employee session')
    department = st.selectbox('Department', ['Engineering', 'Finance', 'Network Engineering', 'Security Engineering'])
    st.caption('Demo session switcher. Production identity must come from SSO.')
    st.caption(f"Policy {load_policy()['version']}")
employee = {'id': 'EMP-1042', 'name': 'Alex Morgan', 'department': department}

def submit(request):
    assessment = assess(request)
    return save(request, assessment), assessment

def show_assessment(a):
    st.subheader(a['decision'])
    st.metric('Risk score / 100', a['risk_score'])
    st.caption(f"Policy {a['policy_version']} • Assessed {a['assessed_at']}")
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
    rows = list_requests()
    if not rows:
        st.info('No requests yet. Submit a request to begin.')
    else:
        st.dataframe([{'ID': r['id'], 'Software': r['request']['software'], 'Department': r['request']['employee']['department'], 'Decision': r['current_decision'], 'Risk': r['assessment']['risk_score']} for r in rows], use_container_width=True, hide_index=True)
        chosen = st.selectbox('Open request', [r['id'] for r in rows])
        row = next(r for r in rows if r['id'] == chosen)
        st.write(row['request'])
        show_assessment(row['assessment'])
