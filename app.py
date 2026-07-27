"""
Soteria 360 Practice Performance Dashboard — Streamlit / Python rebuild.

Same underlying model, formulas, and demo assumptions as the HTML version
(soteria360_practice_performance_dashboard.html), reimplemented with
pandas + Plotly for a native, modern, component-rich UI.

All figures shown are illustrative demo data unless the "Uploaded Data" mode
is active with imported practice assumptions — see the sidebar for details.
Nothing here should be presented as an actual practice result until real
referral / enrollment / clinical / billing feeds are wired in (see the
"Data We Need" note at the bottom of the Insights tab).
"""

import json
import random
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# =====================================================================
# PAGE CONFIG + THEME
# =====================================================================
st.set_page_config(
    page_title="Soteria 360 Practice Performance Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = {
    "navy": "#07182B", "navy2": "#102A43", "charcoal": "#17212B",
    "blue": "#2E7CF6", "teal": "#14B8A6", "green": "#22C55E",
    "amber": "#F2A93B", "red": "#EF4444", "bg": "#F4F7FA", "muted": "#6b7c93",
}

BADGE_COLORS = {
    'green':  {'bg': 'rgba(34,197,94,0.12)',  'border': 'rgba(34,197,94,0.30)',  'fg': '#15803D'},
    'blue':   {'bg': 'rgba(46,124,246,0.12)',  'border': 'rgba(46,124,246,0.30)', 'fg': '#1D4ED8'},
    'amber':  {'bg': 'rgba(242,169,59,0.16)',  'border': 'rgba(242,169,59,0.40)', 'fg': '#B45309'},
    'red':    {'bg': 'rgba(239,68,68,0.12)',   'border': 'rgba(239,68,68,0.30)',  'fg': '#B91C1C'},
    'gray':   {'bg': 'rgba(107,124,147,0.12)', 'border': 'rgba(107,124,147,0.30)','fg': '#475569'},
}

st.markdown(f"""
<style>
.stApp {{
    background: radial-gradient(1200px 600px at 10% -10%, #eef3fa 0%, {PALETTE['bg']} 45%) fixed;
}}
.hero-banner {{
    background: linear-gradient(135deg, {PALETTE['navy']} 0%, {PALETTE['navy2']} 100%);
    padding: 28px 32px; border-radius: 16px; color: white; margin-bottom: 8px;
    box-shadow: 0 8px 24px rgba(7,24,43,0.25);
}}
.hero-banner h1 {{ margin: 0 0 6px 0; font-size: 28px; font-weight: 800; color: white; }}
.hero-banner p {{ margin: 0; color: #c7d4e3; font-size: 14.5px; }}
.demo-pill {{
    display:inline-block; margin-top:10px; padding:4px 12px; border-radius:20px;
    background: rgba(242,169,59,0.18); border:1px solid rgba(242,169,59,0.5);
    color:#F2A93B; font-size:11.5px; font-weight:700; letter-spacing:.3px;
}}

/* KPI / metric cards */
div[data-testid="stVerticalBlockBorderWrapper"]:has(div[data-testid="stMetric"]) {{
    border: none !important; background: transparent !important; padding: 0 !important;
}}
div[data-testid="stMetric"] {{
    position: relative; overflow: hidden;
    background: linear-gradient(165deg, #ffffff 0%, #f7fafd 100%);
    border: 1px solid rgba(16,42,67,0.07);
    border-radius: 14px;
    padding: 18px 18px 14px 18px;
    box-shadow: 0 1px 2px rgba(16,42,67,0.05), 0 8px 20px rgba(16,42,67,0.05);
    transition: transform .16s ease, box-shadow .16s ease;
}}
div[data-testid="stMetric"]::before {{
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, {PALETTE['blue']}, {PALETTE['teal']});
}}
div[data-testid="stMetric"]:hover {{
    transform: translateY(-3px);
    box-shadow: 0 2px 4px rgba(16,42,67,0.06), 0 14px 28px rgba(16,42,67,0.10);
}}
div[data-testid="stMetric"] label[data-testid="stMetricLabel"] p {{
    font-size: 12px !important; font-weight: 700 !important; letter-spacing: .35px;
    text-transform: uppercase; color: {PALETTE['muted']} !important;
}}
div[data-testid="stMetricValue"] {{
    font-size: 25px !important; font-weight: 800 !important; color: {PALETTE['navy']} !important;
}}
div[data-testid="stMetricDelta"] {{ font-size: 12.5px !important; font-weight: 600 !important; }}

/* status pills (used via badge_md) */
.status-pill {{
    display:inline-flex; align-items:center; gap:6px;
    padding: 3px 11px; border-radius: 999px; font-size: 11.5px; font-weight: 700;
    letter-spacing: .2px; margin-top: 2px;
}}
.status-pill .dot {{ width:6px; height:6px; border-radius:50%; background: currentColor; }}

/* section headings */
.section-kicker {{ color: {PALETTE['teal']}; font-weight:800; font-size:11.5px; letter-spacing:.6px; text-transform:uppercase; margin-bottom:2px;}}
.section-heading {{ color: {PALETTE['navy']}; font-weight:800; font-size:22px; margin: 0 0 4px 0; }}
.section-sub {{ color: {PALETTE['muted']}; font-size:13.5px; margin-bottom:14px; }}

/* generic bordered containers (pipeline cards, etc.) */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) {{
    border-radius: 14px;
}}

/* tabs */
button[data-baseweb="tab"] {{ font-weight: 600; font-size: 14px; }}
button[data-baseweb="tab"][aria-selected="true"] {{ color: {PALETTE['blue']}; }}
div[data-baseweb="tab-highlight"] {{ background-color: {PALETTE['blue']} !important; }}
</style>
""", unsafe_allow_html=True)

# =====================================================================
# CONSTANTS (ported 1:1 from the HTML build's assumptions)
# =====================================================================
TODAY = date(2026, 7, 26)
MONTHS_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

CPT_RATES = {
    '99495': 216, '99496': 293,
    '99213': 92, '99214': 129, '99215': 183,
    '99453': 21, '99454': 52, '99457': 50, '99458': 41,
    '99490': 62, '99491': 83,
}
CPT_LABELS = {
    '99495': 'TCM – Moderate Complexity', '99496': 'TCM – High Complexity',
    '99213': 'E&M – Established, 20-29 min', '99214': 'E&M – Established, 30-39 min', '99215': 'E&M – Established, 40-54 min',
    '99453': 'RPM – Device Setup', '99454': 'RPM – Device Supply', '99457': 'RPM – Treatment Mgmt, first 20 min', '99458': "RPM – Treatment Mgmt, add'l 20 min",
    '99490': 'CCM – 20 min clinical staff time', '99491': 'CCM – 30 min physician/QHP time',
}
REFERRAL_SOURCES = ['Hospital Discharge', 'Skilled Nursing Facility', 'Inpatient Rehab Facility', 'Emergency Department', 'Direct Physician Referral']
PAYERS = ['Medicare (Traditional)', 'Medicare Advantage - Humana', 'Medicare Advantage - UnitedHealthcare', 'Medicaid', 'Commercial - Aetna', 'Commercial - Cigna']
PROGRAMS = [
    {'name': 'Transitional Care Management', 'weight': 0.70},
    {'name': 'Chronic Care Management', 'weight': 0.18},
    {'name': 'Remote Patient Monitoring', 'weight': 0.12},
]
SEASONALITY_BY_CAL_MONTH = [0.90, 0.88, 0.97, 1.00, 1.03, 1.06, 1.02, 0.96, 1.05, 1.10, 1.14, 1.22]  # Jan..Dec

DEFAULT_CONFIG = {
    'feePct': 20,
    'collectionTargetPct': 89,
    'readmissionBenchmarkPct': 15,
    'cadenceTarget': 5,
    'practices': [
        {'name': 'Harborview Transitional Care', 'facility': 'Harborview Regional Medical Center', 'facilityType': 'Hospital',
         'baseReferrals': 9, 'monthlyGrowth': 0.11, 'conversion': 0.34, 'readmission': 0.042, 'collectionStart': 0.62, 'collectionEnd': 0.84, 'capacity': 130, 'monthlyTargetRevenue': 34000, 'profile': 'Exceptional referral growth'},
        {'name': 'Gulf Coast Medical Partners', 'facility': 'Gulf Coast Memorial Hospital', 'facilityType': 'Hospital',
         'baseReferrals': 10, 'monthlyGrowth': 0.07, 'conversion': 0.416, 'readmission': 0.061, 'collectionStart': 0.70, 'collectionEnd': 0.88, 'capacity': 120, 'monthlyTargetRevenue': 33000, 'profile': 'Highest enrollment conversion'},
        {'name': 'Sunrise Internal Medicine', 'facility': "St. Andrew's Rehabilitation Hospital", 'facilityType': 'Inpatient Rehab Facility',
         'baseReferrals': 8, 'monthlyGrowth': 0.065, 'conversion': 0.30, 'readmission': 0.038, 'collectionStart': 0.66, 'collectionEnd': 0.80, 'capacity': 110, 'monthlyTargetRevenue': 29000, 'profile': 'Strong clinical activity'},
        {'name': 'Palm Ridge Post-Acute Care', 'facility': 'Palm Ridge Skilled Nursing', 'facilityType': 'Skilled Nursing Facility',
         'baseReferrals': 7, 'monthlyGrowth': 0.05, 'conversion': 0.28, 'readmission': 0.108, 'collectionStart': 0.55, 'collectionEnd': 0.71, 'capacity': 95, 'monthlyTargetRevenue': 26000, 'profile': 'Largest financial optimization opportunity'},
        {'name': 'Lakeside Family Health', 'facility': 'Lakeside Community Hospital', 'facilityType': 'Hospital',
         'baseReferrals': 6, 'monthlyGrowth': 0.075, 'conversion': 0.33, 'readmission': 0.072, 'collectionStart': 0.68, 'collectionEnd': 0.91, 'capacity': 100, 'monthlyTargetRevenue': 27000, 'profile': 'Improving collections'},
        {'name': 'Meridian Senior Care', 'facility': 'Meridian Post-Acute Rehab', 'facilityType': 'Inpatient Rehab Facility',
         'baseReferrals': 5, 'monthlyGrowth': 0.04, 'conversion': 0.26, 'readmission': 0.095, 'collectionStart': 0.60, 'collectionEnd': 0.735, 'capacity': 85, 'monthlyTargetRevenue': 22000, 'profile': 'Most-improved case study'},
    ],
}
PRACTICE_FIELDS = ['baseReferrals', 'monthlyGrowth', 'conversion', 'readmission', 'collectionStart', 'collectionEnd', 'capacity', 'monthlyTargetRevenue']


def build_all_months():
    months, y, m = [], 2025, 8
    while (y < TODAY.year) or (y == TODAY.year and m <= TODAY.month):
        months.append(f"{y}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


ALL_MONTHS = build_all_months()


def days_in_month(y, m):
    nxt = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    return (nxt - date(y, m, 1)).days


def add_days(d, n):
    return d + timedelta(days=n)


def month_key(d):
    return f"{d.year}-{d.month:02d}"


def month_label(key):
    y, m = key.split('-')
    return f"{MONTHS_SHORT[int(m) - 1]} {y}"


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def medicare_type_of(payer):
    if payer.startswith('Medicare Advantage'):
        return 'Medicare Advantage'
    if payer == 'Medicare (Traditional)':
        return 'Medicare (Traditional)'
    return 'N/A'


def fmt_usd0(v):
    return "—" if v is None else f"${round(v):,}"


def fmt_pct1(v):
    return "—" if v is None else f"{v:.1f}%"


def fmt_signed(v, suffix=''):
    if v is None:
        return 'n/a'
    return f"{'+' if v >= 0 else ''}{v:.1f}{suffix}"


# =====================================================================
# DATA GENERATION  (patient-level simulation, mirrors the HTML build)
# =====================================================================
def generate_demo_data(config, seed=20260726):
    rng = random.Random(seed)
    patients, visits = [], []
    seq = 1

    for practice in config['practices']:
        for idx, mk in enumerate(ALL_MONTHS):
            y, m = map(int, mk.split('-'))
            is_current = (y == TODAY.year and m == TODAY.month)
            days_total = days_in_month(y, m)
            days_elapsed = TODAY.day if is_current else days_total
            month_fraction = days_elapsed / days_total

            growth = (1 + practice['monthlyGrowth']) ** idx
            seasonal = SEASONALITY_BY_CAL_MONTH[(m - 1) % 12]
            noise = 0.85 + rng.random() * 0.3
            expected_referrals = practice['baseReferrals'] * growth * seasonal * noise
            if is_current:
                expected_referrals *= month_fraction
            referral_count = max(0, round(expected_referrals))

            t = idx / (len(ALL_MONTHS) - 1) if len(ALL_MONTHS) > 1 else 0
            collection_rate_base = practice['collectionStart'] + (practice['collectionEnd'] - practice['collectionStart']) * t

            for _ in range(referral_count):
                day = 1 + int(rng.random() * (days_elapsed if is_current else days_total))
                referral_date = date(y, m, day)
                payer = PAYERS[int(rng.random() * len(PAYERS))]
                is_ma = payer.startswith('Medicare Advantage')
                total_w = sum(p['weight'] for p in PROGRAMS)
                r = rng.random() * total_w
                program = PROGRAMS[-1]['name']
                for p in PROGRAMS:
                    r -= p['weight']
                    if r <= 0:
                        program = p['name']
                        break
                source = REFERRAL_SOURCES[int(rng.random() * len(REFERRAL_SOURCES))]

                auth_required = is_ma
                auth_approved = (rng.random() < 0.88) if auth_required else True
                eligible = rng.random() < 0.93
                converted = eligible and auth_approved and (rng.random() < practice['conversion'])

                enrollment_date, status, disenroll_date, readmitted = None, 'Referred Only', None, False
                patient_visits = []

                if converted:
                    lag = 3 + int(rng.random() * 18)
                    enrollment_date = add_days(referral_date, lag)
                    if enrollment_date <= TODAY:
                        engagement_end = add_days(enrollment_date, 90)
                        status = 'Enrolled - Completed (90-Day)' if engagement_end < TODAY else 'Enrolled - Active'

                        if rng.random() < practice['readmission']:
                            rday = 2 + int(rng.random() * 28)
                            rd = add_days(enrollment_date, rday)
                            if rd <= TODAY:
                                readmitted, status, disenroll_date = True, 'Disenrolled', rd

                        visit_horizon = min(engagement_end, TODAY)
                        tcm_code = '99496' if rng.random() < 0.45 else '99495'
                        tcm_visits = 2 if rng.random() < 0.85 else 1
                        for tv in range(tcm_visits):
                            vd = add_days(enrollment_date, 3 + tv * 6 + int(rng.random() * 3))
                            if vd <= visit_horizon:
                                patient_visits.append({'date': vd, 'type': 'Transitional Care Management', 'cpt': tcm_code})

                        if program == 'Remote Patient Monitoring':
                            patient_visits.append({'date': add_days(enrollment_date, 5), 'type': 'Remote Patient Monitoring', 'cpt': '99453'})
                            md = add_days(enrollment_date, 30)
                            while md <= visit_horizon:
                                patient_visits.append({'date': md, 'type': 'Remote Patient Monitoring', 'cpt': '99454'})
                                patient_visits.append({'date': add_days(md, 2), 'type': 'Remote Patient Monitoring', 'cpt': '99457'})
                                md = add_days(md, 30)
                        elif program == 'Chronic Care Management':
                            md = add_days(enrollment_date, 20)
                            while md <= visit_horizon:
                                patient_visits.append({'date': md, 'type': 'Chronic Care Management', 'cpt': '99490'})
                                md = add_days(md, 30)

                        ed = add_days(enrollment_date, 18)
                        while ed <= visit_horizon:
                            em_code = ['99213', '99213', '99214', '99214', '99215'][int(rng.random() * 5)]
                            patient_visits.append({'date': ed, 'type': 'Evaluation & Management', 'cpt': em_code})
                            ed = add_days(ed, 28 + int(rng.random() * 10))
                    else:
                        enrollment_date, status = None, 'Referred Only'

                for v in patient_visits:
                    allowable = CPT_RATES.get(v['cpt'], 100)
                    cr = clamp(collection_rate_base + (rng.random() - 0.5) * 0.12, 0.30, 0.98)
                    v['allowable'] = allowable
                    v['billed'] = allowable
                    v['collected'] = round(allowable * cr, 2)

                pid = f"P{seq:05d}"
                seq += 1
                patients.append({
                    'id': pid, 'practice': practice['name'], 'facility': practice['facility'], 'facilityType': practice['facilityType'],
                    'payer': payer, 'medicareType': medicare_type_of(payer), 'program': program, 'referralSource': source,
                    'referralDate': referral_date, 'referralMonth': month_key(referral_date),
                    'converted': converted, 'enrollmentDate': enrollment_date,
                    'enrollmentMonth': month_key(enrollment_date) if enrollment_date else None,
                    'status': status, 'disenrollDate': disenroll_date, 'readmitted': readmitted,
                    'numVisits': len(patient_visits),
                })
                for v in patient_visits:
                    visits.append({
                        'patientId': pid, 'practice': practice['name'], 'facility': practice['facility'],
                        'payer': payer, 'medicareType': medicare_type_of(payer), 'program': program,
                        'referralSource': source, 'status': status,
                        'date': v['date'], 'month': month_key(v['date']), 'type': v['type'], 'cpt': v['cpt'],
                        'allowable': v['allowable'], 'billed': v['billed'], 'collected': v['collected'],
                    })

    patients_df = pd.DataFrame(patients)
    visits_df = pd.DataFrame(visits)
    return patients_df, visits_df


@st.cache_data(show_spinner="Generating demo data…")
def cached_demo_data(config_json):
    config = json.loads(config_json)
    return generate_demo_data(config)


# =====================================================================
# AGGREGATION HELPERS  (same formulas as the HTML build)
# =====================================================================
def in_scope(series, month_set):
    return series.isin(month_set) if month_set is not None else pd.Series(True, index=series.index)


def count_referrals(p, ms):
    return int(in_scope(p['referralMonth'], ms).sum())


def count_enrollments(p, ms):
    mask = p['converted'] & p['enrollmentMonth'].notna()
    if ms is not None:
        mask &= p['enrollmentMonth'].isin(ms)
    return int(mask.sum())


def count_active(p, ms):
    mask = p['status'] == 'Enrolled - Active'
    if ms is not None:
        mask &= p['enrollmentMonth'].isin(ms)
    return int(mask.sum())


def scoped_visits(v, patient_ids, ms):
    out = v[v['patientId'].isin(patient_ids)]
    if ms is not None:
        out = out[out['month'].isin(ms)]
    return out


def sum_billing(v):
    if v.empty:
        return {'allowable': 0.0, 'billed': 0.0, 'collected': 0.0}
    return {'allowable': v['allowable'].sum(), 'billed': v['billed'].sum(), 'collected': v['collected'].sum()}


def readmission_rate(p, ms):
    enrolled = p[p['converted'] & p['enrollmentMonth'].notna()]
    if ms is not None:
        enrolled = enrolled[enrolled['enrollmentMonth'].isin(ms)]
    if enrolled.empty:
        return None
    return float(enrolled['readmitted'].sum() / len(enrolled) * 100)


def conversion_rate(p, ms):
    referred = p[in_scope(p['referralMonth'], ms)]
    if referred.empty:
        return None
    return float(referred['converted'].sum() / len(referred) * 100)


def visits_per_patient(p, v_all, ms):
    enrolled = p[p['converted'] & p['enrollmentMonth'].notna()]
    if ms is not None:
        enrolled = enrolled[enrolled['enrollmentMonth'].isin(ms)]
    if enrolled.empty:
        return None
    total_visits = v_all[v_all['patientId'].isin(enrolled['id'])].shape[0]
    return total_visits / len(enrolled)


def cadence_compliance_rate(p, v_all, ms, cadence_target):
    completed = p[p['converted'] & (p['status'] == 'Enrolled - Completed (90-Day)')]
    if ms is not None:
        completed = completed[completed['enrollmentMonth'].isin(ms)]
    if completed.empty:
        return None
    counts = v_all.groupby('patientId').size()
    met = completed['id'].map(lambda pid: counts.get(pid, 0) >= cadence_target).sum()
    return float(met / len(completed) * 100)


def net_revenue_per_patient(p, v_all, ms, fee_pct, scenario_mult):
    enrolled = p[p['converted'] & p['enrollmentMonth'].notna()]
    if ms is not None:
        enrolled = enrolled[enrolled['enrollmentMonth'].isin(ms)]
    if enrolled.empty:
        return None
    v = v_all[v_all['patientId'].isin(enrolled['id'])]
    collected = v['collected'].sum() * scenario_mult
    return collected * (1 - fee_pct / 100) / len(enrolled)


def pct_change(cur, prev):
    if prev in (None, 0) or cur is None:
        return None
    return (cur - prev) / prev * 100


def previous_scope(months_in_scope):
    if not months_in_scope:
        return None
    first_idx = ALL_MONTHS.index(months_in_scope[0])
    span = len(months_in_scope)
    prev_start = first_idx - span
    if prev_start < 0:
        return None
    return set(ALL_MONTHS[prev_start:first_idx])


def period_to_month_set(period):
    if period == 'All Time':
        return None
    idx_now = len(ALL_MONTHS) - 1
    if period == 'Year to Date':
        return set(mk for mk in ALL_MONTHS if mk.startswith(str(TODAY.year)))
    n = {'Last 3 Months': 3, 'Last 6 Months': 6, 'Last 12 Months': 12}.get(period)
    if n is None:
        return None
    return set(ALL_MONTHS[max(0, idx_now - n + 1):idx_now + 1])


def scoped_months(ms):
    return [mk for mk in ALL_MONTHS if ms is None or mk in ms]


def classify_change(delta_pct, good_dir):
    if delta_pct is None:
        return 'New / Building Baseline', 'gray'
    adj = good_dir * delta_pct
    if adj >= 15:
        return 'Strong Growth', 'green'
    if adj >= 5:
        return 'Accelerating', 'green'
    if adj > -2:
        return 'Stable', 'blue'
    if adj >= -10:
        return 'Opportunity to Optimize', 'amber'
    return 'Management Attention', 'red'


def classify_level(value, target, good_dir):
    if value is None:
        return 'Insufficient Data', 'gray'
    adj = good_dir * (value - target)
    if adj >= 5:
        return 'Above Target', 'green'
    if adj >= 0:
        return 'On Track', 'blue'
    if adj >= -5:
        return 'Opportunity to Optimize', 'amber'
    return 'Management Attention', 'red'


def score_band(score):
    if score is None:
        return 'Insufficient Data', 'gray'
    if score >= 85:
        return 'Exceptional Performance', 'green'
    if score >= 70:
        return 'Strong Performance', 'green'
    if score >= 55:
        return 'Improving', 'amber'
    return 'Management Attention', 'red'


def badge_md(label, cls):
    c = BADGE_COLORS[cls]
    return (
        f'<span class="status-pill" style="background:{c["bg"]}; '
        f'border:1px solid {c["border"]}; color:{c["fg"]};">'
        f'<span class="dot"></span>{label}</span>'
    )


SCORE_WEIGHTS = [
    ('refGrowth', 'Referral Growth', 0.20), ('enrGrowth', 'Enrollment Growth', 0.20),
    ('conversion', 'Referral Conversion', 0.15), ('cadence', 'Clinical Visit Completion', 0.15),
    ('readmission', 'Readmission Performance', 0.15), ('collection', 'Collection Performance', 0.15),
]


def scale_growth_to_100(pct):
    return None if pct is None else clamp(50 + pct, 0, 100)


def scale_level_to_100(value, target, good_dir):
    if value is None:
        return None
    ratio = value / target if good_dir > 0 else target / max(value, 0.01)
    return clamp(ratio * 100, 0, 100)


def compute_performance_score(p, v_all, ms, prev_ms, config):
    ref_delta = pct_change(count_referrals(p, ms), count_referrals(p, prev_ms)) if prev_ms else None
    enr_delta = pct_change(count_enrollments(p, ms), count_enrollments(p, prev_ms)) if prev_ms else None
    conv = conversion_rate(p, ms)
    cadence = cadence_compliance_rate(p, v_all, ms, config['cadenceTarget'])
    readm = readmission_rate(p, ms)
    bill = sum_billing(scoped_visits(v_all, p['id'], ms))
    coll_rate = (bill['collected'] / bill['billed'] * 100) if bill['billed'] else None

    components = {
        'refGrowth': scale_growth_to_100(ref_delta), 'enrGrowth': scale_growth_to_100(enr_delta),
        'conversion': None if conv is None else clamp(conv / 45 * 100, 0, 100),
        'cadence': cadence,
        'readmission': None if readm is None else scale_level_to_100(readm, config['readmissionBenchmarkPct'], -1),
        'collection': None if coll_rate is None else scale_level_to_100(coll_rate, config['collectionTargetPct'], 1),
    }
    available = [(k, l, w) for k, l, w in SCORE_WEIGHTS if components[k] is not None]
    if not available:
        return None, components
    total_w = sum(w for _, _, w in available)
    score = sum(components[k] * w for k, _, w in available) / total_w
    return score, components


def ar_aging_buckets(v):
    buckets = {'0-30': 0.0, '31-60': 0.0, '61-90': 0.0, '90+': 0.0}
    if v.empty:
        return buckets
    outstanding = v['billed'] - v['collected']
    age_days = (pd.Timestamp(TODAY) - pd.to_datetime(v['date'])).dt.days
    for out, age in zip(outstanding, age_days):
        if out <= 0:
            continue
        if age <= 30:
            buckets['0-30'] += out
        elif age <= 60:
            buckets['31-60'] += out
        elif age <= 90:
            buckets['61-90'] += out
        else:
            buckets['90+'] += out
    return buckets


def projected_90day_revenue(p, v_all, config, scenario_mult):
    completed = p[p['status'] == 'Enrolled - Completed (90-Day)']
    active = p[p['status'] == 'Enrolled - Active']
    if completed.empty or active.empty:
        return None, None
    cv = v_all[v_all['patientId'].isin(completed['id'])]
    avg_billed = cv['billed'].sum() / len(completed)
    b = sum_billing(cv)
    base_rate = (b['collected'] / b['billed']) if b['billed'] else config['collectionTargetPct'] / 100
    avg_collect_rate = clamp(base_rate * scenario_mult, 0.1, 0.99)
    gross = avg_billed * len(active)
    net = gross * avg_collect_rate * (1 - config['feePct'] / 100)
    return gross, net


def scenario_multiplier(scenario, config):
    if scenario == 'Conservative':
        return 0.85
    if scenario == 'Target Performance':
        return (config['collectionTargetPct'] / 100) / 0.80
    return 1.0


# =====================================================================
# SESSION STATE / CONFIG
# =====================================================================
if 'config' not in st.session_state:
    st.session_state.config = json.loads(json.dumps(DEFAULT_CONFIG))
if 'data_mode' not in st.session_state:
    st.session_state.data_mode = 'Demo Data'
if 'overrides' not in st.session_state:
    st.session_state.overrides = {}

config = st.session_state.config
effective_config = json.loads(json.dumps(config))
practice_quality = {}
for pr in effective_config['practices']:
    ov = st.session_state.overrides.get(pr['name'])
    if ov:
        pr.update(ov)
        practice_quality[pr['name']] = 'Partially Simulated'
    else:
        practice_quality[pr['name']] = 'Demonstration Data'

patients_df, visits_df = cached_demo_data(json.dumps(effective_config, sort_keys=True))
patients_df['enrollmentDate'] = pd.to_datetime(patients_df['enrollmentDate'])
PRACTICE_NAMES = [p['name'] for p in effective_config['practices']]

# =====================================================================
# SIDEBAR — FILTERS + DATA MODE + EDIT ASSUMPTIONS
# =====================================================================
with st.sidebar:
    st.markdown("### Soteria 360")
    st.caption("Practice Performance Dashboard — filters apply across every tab.")

    data_mode = st.radio("Data Mode", ['Demo Data', 'Uploaded Data'], index=0 if st.session_state.data_mode == 'Demo Data' else 1, horizontal=True)
    st.session_state.data_mode = data_mode
    if data_mode == 'Uploaded Data' and not st.session_state.overrides:
        st.info("No assumption overrides imported yet — showing Demonstration Data as a fallback. Import an assumptions CSV below to switch practices to Partially Simulated.")

    st.divider()
    f_practice = st.selectbox("Practice", ['All Practices'] + PRACTICE_NAMES)
    f_facility = st.selectbox("Facility", ['All Facilities'] + sorted(patients_df['facility'].unique().tolist()))
    f_program = st.selectbox("Program", ['All Programs'] + [p['name'] for p in PROGRAMS])
    f_payer = st.selectbox("Payer", ['All Payers'] + PAYERS)
    f_medicare = st.selectbox("Medicare Type", ['All', 'Medicare (Traditional)', 'Medicare Advantage'])
    f_status = st.selectbox("Status", ['All Statuses', 'Referred Only', 'Enrolled - Active', 'Enrolled - Completed (90-Day)', 'Disenrolled'])
    f_referral_source = st.selectbox("Referral Source", ['All Sources'] + REFERRAL_SOURCES)
    f_period = st.selectbox("Reporting Period", ['Last 6 Months', 'Last 3 Months', 'Last 12 Months', 'Year to Date', 'All Time'], index=0)
    f_scenario = st.selectbox("Scenario", ['Current Performance', 'Conservative', 'Target Performance'])

    st.divider()
    with st.expander("Edit Assumptions"):
        st.caption("Adjust global targets and per-practice demo assumptions. Changes regenerate the simulated dataset.")
        config['feePct'] = st.number_input("Soteria Fee (%)", 0, 100, config['feePct'])
        config['collectionTargetPct'] = st.number_input("Collection Target (%)", 0, 100, config['collectionTargetPct'])
        config['readmissionBenchmarkPct'] = st.number_input("Readmission Benchmark (%)", 0, 100, config['readmissionBenchmarkPct'])
        config['cadenceTarget'] = st.number_input("Visit Cadence Target (# visits / 90 days)", 1, 20, config['cadenceTarget'])

        st.markdown("**Per-practice assumptions**")
        chosen_pr = st.selectbox("Practice to edit", PRACTICE_NAMES, key="edit_practice_select")
        pr_cfg = next(p for p in config['practices'] if p['name'] == chosen_pr)
        c1, c2 = st.columns(2)
        with c1:
            pr_cfg['baseReferrals'] = st.number_input("Base Referrals / Month", 0, 100, int(pr_cfg['baseReferrals']))
            pr_cfg['conversion'] = st.slider("Conversion Rate", 0.0, 1.0, float(pr_cfg['conversion']))
            pr_cfg['readmission'] = st.slider("Readmission Rate", 0.0, 1.0, float(pr_cfg['readmission']))
            pr_cfg['capacity'] = st.number_input("Capacity", 0, 500, int(pr_cfg['capacity']))
        with c2:
            pr_cfg['monthlyGrowth'] = st.slider("Monthly Growth", -0.2, 0.3, float(pr_cfg['monthlyGrowth']))
            pr_cfg['collectionStart'] = st.slider("Collection Rate (start)", 0.0, 1.0, float(pr_cfg['collectionStart']))
            pr_cfg['collectionEnd'] = st.slider("Collection Rate (end)", 0.0, 1.0, float(pr_cfg['collectionEnd']))
            pr_cfg['monthlyTargetRevenue'] = st.number_input("Monthly Target Revenue ($)", 0, 200000, int(pr_cfg['monthlyTargetRevenue']))

        bcol1, bcol2 = st.columns(2)
        with bcol1:
            if st.button("Reset to Default", width='stretch'):
                st.session_state.config = json.loads(json.dumps(DEFAULT_CONFIG))
                st.session_state.overrides = {}
                st.rerun()
        with bcol2:
            if st.button("Regenerate Data", width='stretch', type="primary"):
                st.cache_data.clear()
                st.rerun()

        st.markdown("**Import / Export**")
        template_df = pd.DataFrame([{'practice': p['name'], **{f: p[f] for f in PRACTICE_FIELDS}} for p in DEFAULT_CONFIG['practices']])
        st.download_button("Download Blank Assumptions Template", template_df.to_csv(index=False), "assumptions_template.csv", "text/csv", width='stretch')

        uploaded_assumptions = st.file_uploader("Import Assumptions CSV", type=['csv'])
        if uploaded_assumptions is not None:
            try:
                up_df = pd.read_csv(uploaded_assumptions)
                new_overrides = {}
                for _, row in up_df.iterrows():
                    name = row['practice']
                    new_overrides[name] = {f: row[f] for f in PRACTICE_FIELDS if f in up_df.columns and pd.notna(row[f])}
                st.session_state.overrides = new_overrides
                st.session_state.data_mode = 'Uploaded Data'
                st.success(f"Imported assumption overrides for {len(new_overrides)} practice(s).")
                st.cache_data.clear()
            except Exception as e:
                st.error(f"Could not parse that file: {e}")

        exp_c1, exp_c2 = st.columns(2)
        with exp_c1:
            st.download_button("Export Demo Patients CSV", patients_df.to_csv(index=False), "soteria360_demo_patients.csv", "text/csv", width='stretch')
        with exp_c2:
            st.download_button("Export Demo Data JSON", patients_df.to_json(orient='records', date_format='iso'), "soteria360_demo_data.json", "application/json", width='stretch')

# =====================================================================
# APPLY FILTERS
# =====================================================================
mask = pd.Series(True, index=patients_df.index)
if f_practice != 'All Practices':
    mask &= patients_df['practice'] == f_practice
if f_facility != 'All Facilities':
    mask &= patients_df['facility'] == f_facility
if f_program != 'All Programs':
    mask &= patients_df['program'] == f_program
if f_payer != 'All Payers':
    mask &= patients_df['payer'] == f_payer
if f_medicare != 'All':
    mask &= patients_df['medicareType'] == f_medicare
if f_status != 'All Statuses':
    mask &= patients_df['status'] == f_status
if f_referral_source != 'All Sources':
    mask &= patients_df['referralSource'] == f_referral_source

scoped_patients = patients_df[mask]
month_set = period_to_month_set(f_period)
scoped_v = scoped_visits(visits_df, scoped_patients['id'], month_set)
months_in_scope = scoped_months(month_set)
prev_month_set = previous_scope(months_in_scope)
scenario_mult = scenario_multiplier(f_scenario, config)

# =====================================================================
# HERO HEADER
# =====================================================================
demo_active = st.session_state.data_mode == 'Demo Data' or not st.session_state.overrides
st.markdown(f"""
<div class="hero-banner">
  <h1>Soteria 360 Practice Performance Dashboard</h1>
  <p>Referral, enrollment, clinical, and financial performance across the Soteria 360 partner network.</p>
  <span class="demo-pill">{'⬤ DEMO DATA — FOR ILLUSTRATION ONLY' if demo_active else '⬤ PARTIALLY SIMULATED — using imported assumption overrides'}</span>
</div>
""", unsafe_allow_html=True)

TAB_NAMES = ["Overview & Score", "Growth", "Clinical", "Financial & Collections", "Per-Patient Economics", "Practice Comparison", "Progress, Pipeline & Insights"]
tabs = st.tabs(TAB_NAMES)

# =====================================================================
# TAB 1 — OVERVIEW & SCORE
# =====================================================================
with tabs[0]:
    st.markdown('<div class="section-kicker">Executive Overview</div><div class="section-heading">Portfolio Performance at a Glance</div><div class="section-sub">Referral, enrollment, clinical, and financial KPIs for the selected practice and reporting period.</div>', unsafe_allow_html=True)

    def kpi_calc(name):
        if name == 'referrals':
            return count_referrals(scoped_patients, month_set)
        if name == 'enrollments':
            return count_enrollments(scoped_patients, month_set)
        if name == 'conversion':
            return conversion_rate(scoped_patients, month_set)
        if name == 'active':
            return count_active(scoped_patients, month_set)
        if name == 'visits':
            return len(scoped_v)
        if name == 'readmission':
            return readmission_rate(scoped_patients, month_set)
        if name == 'visitsPerPatient':
            return visits_per_patient(scoped_patients, scoped_v, month_set)
        if name == 'grossRevenue':
            return sum_billing(scoped_v)['allowable']
        if name == 'collected':
            return sum_billing(scoped_v)['collected']
        if name == 'collectionRate':
            b = sum_billing(scoped_v)
            return (b['collected'] / b['billed'] * 100) if b['billed'] else None
        if name == 'outstanding':
            b = sum_billing(scoped_v)
            return b['billed'] - b['collected']
        if name == 'netRevPerPatient':
            return net_revenue_per_patient(scoped_patients, scoped_v, month_set, config['feePct'], scenario_mult)
        if name == 'proj90':
            return projected_90day_revenue(scoped_patients, scoped_v, config, scenario_mult)[0]
        if name == 'projNet':
            return projected_90day_revenue(scoped_patients, scoped_v, config, scenario_mult)[1]

    def kpi_prev(name):
        if prev_month_set is None:
            return None
        if name == 'referrals':
            return count_referrals(scoped_patients, prev_month_set)
        if name == 'enrollments':
            return count_enrollments(scoped_patients, prev_month_set)
        if name == 'active':
            return count_active(scoped_patients, prev_month_set)
        if name == 'visits':
            return len(scoped_visits(visits_df, scoped_patients['id'], prev_month_set))
        if name == 'grossRevenue':
            return sum_billing(scoped_visits(visits_df, scoped_patients['id'], prev_month_set))['allowable']
        if name == 'collected':
            return sum_billing(scoped_visits(visits_df, scoped_patients['id'], prev_month_set))['collected']
        if name == 'outstanding':
            b = sum_billing(scoped_visits(visits_df, scoped_patients['id'], prev_month_set))
            return b['billed'] - b['collected']
        return None

    KPI_DEFS = [
        ('referrals', 'Total Referrals', 1, 'growth', None, lambda v: f"{v:,}"),
        ('enrollments', 'New Enrollments', 1, 'growth', None, lambda v: f"{v:,}"),
        ('conversion', 'Referral-to-Enrollment Conversion', 1, 'level', 35, fmt_pct1),
        ('active', 'Active Patients', 1, 'growth', None, lambda v: f"{v:,}"),
        ('visits', 'Total Clinical Visits', 1, 'growth', None, lambda v: f"{v:,}"),
        ('readmission', 'Readmission Rate', -1, 'level', config['readmissionBenchmarkPct'], fmt_pct1),
        ('visitsPerPatient', 'Visits per Enrolled Patient', 1, 'level', config['cadenceTarget'], lambda v: f"{v:.1f}"),
        ('grossRevenue', 'Gross (Allowable) Revenue', 1, 'growth', None, fmt_usd0),
        ('collected', 'Amount Collected', 1, 'growth', None, fmt_usd0),
        ('collectionRate', 'Collection Rate', 1, 'level', config['collectionTargetPct'], fmt_pct1),
        ('outstanding', 'Outstanding Balance', -1, 'growth', None, fmt_usd0),
        ('netRevPerPatient', 'Net Revenue per Patient', 1, 'growth', None, fmt_usd0),
        ('proj90', 'Projected 90-Day Revenue', 1, 'projection', None, fmt_usd0),
        ('projNet', 'Projected Net Revenue to Practice', 1, 'projection', None, fmt_usd0),
    ]

    cols = st.columns(4)
    for i, (key, label, good_dir, kind, target, fmt) in enumerate(KPI_DEFS):
        val = kpi_calc(key)
        prev = kpi_prev(key)
        with cols[i % 4]:
            with st.container(border=True):
                if kind == 'level' and target is not None:
                    lbl, cls = classify_level(val, target, good_dir)
                    delta_str = f"target {target}{'%' if isinstance(target, float) or key in ('conversion','readmission','collectionRate') else ''}"
                elif prev is not None:
                    delta = pct_change(val, prev)
                    lbl, cls = classify_change(delta, good_dir)
                    delta_str = fmt_signed(delta, '%') + " vs prior"
                else:
                    lbl, cls = ('New / Building Baseline', 'gray') if kind != 'projection' else ('Estimate', 'blue')
                    delta_str = None
                st.metric(label, fmt(val) if val is not None else "—", delta=delta_str if kind != 'level' else None)
                st.markdown(badge_md(lbl, cls), unsafe_allow_html=True)

    st.divider()
    st.markdown('<div class="section-kicker">Composite Scoring</div><div class="section-heading">Practice Performance Score</div>', unsafe_allow_html=True)
    score, components = compute_performance_score(scoped_patients, scoped_v, month_set, prev_month_set, config)
    if score is None:
        st.info("Not enough historical data in the current filter scope to calculate a Practice Performance Score.")
    else:
        band_label, band_cls = score_band(score)
        sc1, sc2 = st.columns([1, 3])
        with sc1:
            st.metric("Practice Performance Score", f"{round(score)} / 100")
            st.markdown(badge_md(band_label, band_cls), unsafe_allow_html=True)
        with sc2:
            comp_cols = st.columns(3)
            for i, (key, label, weight) in enumerate(SCORE_WEIGHTS):
                v = components[key]
                with comp_cols[i % 3]:
                    st.caption(f"{label} ({int(weight*100)}%)")
                    st.progress(0 if v is None else int(clamp(v, 0, 100)) / 100, text=("n/a" if v is None else f"{v:.0f}/100"))
        n_avail = sum(1 for k, _, _ in SCORE_WEIGHTS if components[k] is not None)
        st.caption(f"Based on {n_avail} of {len(SCORE_WEIGHTS)} weighted components in the current scope.")

# =====================================================================
# TAB 2 — GROWTH
# =====================================================================
with tabs[1]:
    st.markdown('<div class="section-kicker">Growth Momentum</div><div class="section-heading">Enrollment &amp; Referral Performance</div><div class="section-sub">Monthly referral and enrollment trends, conversion performance, and source/payer mix.</div>', unsafe_allow_html=True)

    months = months_in_scope if months_in_scope else ALL_MONTHS
    ref_series = [count_referrals(scoped_patients, {mk}) for mk in months]
    enr_series = [count_enrollments(scoped_patients, {mk}) for mk in months]
    conv_series = [conversion_rate(scoped_patients, {mk}) for mk in months]
    active_series = [count_active(scoped_patients, {mk}) for mk in months]
    labels = [month_label(mk) for mk in months]

    fig = go.Figure()
    fig.add_bar(x=labels, y=ref_series, name='Referrals', marker_color='#cfe0f7')
    fig.add_bar(x=labels, y=enr_series, name='Enrollments', marker_color=PALETTE['blue'])
    fig.add_trace(go.Scatter(x=labels, y=conv_series, name='Conversion %', yaxis='y2', mode='lines+markers', line=dict(color=PALETTE['amber'])))
    fig.update_layout(
        barmode='group', height=380, margin=dict(l=10, r=10, t=30, b=10),
        yaxis=dict(title='Count'), yaxis2=dict(title='Conversion %', overlaying='y', side='right'),
        legend=dict(orientation='h', yanchor='bottom', y=1.02),
    )
    st.plotly_chart(fig, width='stretch')

    gc1, gc2, gc3 = st.columns(3)
    with gc1:
        fig2 = go.Figure(go.Scatter(x=labels, y=active_series, fill='tozeroy', line=dict(color=PALETTE['blue'])))
        fig2.update_layout(title='Active Patients by Month', height=280, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig2, width='stretch')
    with gc2:
        fig3 = go.Figure(go.Scatter(x=labels, y=conv_series, fill='tozeroy', line=dict(color=PALETTE['teal'])))
        fig3.update_layout(title='Conversion Rate Trend', height=280, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig3, width='stretch')
    with gc3:
        enrolled_scope = scoped_patients[scoped_patients['converted'] & scoped_patients['enrollmentMonth'].notna()]
        if month_set is not None:
            enrolled_scope = enrolled_scope[enrolled_scope['enrollmentMonth'].isin(month_set)]
        if len(enrolled_scope):
            counts = enrolled_scope['facility'].value_counts()
            fig4 = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=0.6))
            fig4.update_layout(title='Enrollment by Facility', height=280, margin=dict(l=10, r=10, t=40, b=10), showlegend=True)
            st.plotly_chart(fig4, width='stretch')
        else:
            st.info("No enrollments in scope.")

    gc4, gc5 = st.columns(2)
    for col, field, title in [(gc4, 'payer', 'Enrollment by Payer'), (gc5, 'referralSource', 'Enrollment by Referral Source')]:
        with col:
            enrolled_scope = scoped_patients[scoped_patients['converted'] & scoped_patients['enrollmentMonth'].notna()]
            if month_set is not None:
                enrolled_scope = enrolled_scope[enrolled_scope['enrollmentMonth'].isin(month_set)]
            if len(enrolled_scope):
                counts = enrolled_scope[field].value_counts()
                fig5 = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=0.6))
                fig5.update_layout(title=title, height=300, margin=dict(l=10, r=10, t=40, b=10))
                st.plotly_chart(fig5, width='stretch')
            else:
                st.info("No enrollments in scope.")

# =====================================================================
# TAB 3 — CLINICAL
# =====================================================================
with tabs[2]:
    st.markdown('<div class="section-kicker">Clinical Activity</div><div class="section-heading">Clinical Outcomes &amp; Visit Cadence</div><div class="section-sub">Visit volume, visit-type mix, cadence compliance, and readmission performance versus benchmark.</div>', unsafe_allow_html=True)

    if scoped_patients.empty:
        st.info("No patients in the current filter scope.")
    else:
        months = months_in_scope if months_in_scope else ALL_MONTHS
        labels = [month_label(mk) for mk in months]
        VISIT_TYPES = ['Transitional Care Management', 'Evaluation & Management', 'Remote Patient Monitoring', 'Chronic Care Management']
        colors = {'Transitional Care Management': PALETTE['blue'], 'Evaluation & Management': PALETTE['teal'], 'Remote Patient Monitoring': '#8B5CF6', 'Chronic Care Management': PALETTE['amber']}

        cc1, cc2 = st.columns([2, 1])
        with cc1:
            fig = go.Figure()
            for vt in VISIT_TYPES:
                series = [len(scoped_visits(visits_df[visits_df['type'] == vt], scoped_patients['id'], {mk})) for mk in months]
                fig.add_bar(x=labels, y=series, name=vt, marker_color=colors[vt])
            fig.update_layout(barmode='stack', height=380, title='Clinical Visits by Month (by Visit Type)', margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation='h', yanchor='bottom', y=1.02))
            st.plotly_chart(fig, width='stretch')
        with cc2:
            readm = readmission_rate(scoped_patients, month_set)
            benchmark = config['readmissionBenchmarkPct']
            st.metric("Readmission Performance", fmt_pct1(readm))
            if readm is not None:
                lbl, cls = ("Below Benchmark", "green") if readm < benchmark else ("Above Benchmark", "amber")
                st.markdown(badge_md(lbl, cls), unsafe_allow_html=True)
                st.progress(min(1.0, readm / (benchmark * 2)), text=f"Benchmark: {benchmark}%")
            vpp_series = [visits_per_patient(scoped_patients, visits_df, {mk}) for mk in months]
            fig_vpp = go.Figure(go.Scatter(x=labels, y=vpp_series, line=dict(color=PALETTE['blue'])))
            fig_vpp.update_layout(height=160, margin=dict(l=10, r=10, t=10, b=10), title="Visits / Patient by Month")
            st.plotly_chart(fig_vpp, width='stretch')

        cc3, cc4 = st.columns(2)
        with cc3:
            cadence_series = [cadence_compliance_rate(scoped_patients, visits_df, {mk}, config['cadenceTarget']) for mk in months]
            fig_cad = go.Figure(go.Bar(x=labels, y=cadence_series, marker_color=PALETTE['teal']))
            fig_cad.update_layout(title="Patients Meeting Intended Visit Cadence", height=300, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_cad, width='stretch')
        with cc4:
            by_practice = []
            for name in PRACTICE_NAMES:
                pr_patients = patients_df[patients_df['practice'] == name]
                v_count = len(scoped_visits(visits_df, pr_patients['id'], month_set))
                by_practice.append((name, v_count))
            fig_bp = go.Figure(go.Bar(y=[b[0] for b in by_practice], x=[b[1] for b in by_practice], orientation='h', marker_color=PALETTE['blue']))
            fig_bp.update_layout(title="Clinical Activity by Practice (ignores Practice filter)", height=300, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_bp, width='stretch')

# =====================================================================
# TAB 4 — FINANCIAL & COLLECTIONS
# =====================================================================
with tabs[3]:
    st.markdown('<div class="section-kicker">Financial Opportunity</div><div class="section-heading">Revenue Flow &amp; Financial Performance</div><div class="section-sub">Allowable, billed, collected, and outstanding revenue.</div>', unsafe_allow_html=True)

    bill = sum_billing(scoped_v)
    if not bill['billed']:
        st.info("No billing activity in the current filter scope.")
    else:
        fee = bill['collected'] * (config['feePct'] / 100)
        net_to_practice = bill['collected'] - fee
        outstanding = bill['billed'] - bill['collected']

        fcols = st.columns(5)
        for col, (label, val) in zip(fcols, [
            ("Gross Allowable", bill['allowable']), ("Billed", bill['billed']), ("Collected", bill['collected']),
            ("Soteria Fee", fee), ("Net to Practice", net_to_practice),
        ]):
            with col:
                st.metric(label, fmt_usd0(val))
        st.caption(f"Outstanding balance: {fmt_usd0(outstanding)}")

        aging = ar_aging_buckets(scoped_v)
        ag_cols = st.columns(4)
        for col, (bucket, amt) in zip(ag_cols, aging.items()):
            with col:
                st.metric(f"A/R Aging {bucket} days", fmt_usd0(amt))

        st.divider()
        months = months_in_scope if months_in_scope else ALL_MONTHS
        labels = [month_label(mk) for mk in months]
        allow_series = [sum_billing(scoped_visits(visits_df, scoped_patients['id'], {mk}))['allowable'] for mk in months]
        coll_series = [sum_billing(scoped_visits(visits_df, scoped_patients['id'], {mk}))['collected'] for mk in months]

        fc1, fc2 = st.columns(2)
        with fc1:
            fig = go.Figure()
            fig.add_bar(x=labels, y=allow_series, name='Allowable', marker_color='#dbe6f5')
            fig.add_bar(x=labels, y=coll_series, name='Collected', marker_color=PALETTE['green'])
            fig.update_layout(barmode='group', title='Allowable vs. Collected Revenue', height=340, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig, width='stretch')
        with fc2:
            by_practice = []
            for name in PRACTICE_NAMES:
                pr_patients = patients_df[patients_df['practice'] == name]
                b = sum_billing(scoped_visits(visits_df, pr_patients['id'], month_set))
                by_practice.append((name, b['allowable']))
            fig_bp = go.Figure(go.Bar(y=[b[0] for b in by_practice], x=[b[1] for b in by_practice], orientation='h', marker_color=PALETTE['blue']))
            fig_bp.update_layout(title="Revenue by Practice (ignores Practice filter)", height=340, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_bp, width='stretch')

        fc3, fc4, fc5 = st.columns(3)
        with fc3:
            by_type = scoped_v.groupby('type')['allowable'].sum()
            fig = go.Figure(go.Pie(labels=by_type.index, values=by_type.values, hole=0.6))
            fig.update_layout(title="Revenue by Service Category", height=300, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig, width='stretch')
        with fc4:
            by_cpt = scoped_v.groupby('cpt')['allowable'].sum().sort_values(ascending=True)
            fig = go.Figure(go.Bar(y=[f"{c} — {CPT_LABELS.get(c,'')}" for c in by_cpt.index], x=by_cpt.values, orientation='h', marker_color=PALETTE['teal']))
            fig.update_layout(title="Revenue by CPT Code", height=300, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig, width='stretch')
        with fc5:
            by_payer = scoped_v.groupby('payer')['allowable'].sum()
            fig = go.Figure(go.Pie(labels=by_payer.index, values=by_payer.values, hole=0.6))
            fig.update_layout(title="Revenue by Payer", height=300, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig, width='stretch')

        st.divider()
        st.markdown('<div class="section-kicker">Collection Performance</div><div class="section-heading">Collection Rate vs. Target</div>', unsafe_allow_html=True)
        cur_rate = bill['collected'] / bill['billed'] * 100
        prev_v = scoped_visits(visits_df, scoped_patients['id'], prev_month_set) if prev_month_set else pd.DataFrame()
        prev_bill = sum_billing(prev_v) if prev_month_set else None
        prev_rate = (prev_bill['collected'] / prev_bill['billed'] * 100) if prev_bill and prev_bill['billed'] else None
        target = config['collectionTargetPct']
        gap_dollars = bill['billed'] * (target / 100 - cur_rate / 100)
        badge_lbl, badge_cls = classify_level(cur_rate, target, 1)

        col1, col2 = st.columns([2, 1])
        with col1:
            bars_x, bars_y, bars_c = [], [], []
            if prev_rate is not None:
                bars_x.append('Prior Period'); bars_y.append(prev_rate); bars_c.append('#dbe6f5')
            bars_x.append('Current Period'); bars_y.append(cur_rate); bars_c.append(PALETTE['blue'])
            bars_x.append(f'Target ({target}%)'); bars_y.append(target); bars_c.append(PALETTE['amber'])
            fig = go.Figure(go.Bar(x=bars_x, y=bars_y, marker_color=bars_c, text=[f"{v:.1f}%" for v in bars_y], textposition='outside'))
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10), yaxis=dict(range=[0, 105]))
            st.plotly_chart(fig, width='stretch')
            if prev_rate is None:
                st.caption("Prior-period comparison isn't available for the selected reporting period — switch to Last 3/6/12 Months for a prior-period bar.")
        with col2:
            st.metric("Current Collection Rate", f"{cur_rate:.1f}%")
            st.markdown(badge_md(badge_lbl, badge_cls), unsafe_allow_html=True)
            if gap_dollars > 0:
                st.caption(f"Closing the gap to the {target}% target represents an estimated **{fmt_usd0(gap_dollars)}** of additional collectable revenue in the current scope.")
            else:
                st.caption(f"Collections are performing at or above the {target}% illustrative target in the current scope.")

# =====================================================================
# TAB 5 — PER-PATIENT ECONOMICS
# =====================================================================
with tabs[4]:
    st.markdown('<div class="section-kicker">Per-Patient Economics</div><div class="section-heading">90-Day Patient Economics</div><div class="section-sub">Modeled revenue per enrolled patient across a standard 90-day engagement.</div>', unsafe_allow_html=True)

    completed = scoped_patients[scoped_patients['status'] == 'Enrolled - Completed (90-Day)']
    if completed.empty:
        st.info("No completed 90-day patients in the current filter scope yet.")
    else:
        cv = scoped_visits(visits_df, completed['id'], None)
        total90 = sum_billing(cv)
        n = len(completed)
        rev_at_target = total90['billed'] * scenario_mult * (config['collectionTargetPct'] / 100) * (1 - config['feePct'] / 100) if total90['billed'] else 0

        rows = [
            ("Completed 90-Day Patients", f"{n:,}"),
            ("Avg. Billed Revenue / Patient", fmt_usd0(total90['billed'] / n if n else None)),
            ("Avg. Collected Revenue / Patient", fmt_usd0(total90['collected'] / n if n else None)),
            (f"Revenue at Target Collection Rate ({config['collectionTargetPct']}%)", fmt_usd0(rev_at_target)),
            ("Avg. Visits / Completed Patient", f"{(len(cv)/n):.1f}" if n else "—"),
            ("Net Revenue / Patient (after Soteria fee)", fmt_usd0((total90['collected'] * scenario_mult * (1 - config['feePct']/100)) / n if n else None)),
        ]
        st.table(pd.DataFrame(rows, columns=['Metric', 'Value']).set_index('Metric'))
        st.caption(f"Scenario applied: {f_scenario} (affects forward-looking projections and per-patient economics only, never historical actuals).")

# =====================================================================
# TAB 6 — PRACTICE COMPARISON
# =====================================================================
with tabs[5]:
    st.markdown('<div class="section-kicker">Practice Comparison</div><div class="section-heading">How Each Practice Is Performing</div><div class="section-sub">Side-by-side comparison across all six practices for the selected reporting period (ignores the Practice filter).</div>', unsafe_allow_html=True)

    comp_rows = []
    for name in PRACTICE_NAMES:
        pr_patients = patients_df[patients_df['practice'] == name]
        pr_v = scoped_visits(visits_df, pr_patients['id'], month_set)
        b = sum_billing(pr_v)
        score, _ = compute_performance_score(pr_patients, visits_df, month_set, prev_month_set, config)
        band_label, _ = score_band(score)
        comp_rows.append({
            'Practice': name,
            'Data Quality': practice_quality.get(name, 'Demonstration Data'),
            'Referrals': count_referrals(pr_patients, month_set),
            'Enrollments': count_enrollments(pr_patients, month_set),
            'Conversion %': round(conversion_rate(pr_patients, month_set) or 0, 1),
            'Active': count_active(pr_patients, month_set),
            'Visits': len(pr_v),
            'Readmission %': round(readmission_rate(pr_patients, month_set) or 0, 1),
            'Gross Revenue': round(b['allowable']),
            'Collected': round(b['collected']),
            'Collection %': round((b['collected'] / b['billed'] * 100) if b['billed'] else 0, 1),
            'Score': round(score) if score is not None else None,
            'Status': band_label,
        })
    comp_df = pd.DataFrame(comp_rows)
    st.dataframe(
        comp_df, width='stretch', hide_index=True,
        column_config={
            "Gross Revenue": st.column_config.NumberColumn(format="$%d"),
            "Collected": st.column_config.NumberColumn(format="$%d"),
            "Conversion %": st.column_config.NumberColumn(format="%.1f%%"),
            "Readmission %": st.column_config.NumberColumn(format="%.1f%%"),
            "Collection %": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )
    st.caption("Click any column header to sort. 'Data Quality' shows whether a practice is running on pure demo assumptions or has imported overrides applied.")

# =====================================================================
# TAB 7 — PROGRESS, PIPELINE & INSIGHTS
# =====================================================================
with tabs[6]:
    st.markdown('<div class="section-kicker">Operational Progress</div><div class="section-heading">What Improved</div><div class="section-sub">Computed period-over-period movement for the current filter scope.</div>', unsafe_allow_html=True)

    if prev_month_set is None:
        st.info("Select a Last 3/6/12 Months period to see period-over-period progress (no prior-period baseline exists for the current selection).")
    else:
        prev_v = scoped_visits(visits_df, scoped_patients['id'], prev_month_set)
        metrics = [
            ("Referrals", count_referrals(scoped_patients, month_set), count_referrals(scoped_patients, prev_month_set), 1, lambda v: f"{v:,}"),
            ("Enrollments", count_enrollments(scoped_patients, month_set), count_enrollments(scoped_patients, prev_month_set), 1, lambda v: f"{v:,}"),
            ("Conversion Rate", conversion_rate(scoped_patients, month_set), conversion_rate(scoped_patients, prev_month_set), 1, fmt_pct1),
            ("Readmission Rate", readmission_rate(scoped_patients, month_set), readmission_rate(scoped_patients, prev_month_set), -1, fmt_pct1),
            ("Visits / Patient", visits_per_patient(scoped_patients, scoped_v, month_set), visits_per_patient(scoped_patients, prev_v, prev_month_set), 1, lambda v: f"{v:.1f}"),
            ("Collected Revenue", sum_billing(scoped_v)['collected'], sum_billing(prev_v)['collected'], 1, fmt_usd0),
            ("Collection Rate", (lambda b: b['collected']/b['billed']*100 if b['billed'] else None)(sum_billing(scoped_v)), (lambda b: b['collected']/b['billed']*100 if b['billed'] else None)(sum_billing(prev_v)), 1, fmt_pct1),
            ("Net Rev / Patient", net_revenue_per_patient(scoped_patients, scoped_v, month_set, config['feePct'], scenario_mult), net_revenue_per_patient(scoped_patients, prev_v, prev_month_set, config['feePct'], scenario_mult), 1, fmt_usd0),
        ]
        pcols = st.columns(4)
        for i, (label, cur, prev, good_dir, fmt) in enumerate(metrics):
            delta = pct_change(cur, prev)
            lbl, cls = classify_change(delta, good_dir)
            with pcols[i % 4]:
                with st.container(border=True):
                    st.caption(label)
                    st.write(f"**{fmt(prev) if prev is not None else '—'} → {fmt(cur) if cur is not None else '—'}**")
                    st.markdown(f"{badge_md(lbl, cls)}  ({fmt_signed(delta, '%')})", unsafe_allow_html=True)

    st.divider()
    st.markdown('<div class="section-kicker">Growth Pipeline</div><div class="section-heading">Where the Next Growth Comes From</div>', unsafe_allow_html=True)
    pipe_cols = st.columns(3)
    for i, name in enumerate(PRACTICE_NAMES):
        pr_patients = patients_df[patients_df['practice'] == name]
        pr_v = scoped_visits(visits_df, pr_patients['id'], month_set)
        ref = count_referrals(pr_patients, month_set)
        enr = count_enrollments(pr_patients, month_set)
        cap = pr_patients['facility'].iloc[0] if len(pr_patients) else ''
        active_n = count_active(pr_patients, month_set)
        capacity = next(p['capacity'] for p in effective_config['practices'] if p['name'] == name)
        utilization = (active_n / capacity * 100) if capacity else None
        with pipe_cols[i % 3]:
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.caption(next(p['profile'] for p in effective_config['practices'] if p['name'] == name))
                st.write(f"Referrals: {ref} · Enrollments: {enr}")
                if utilization is not None:
                    st.progress(min(1.0, utilization / 100), text=f"Capacity utilization: {utilization:.0f}%")

    st.divider()
    st.markdown('<div class="section-kicker">Executive Insights</div><div class="section-heading">What This Tells Us</div>', unsafe_allow_html=True)

    ic1, ic2 = st.columns(2)
    with ic1:
        st.markdown("**What's Working**")
        working = []
        conv = conversion_rate(scoped_patients, month_set)
        if conv is not None and conv >= 35:
            working.append(f"Referral-to-enrollment conversion is running at {conv:.1f}%, above the illustrative 35% marker.")
        readm = readmission_rate(scoped_patients, month_set)
        if readm is not None and readm < config['readmissionBenchmarkPct']:
            working.append(f"30-day readmission rate is {readm:.1f}%, inside the {config['readmissionBenchmarkPct']}% illustrative benchmark.")
        if not working:
            working.append("No standout positive signals in the current filter scope yet — try widening the reporting period.")
        for w in working:
            st.write(f"- {w}")

        st.markdown("**Needs Attention**")
        attention = []
        b = sum_billing(scoped_v)
        coll_rate = (b['collected'] / b['billed'] * 100) if b['billed'] else None
        if coll_rate is not None and coll_rate < config['collectionTargetPct']:
            attention.append(f"Collection performance ({coll_rate:.1f}%) remains below the {config['collectionTargetPct']}% target for the current scope.")
        if readm is not None and readm >= config['readmissionBenchmarkPct']:
            attention.append(f"Readmission rate ({readm:.1f}%) is at or above the {config['readmissionBenchmarkPct']}% benchmark.")
        if not attention:
            attention.append("No metrics currently below target in this scope.")
        for a in attention:
            st.write(f"- {a}")
    with ic2:
        st.markdown("**Recommended Actions**")
        st.write(f"- Continue weekly billing reviews to close the gap to the {config['collectionTargetPct']}% collection target.")
        st.write("- Prioritize referral-source follow-up for facilities with below-median conversion this period.")
        st.write("- Monitor practices flagged 'Management Attention' in the Practice Comparison tab for readmission or collection outliers.")

    st.divider()
    with st.expander("Data We Need to Replace Demo Data With Real Results"):
        st.markdown("""
- **Referrals:** referral date, patient key, practice, referring facility/source, payer, program outcome (converted / declined / pending)
- **Enrollments:** enrollment date, program, status over time, disenrollment/completion date and reason, 30-day readmission flag
- **Clinical visits:** visit date, patient key, CPT code, visit type/program tag
- **Billing/collections:** patient/claim key, CPT code, date of service, allowable amount, billed amount, collected amount, claim status, payer
- **Reference data:** actual CPT fee schedule, actual Soteria service fee %, actual collection-rate target, actual readmission benchmark
        """)

st.divider()
st.caption("Soteria 360 Practice Performance Dashboard — Streamlit rebuild. All figures illustrative demo data unless explicitly noted as imported assumption overrides.")
