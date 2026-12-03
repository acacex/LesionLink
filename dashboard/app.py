from html import escape
import json
import math
import os
from pathlib import Path
from uuid import uuid4

import streamlit as st
import retrieval_service as service


HERE = Path(__file__).resolve().parent
SECTIONS = ("Try Retrieval", "Model Evaluation", "About LesionLink")

st.set_page_config(
    page_title="LesionLink · v29",
    page_icon="🔗",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(
    "<style>" + (HERE / "styles.css").read_text(encoding="utf-8-sig") + "</style>",
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="brand"><span class="link-mark" aria-hidden="true"></span> '
    'LesionLink <span class="descriptor">Patient-specific longitudinal dermoscopic image retrieval.</span>'
    '<small>Research Demo · v29</small></div>',
    unsafe_allow_html=True,
)
# Use a rerun-aware segmented control instead of st.tabs. st.tabs changes its
# selected panel in the browser without reliably notifying Python, which makes
# repeatable page-entry animation difficult to coordinate.
if "_last_section" not in st.session_state:
    st.session_state["_last_section"] = SECTIONS[0]
if "_navigation_generation" not in st.session_state:
    st.session_state["_navigation_generation"] = 0


def on_section_change():
    selected = st.session_state.get("active_section", SECTIONS[0])
    previous = st.session_state.get("_last_section", SECTIONS[0])
    if selected != previous:
        # Leaving the retrieval page clears stale scan/result/scroll state. When
        # the user returns, the first page is a clean, stable workspace instead
        # of replaying a previous scan or inheriting a locked scroll position.
        if previous == "Try Retrieval" and selected != "Try Retrieval":
            reset()
        st.session_state["_navigation_generation"] += 1
        st.session_state["_last_section"] = selected


st.segmented_control(
    "Sections",
    options=list(SECTIONS),
    default=SECTIONS[0],
    selection_mode="single",
    required=True,
    key="active_section",
    on_change=on_section_change,
    label_visibility="collapsed",
    width="content",
)
active_section = st.session_state.get("active_section") or SECTIONS[0]
NAV_GENERATION = int(st.session_state.get("_navigation_generation", 0))

# Navigation motion is driven by a same-origin browser runtime below. The active
# glass capsule is a single moving element that follows the selected segment.


@st.cache_resource(show_spinner=False)
def manifest():
    configured = os.environ.get("LESIONLINK_RUNTIME_ROOT")
    root = Path(configured).expanduser().resolve() if configured else HERE.parent.resolve()
    try:
        return service.load_manifest(root)
    except service.runtime_loader.RuntimeErrorSafe:
        return None


@st.cache_data(show_spinner=False)
def demo_case_labels():
    """Cache the full Validation case-label list; no cases are removed or sampled."""
    loaded = manifest()
    return tuple(case.label for case in service.list_demo_cases(loaded)) if loaded else ()


def reset():
    for key in ("matches", "truth", "_scroll_to_results", "_scan_token", "result_motion_id", "_find_requested"):
        st.session_state.pop(key, None)


def request_find():
    """Queue one real retrieval; Streamlit invokes this before the next render."""
    reset()
    st.session_state["_scan_token"] = uuid4().hex
    st.session_state["_find_requested"] = True


def retrieval():
    st.markdown(
        '<div class="hero-kicker"><span class="hero-kicker-dot"></span> LONGITUDINAL IMAGE RETRIEVAL</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<h1 class="demo-head">Find the Same Lesion <em>Across Time.</em></h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="hero-subtitle">Explore how visual AI retrieves potentially corresponding lesion images across visits.</p>',
        unsafe_allow_html=True,
    )

    m = manifest()
    if m is None:
        st.error("The approved Validation runtime is unavailable.")
        return
    cases = list(demo_case_labels())
    if not cases:
        st.info("No Validation cases are available.")
        return

    # Keep selection stable across Streamlit reruns while migrating the last
    # known value from previous patch keys. The widget itself is rendered in
    # the right-hand column below, using its native label.
    case_key = "ll_case_selector_final_v23"
    if case_key not in st.session_state:
        legacy_case = st.session_state.get(
            "demo_case",
            st.session_state.get(
                "ll_case_picker_final_v22",
                st.session_state.get("case_selector_v21", st.session_state.get("ll_case_picker_final", cases[0])),
            ),
        )
        st.session_state[case_key] = legacy_case if legacy_case in cases else cases[0]
    if st.session_state.get(case_key) not in cases:
        st.session_state[case_key] = cases[0]
    case = st.session_state[case_key]

    search_requested = bool(st.session_state.pop("_find_requested", False))
    scan_token = st.session_state.get("_scan_token")

    # IMPORTANT: use the original, flat Streamlit columns structure. No nested
    # layout containers, detached Markdown labels, or key-dependent column
    # positioning. The selectbox is created directly inside the right column.
    with st.container(border=True, key="workspace"):
        preview, controls = st.columns(
            [1.08, 0.92], gap="large", vertical_alignment="center"
        )

        with preview:
            with st.container(key="query-pane"):
                st.markdown(
                    '<div class="image-label"><b>Query image</b><span>Earlier visit</span></div>',
                    unsafe_allow_html=True,
                )
                stage_key = (
                    f"query-stage-scan-{scan_token}"
                    if search_requested and scan_token
                    else "query-stage-static"
                )
                with st.container(key=stage_key):
                    st.image(service.get_query_image(m, case), width="stretch")
                    if search_requested:
                        st.markdown(
                            '<div class="scan-status" role="status" aria-live="polite">'
                            '<span class="scan-status-light"></span>'
                            '<span><b>Comparing visual features</b><small>Ranking eligible Validation images using verified local features</small></span>'
                            '<span class="scan-status-tag">SCANNING</span>'
                            '<div class="scan-progress-track" aria-hidden="true"><span></span></div></div>',
                            unsafe_allow_html=True,
                        )

        with controls:
            with st.container(key="case-controls-v23"):
                st.markdown(
                    '<div class="workspace-eyebrow">STEP 01 <span>·</span> SELECT A CASE</div>',
                    unsafe_allow_html=True,
                )
                st.subheader("Find a follow-up image", anchor=False)
                case = st.selectbox(
                    "Validation demo case",
                    cases,
                    key=case_key,
                    on_change=reset,
                    label_visibility="visible",
                )
                st.markdown(
                    '<p class="control-description">Search the next visit for the five closest visual candidates from the same participant&#39;s eligible Validation gallery.</p>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "Find Similar Images",
                    type="primary",
                    width="stretch",
                    on_click=request_find,
                    key="find_similar_images",
                )
                st.markdown(
                    '<div class="privacy-note"><span class="privacy-dot"></span> Local Validation demo · No image upload</div>',
                    unsafe_allow_html=True,
                )

    if search_requested:
        try:
            with st.spinner("Finding and ranking the closest visual candidates…"):
                result = service.top5(m, case)
                matches = list(result.matches)
                if len(matches) != 5:
                    raise RuntimeError(
                        f"Retrieval returned {len(matches)} candidates; expected exactly 5."
                    )
                for rank, match in enumerate(matches, start=1):
                    score = float(match.similarity)
                    if not math.isfinite(score):
                        raise RuntimeError(
                            f"Candidate rank {rank} has a non-finite similarity score."
                        )
            st.session_state.matches = matches
            st.session_state.result_motion_id = uuid4().hex
            st.session_state["_scroll_to_results"] = True
        except service.IntegrityError as exc:
            reset()
            st.error(f"Retrieval integrity check failed: {exc}")
            return
        except Exception as exc:
            reset()
            st.error("Retrieval did not complete. No Top-5 ranking was produced.")
            with st.expander("Technical details"):
                st.code(f"{type(exc).__name__}: {exc}")
            return

    if "matches" not in st.session_state:
        return

    if st.session_state.pop("request_truth", False):
        st.session_state.truth = service.reveal_ground_truth(m, case)

    result_id = st.session_state.get("result_motion_id", "initial")
    with st.container(key=f"results-anchor-{result_id}"):
        st.markdown(
            f'<div id="lesionlink-results-{result_id}" class="results-scroll-target" aria-hidden="true"></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="results-heading"><div><div class="workspace-eyebrow">STEP 02 · RETRIEVAL RESULTS</div>'
            '<h2>Top 5 follow-up images</h2></div>'
            '<span class="results-count">5 ranked candidates</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<p class="results-explainer">Rank 1 has the highest visual similarity. Similarity is not proof of lesion identity or diagnostic confidence.</p>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="results-review-label"><span class="results-review-dot"></span>'
            '<span><b>Top 5 visual review</b><small>Sequential image sweep · shortlist ready for human inspection</small></span>'
            '</div>',
            unsafe_allow_html=True,
        )
        with st.container(key=f"gallery-{result_id}"):
            columns = st.columns(5, gap="medium")
            for column, match in zip(columns, st.session_state.matches):
                item = service.redact(vars(match))
                with column, st.container(border=True, key=f"rank{item['rank']}"):
                    is_truth_match = "truth" in st.session_state and st.session_state.truth.rank == item["rank"]
                    badges = []
                    if item["rank"] == 1:
                        badges.append('<b class="rank-badge">HIGHEST SIMILARITY</b>')
                    if is_truth_match:
                        badges.append('<b class="truth-badge">GROUND-TRUTH MATCH</b>')
                    st.markdown(
                        f'<div class="rank-heading"><span>RANK {item["rank"]}</span>{"".join(badges)}</div>',
                        unsafe_allow_html=True,
                    )
                    st.image(item["image"], width="stretch")
                    st.markdown(
                        f'<div class="scoreline"><span>Visual similarity</span>'
                        f'<b>{item["similarity"]:.4f}</b></div>',
                        unsafe_allow_html=True,
                    )

        reveal_col, note_col = st.columns([1, 2], vertical_alignment="center")
        with reveal_col:
            st.button(
                "Reveal Validation Ground Truth",
                key="reveal_validation_ground_truth",
                type="secondary",
                width="stretch",
                on_click=lambda: st.session_state.update(request_truth=True),
            )
        with note_col:
            st.caption("Ground truth is hidden until you explicitly reveal it.")
        if "truth" in st.session_state:
            rank = st.session_state.truth.rank
            if rank:
                st.success(f"Same lesion retrieved at Rank {rank} of 5")
            else:
                st.info("The same lesion was not retrieved in the Top 5.")




def _metric_value_html(label, target, decimals, suffix, interval, prefix=""):
    final = f"{prefix}{target:.{decimals}f}{suffix}"
    return (
        '<div class="metric">'
        f'<h4>{escape(label)}</h4>'
        f'<strong class="count-up" data-target="{target}" data-decimals="{decimals}" '
        f'data-prefix="{escape(prefix, quote=True)}" data-suffix="{escape(suffix, quote=True)}" '
        f'data-final="{escape(final, quote=True)}">{escape(final)}</strong>'
        f'<span>95% CI · {escape(interval)}</span>'
        '</div>'
    )


def _metric_group_html(title, explanation, metrics, panel_class):
    cards = "".join(
        _metric_value_html(name, target, decimals, suffix, interval, prefix)
        for name, target, decimals, suffix, interval, prefix in metrics
    )
    return (
        f'<section class="metric-group eval-panel scroll-reveal {panel_class}">'
        f'<h3>{escape(title)}</h3>'
        f'<p>{escape(explanation)}</p>'
        f'<div class="metric-row">{cards}</div>'
        '</section>'
    )


def _evaluation_html(generation: int):
    micro = [
        ("Recall@1", 63.5, 1, "%", "", ""),
        ("Recall@5", 86.2, 1, "%", "", ""),
        ("MRR", 0.7342, 4, "", "", ""),
    ]
    macro = [
        ("Recall@1", 73.3, 1, "%", "", ""),
        ("Recall@5", 92.7, 1, "%", "", ""),
        ("MRR", 0.8159, 4, "", "", ""),
    ]
    protocol = """
    <div class="protocol eval-panel scroll-reveal">
      <section><h3>Validation — Model Selection</h3><p>Verified Validation results from 47 contributing participants, 2,135 queries and 74,317 query-candidate comparisons.</p></section>
      <section><h3>Independent Test</h3><p>Independent Test verification is currently blocked. Historical Test metrics are not publication-verified and are therefore not presented as verified results.</p></section>
    </div>
    """
    micro_html = _metric_group_html(
        "Validation — Micro Metrics",
        "DINOv2-small · Each query counts equally.", micro, "micro-panel"
    )
    macro_html = _metric_group_html(
        "Validation — Participant Macro Metrics",
        "DINOv2-small · Average within each participant first, then give each participant equal weight.",
        macro, "macro-panel"
    )
    explanation = (
        '<p class="evaluation-explanation eval-panel scroll-reveal">Recall@1 counts queries with the recorded match first. '
        'Recall@5 counts those with the match anywhere in the first five. Mean reciprocal rank (MRR) '
        'averages one divided by the match’s rank. Confidence intervals are not displayed here because only the verified '
        'Validation point estimates are included in this public release.</p>'
    )
    methodology = """
    <details class="methodology eval-panel scroll-reveal">
      <summary>Methodology &amp; Reproducibility</summary>
      <ol>
        <li>Choose the earlier-visit dermoscopic image as the query.</li>
        <li>DINOv2-small extracts 384 visual features per image.</li>
        <li>L2 normalization scales each feature vector to unit length. The demo loads these precomputed vectors locally.</li>
        <li>Compute cosine similarity by dot product against every eligible image from the same participant’s next visit. The frozen Validation manifest defines the gallery.</li>
        <li>Compare the entire score vector with the saved Validation scores, then rank candidates in descending order with stable ties.</li>
        <li>Display the five highest-ranked images for human review. Image bytes are checked against their recorded SHA-256 receipts before display.</li>
      </ol>
      <p><b>Model provenance.</b> Meta AI’s DINOv2-small, from the facebook/dinov2-small repository, uses the Apache 2.0 model license. The pinned revision is <code>ed25f3a31f01632728cabb09d1542f84ab7b0056</code>.</p>
    </details>
    """
    return f"""<div id="lesionlink-eval-{generation}" class="evaluation-dashboard">
      {protocol}
      {micro_html}
      {macro_html}
      {explanation}
      {methodology}
    </div>
    """

def model_evaluation(generation: int):
    with st.container(key=f"evaluation-hero-{generation}"):
        st.title("Model Evaluation", anchor=False)
        st.write("How often did the known lesion appear near the top of the next visit’s images?")
    st.html(_evaluation_html(generation))

def about_lesionlink(generation: int):
    st.title("About LesionLink", anchor=False)
    with st.container(key=f"about-editorial-{generation}"):
        st.markdown(
            """
<article class="editorial"><header class="scroll-reveal"><h2>One lesion, two visits</h2>
<p>A follow-up collection can contain many images of different lesions. Before a reviewer can study change over time, they must find the image that might correspond to the earlier visit.</p></header>
<section class="scroll-reveal"><h3>What the search contributes</h3><p>LesionLink compares visual features within one participant’s follow-up visit and brings five candidates forward for inspection. Dermatology researchers, clinicians reviewing serial images and teams studying lesion change may use the shortlist to organize their review.</p></section>
<section class="scroll-reveal"><h3>Who interprets the match?</h3><p>A qualified human reviewer must interpret each candidate in clinical or research context. Different lesions may look alike. Trusting the first result without checking can lead a clinician to compare different lesions. The correct image can also fall outside the shortlist.</p></section>
<section class="scroll-reveal"><h3>Scope of the evidence</h3><p>This prototype supports exploratory research retrieval. A similarity score cannot establish identity, detect cancer, classify malignancy or estimate disease probability. Prospective clinical validation, clinical deployment, clinical utility and improved patient outcomes have not been established.</p>
<p>The reported subgroup comparisons did not establish a significant performance difference between the General and HighRisk cohorts.</p></section>
<section class="scroll-reveal"><h3>People and privacy</h3><p>Patients’ images and metadata require protection. Cases have anonymous labels, and images are processed locally. Researchers should interpret a score as visual resemblance within the selected gallery.</p></section></article>
""",
            unsafe_allow_html=True,
        )
    with st.container(key=f"dataset-attribution-{generation}"):
        # Use a native HTML disclosure instead of Streamlit's themed expander.
        # This avoids the dark active/hover header state and keeps text legible
        # while opening, focused, hovered, and expanded. Native <details> also
        # preserves keyboard and screen-reader disclosure behavior.
        st.markdown(
            """
<div class="ll-dataset-disclosure-v17">
  <details class="ll-dataset-details-v17">
    <summary>
      <span class="ll-dataset-summary-title-v17">Dataset attribution and reuse</span>
      <span class="ll-dataset-chevron-v17" aria-hidden="true"></span>
    </summary>
    <div class="ll-dataset-details-body-v17">
      <p>Ghahari, Nima, Caffery, Liam, Betz-Stablein, Brigid, Mothershaw, Adam, Jayasinghe, Dilki, Primiero, Clare, Chandra, Shekhar S., Torrano, Joachim, Soyer, H. Peter, and Janda, Monika (2025). <em>A longitudinal dataset of tile and corresponding dermoscopic images with metadata for identifying skin cancers</em>. The University of Queensland. DOI: <span class="ll-dataset-doi-v17">10.48610/a13deaf</span>.</p>
      <p>The dataset specifies permitted reuse with acknowledgement. Its own reuse terms apply to the images and metadata. The associated research article has a separate license.</p>
    </div>
  </details>
</div>
""",
            unsafe_allow_html=True,
        )



def _browser_runtime_html(config: dict) -> str:
    """LesionLink v23 same-origin runtime for page, metric, scan, and scroll motion."""
    import json

    payload = json.dumps(config, ensure_ascii=True)
    html = r"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body><script>
(() => {
  "use strict";
  const cfg = __V14_CONFIG__;
  let host, doc;
  try {
    host = window.top;
    doc = host.document;
    if (!doc || host === window) throw new Error("Same-origin parent document unavailable");
  } catch (error) {
    window.__lesionlinkRuntimeErrorV14 = String(error);
    return;
  }

  const state = host.__lesionlinkRuntimeV23 || (host.__lesionlinkRuntimeV23 = {
    pageRuns:new Set(), metricRuns:new Set(), queryScanRuns:new Set(),
    scanRuns:new Set(), scrollRuns:new Set(), completedSequences:new Set(),
    activeSequences:new Set(), gate:null
  });
  const raf = host.requestAnimationFrame.bind(host);
  const delay = ms => new Promise(resolve => host.setTimeout(resolve, ms));
  const ease = 'cubic-bezier(.22,1,.36,1)';
  const motionOn = true; // Always enabled in the public-facing Research Demo.

  // Streamlit may mount the image fullscreen button lazily on hover. Hide it
  // both immediately and when added later, preventing the black lightbox affordance.
  function suppressImageExpandControls() {
    const selectors = [
      '.stApp [data-testid="stImage"] button',
      '.stApp [data-testid="stImage"] [role="button"]',
      '.stApp button[aria-label*="fullscreen" i]',
      '.stApp button[title*="fullscreen" i]',
      '.stApp [data-testid="stFullScreenFrame"] button',
      '.stApp [data-testid*="FullScreen"] button',
      '.stApp [data-testid*="Fullscreen"] button'
    ].join(',');
    const hide = (root) => {
      if (!root || !root.querySelectorAll) return;
      root.querySelectorAll(selectors).forEach(node => {
        node.classList.add('ll-image-expand-disabled-v23');
        node.setAttribute('aria-hidden', 'true');
        node.style.setProperty('display', 'none', 'important');
        node.style.setProperty('visibility', 'hidden', 'important');
        node.style.setProperty('pointer-events', 'none', 'important');
      });
    };
    hide(doc);
    if (!host.__lesionlinkImageExpandObserverV23 && doc.body) {
      const observer = new host.MutationObserver(records => {
        for (const record of records) {
          record.addedNodes.forEach(node => {
            if (node.nodeType === 1) {
              if (node.matches && node.matches(selectors)) {
                node.classList.add('ll-image-expand-disabled-v23');
                node.setAttribute('aria-hidden', 'true');
                node.style.setProperty('display', 'none', 'important');
                node.style.setProperty('visibility', 'hidden', 'important');
                node.style.setProperty('pointer-events', 'none', 'important');
              }
              hide(node);
            }
          });
        }
      });
      observer.observe(doc.body, {childList:true, subtree:true});
      host.__lesionlinkImageExpandObserverV23 = observer;
    }
  }
  suppressImageExpandControls();

  function animateAndRestore(element, keyframes, timing) {
    if (!element || typeof element.animate !== 'function') return null;
    const animation = element.animate(keyframes, {...timing, fill:'both'});
    animation.finished.then(() => {
      // The final keyframe equals the natural style; cancel removes the fill effect
      // so hover transforms and responsive layout remain fully interactive.
      try { animation.cancel(); } catch (_) {}
    }).catch(() => undefined);
    return animation;
  }

  // ---------------- Smooth FLIP navigation indicator (v21) ----------------
  // Measure the selected native segmented button and glide one glass capsule
  // from its previous geometry to the new geometry. No layout-affecting left/width
  // animation: only transform/opacity are animated on the compositor.
  const navMotion = host.__lesionlinkNavMotionV21 || (host.__lesionlinkNavMotionV21 = {
    generation:null, position:null, trackWidth:0, trackHeight:0
  });
  function installNavigationIndicator(attempt = 0) {
    if (navMotion.generation === cfg.generation) return;
    const widget = doc.querySelector('.st-key-active_section');
    const track = widget && (
      widget.querySelector('[data-testid="stSegmentedControl"]') ||
      widget.querySelector('[role="radiogroup"]') || widget
    );
    if (!widget || !track) {
      if (attempt < 120) host.setTimeout(() => installNavigationIndicator(attempt + 1), 50);
      else host.__lesionlinkNavigationMotionDebugV21 = {status:'nav-widget-not-found', generation:cfg.generation};
      return;
    }
    const buttons = Array.from(track.querySelectorAll('button')).filter(button => {
      const rect = button.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0 && /Try Retrieval|Model Evaluation|About LesionLink/.test(button.textContent || '');
    });
    const selected = buttons.find(button =>
      button.getAttribute('aria-pressed') === 'true' ||
      button.getAttribute('aria-checked') === 'true' ||
      (button.getAttribute('data-testid') || '').includes('Active') ||
      (button.textContent || '').trim() === cfg.section
    );
    if (buttons.length < 3 || !selected) {
      if (attempt < 120) host.setTimeout(() => installNavigationIndicator(attempt + 1), 50);
      else host.__lesionlinkNavigationMotionDebugV21 = {
        status:'nav-buttons-not-ready', generation:cfg.generation,
        buttons:buttons.length, selectedFound:!!selected
      };
      return;
    }

    const trackRect = track.getBoundingClientRect();
    const selectedRect = selected.getBoundingClientRect();
    const destination = {
      left:selectedRect.left - trackRect.left + track.scrollLeft,
      top:selectedRect.top - trackRect.top + track.scrollTop,
      width:selectedRect.width,
      height:selectedRect.height
    };
    track.style.position = 'relative';
    track.style.isolation = 'isolate';
    track.style.overflow = 'visible';

    track.querySelectorAll(':scope > .ll-nav-sliding-glass-v19, :scope > .ll-nav-sliding-glass-v20, :scope > .ll-nav-sliding-glass-v21').forEach(node => node.remove());
    const indicator = doc.createElement('div');
    indicator.className = 'll-nav-sliding-glass-v21';
    indicator.setAttribute('aria-hidden','true');
    Object.assign(indicator.style, {
      left:`${destination.left}px`, top:`${destination.top}px`,
      width:`${destination.width}px`, height:`${destination.height}px`,
      transformOrigin:'0 0', opacity:'1'
    });
    track.prepend(indicator);

    buttons.forEach(button => {
      button.style.position = 'relative';
      button.style.zIndex = '2';
      button.style.background = 'transparent';
      button.style.boxShadow = 'none';
      button.classList.toggle('ll-nav-current-v21', button === selected);
    });

    const hasPrevious = navMotion.position && navMotion.generation !== null && navMotion.trackWidth > 0;
    const ratio = hasPrevious ? trackRect.width / navMotion.trackWidth : 1;
    const previous = hasPrevious ? {
      left:navMotion.position.left * ratio,
      top:destination.top,
      width:navMotion.position.width * ratio,
      height:destination.height
    } : destination;
    const deltaX = destination.left - previous.left;
    const deltaY = destination.top - previous.top;
    const moving = hasPrevious && navMotion.generation !== cfg.generation &&
      (Math.abs(deltaX) > 1 || Math.abs(previous.width - destination.width) > 1);

    const fromTransform = `translate3d(${previous.left - destination.left}px,${previous.top - destination.top}px,0) scale(${destination.width ? previous.width / destination.width : 1},${destination.height ? previous.height / destination.height : 1})`;
    const distance = Math.hypot(deltaX, deltaY) + Math.abs(previous.width - destination.width) * .35;
    const duration = moving ? Math.max(880, Math.min(1180, Math.round(820 + distance * .62))) : 620;
    const frames = moving ? [
      {transform:fromTransform, opacity:.92, offset:0},
      {transform:'translate3d(0,0,0) scale(1,1)', opacity:1, offset:1}
    ] : [
      {transform:'translate3d(0,2px,0) scale(.985,.97)', opacity:.35, offset:0},
      {transform:'translate3d(0,0,0) scale(1,1)', opacity:1, offset:1}
    ];
    const navAnimation = indicator.animate(frames, {
      duration,
      easing:'cubic-bezier(.22,1,.36,1)',
      fill:'both'
    });

    const sheen = doc.createElement('span');
    sheen.className = 'll-nav-indicator-sheen-v21';
    indicator.appendChild(sheen);
    if (moving) sheen.animate([
      {transform:'translate3d(-150%,0,0) skewX(-16deg)', opacity:0},
      {transform:'translate3d(0,0,0) skewX(-16deg)', opacity:.4, offset:.44},
      {transform:'translate3d(190%,0,0) skewX(-16deg)', opacity:0}
    ], {duration:Math.round(duration * 1.05), easing:'cubic-bezier(.22,1,.36,1)'});

    selected.animate([
      {transform:'translate3d(0,1px,0) scale(.995)'},
      {transform:'translate3d(0,-.5px,0) scale(1.004)', offset:.78},
      {transform:'translate3d(0,0,0) scale(1)'}
    ], {duration:Math.round(duration * .72), easing:'cubic-bezier(.22,1,.36,1)'});

    navMotion.position = destination;
    navMotion.trackWidth = trackRect.width;
    navMotion.trackHeight = trackRect.height;
    navMotion.generation = cfg.generation;
    host.__lesionlinkNavigationMotionDebugV21 = {
      status:'animating', generation:cfg.generation, section:cfg.section,
      buttonCount:buttons.length, from:previous, to:destination,
      movingIndicator:true, duration, transformBased:true, easing:'cubic-bezier(.22,1,.36,1)'
    };
    navAnimation.finished.then(() => {
      indicator.style.transform = 'translate3d(0,0,0) scale(1,1)';
      try { navAnimation.cancel(); } catch (_) {}
      host.__lesionlinkNavigationMotionDebugV21 = {
        status:'completed', generation:cfg.generation, section:cfg.section,
        buttonCount:buttons.length, to:destination, movingIndicator:true, transformBased:true, duration
      };
    }).catch(() => undefined);
  }
  installNavigationIndicator();

  // ---------------- Full-page entrance: identical treatment for all sections ----------------
  function animateSection(attempt = 0) {
    const runKey = `page:${cfg.generation}`;
    if (state.pageRuns.has(runKey)) return;
    const marker = doc.querySelector(`[data-lesionlink-page-generation="${cfg.generation}"]`);
    let root = doc.querySelector(`[class~="st-key-page-content-${cfg.generation}"]`);
    if (!root && marker) root = marker.closest('[class*="st-key-page-content-"]');
    if (!root && marker) root = marker.parentElement && marker.parentElement.parentElement;
    if (!root) {
      if (attempt < 100) host.setTimeout(() => animateSection(attempt + 1), 50);
      else host.__lesionlinkPageDebugV14 = {status:'page-root-not-found', section:cfg.section, generation:cfg.generation};
      return;
    }
    if (typeof root.animate !== 'function') {
      host.__lesionlinkPageDebugV14 = {status:'waapi-unavailable', section:cfg.section, generation:cfg.generation};
      return;
    }
    state.pageRuns.add(runKey);
    const animations = [];
    animations.push(animateAndRestore(root, [
      {opacity:.02, transform:'translate3d(0,38px,0) scale(.988)', filter:'blur(3px)'},
      {opacity:.72, transform:'translate3d(0,9px,0) scale(.997)', filter:'blur(1px)', offset:.68},
      {opacity:1, transform:'translate3d(0,0,0) scale(1)', filter:'blur(0px)'}
    ], {duration:1080, easing:ease}));

    const selectors = cfg.section === 'Try Retrieval'
      ? ['.hero-kicker','.demo-head','.hero-subtitle','.st-key-workspace']
      : cfg.section === 'Model Evaluation'
      ? ['h1','.evaluation-dashboard > .protocol','.micro-panel','.macro-panel','.evaluation-explanation','.baseline-panel','.paired-panel','.methodology']
      : ['h1','.editorial header','.editorial section:nth-of-type(1)','.editorial section:nth-of-type(2)',
         '.editorial section:nth-of-type(3)','.editorial section:nth-of-type(4)','[class*="st-key-dataset-attribution-"]'];
    const targets = [];
    for (const selector of selectors) {
      const element = root.querySelector(selector);
      if (element && !targets.includes(element)) targets.push(element);
    }
    targets.forEach((element, index) => {
      const fromY = cfg.section === 'Try Retrieval' && element.classList.contains('demo-head') ? 32 : 25;
      const anim = animateAndRestore(element, [
        {opacity:0, transform:`translate3d(0,${fromY}px,0) scale(.985)`, filter:'blur(2.5px)'},
        {opacity:1, transform:'translate3d(0,0,0) scale(1)', filter:'blur(0px)'}
      ], {duration:900, delay:90 * index, easing:ease});
      if (anim) animations.push(anim);
    });
    host.__lesionlinkPageDebugV14 = {
      status:'started', section:cfg.section, generation:cfg.generation,
      rootFound:true, targetCount:targets.length, targetNames:selectors
    };
    Promise.all(animations.filter(Boolean).map(a => a.finished.catch(() => undefined))).then(() => {
      host.__lesionlinkPageDebugV14 = {
        status:'completed', section:cfg.section, generation:cfg.generation,
        rootFound:true, targetCount:targets.length
      };
    });
  }
  // Page entrance is armed by generation-specific CSS emitted before the page
  // container, avoiding a flash of unanimated text on first render.
  host.__lesionlinkPageDebugV14 = {status:'css-first-paint-armed', section:cfg.section, generation:cfg.generation};


  // Scroll-triggered reveal: observe the nearest REAL scrollable ancestor
  // used by Streamlit, rather than assuming the document viewport is the scroller.
  function nearestScrollRoot(element) {
    let node = element ? element.parentElement : null;
    while (node && node !== doc.body && node !== doc.documentElement) {
      const style = host.getComputedStyle(node);
      const scrollable = /(auto|scroll|overlay)/.test(style.overflowY) && node.scrollHeight > node.clientHeight + 2;
      if (scrollable) return node;
      node = node.parentElement;
    }
    return null;
  }
  function installScrollReveal(attempt = 0) {
    const runKey = `scroll-reveals:${cfg.generation}`;
    if (state.revealRuns && state.revealRuns.has(runKey)) return;
    const selectors = [
      '.scroll-reveal',
      `[class*="st-key-evaluation-hero-${cfg.generation}"]`,
      `[class*="st-key-dataset-attribution-${cfg.generation}"]`
    ];
    const nodes = Array.from(new Set(selectors.flatMap(selector => Array.from(doc.querySelectorAll(selector)))));
    if (!nodes.length) {
      if (attempt < 100) host.setTimeout(() => installScrollReveal(attempt + 1), 60);
      else host.__lesionlinkScrollRevealDebugV14 = {status:'no-reveal-targets', generation:cfg.generation};
      return;
    }
    if (!state.revealRuns) state.revealRuns = new Set();
    state.revealRuns.add(runKey);
    doc.documentElement.classList.add('ll-v14-runtime-ready');
    const root = nearestScrollRoot(nodes[0]);
    const debug = host.__lesionlinkScrollRevealDebugV14 = {
      status:'observing', generation:cfg.generation, targets:nodes.length,
      root:root ? (root.getAttribute('data-testid') || root.className || root.tagName) : 'document-viewport',
      revealed:0
    };
    const reveal = node => {
      if (node.dataset.llV14Revealed === '1') return;
      node.dataset.llV14Revealed = '1';
      node.classList.remove('ll-v14-reveal-pending');
      node.classList.add('ll-v14-reveal-visible');
      // KPI values and baseline bars begin only when their own panel scrolls
      // into view, so the bar animation is still visible when judges reach it.
      startMetricsForPanel(node);
      const animation = animateAndRestore(node, [
        {opacity:0, transform:'translate3d(0,34px,0) scale(.99)', filter:'blur(2.5px)'},
        {opacity:1, transform:'translate3d(0,0,0) scale(1)', filter:'blur(0px)'}
      ], {duration:920, easing:ease});
      debug.revealed += 1;
      if (debug.revealed >= nodes.length) debug.status = 'completed';
      return animation;
    };
    if (!host.IntersectionObserver) {
      nodes.forEach(reveal);
      debug.status = 'visible-fallback';
      return;
    }
    const observer = new host.IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        reveal(entry.target);
      }
      if (debug.revealed >= nodes.length) observer.disconnect();
    }, {root, rootMargin:'0px 0px -9% 0px', threshold:0.06});
    nodes.forEach(node => {
      node.classList.remove('ll-v14-reveal-visible');
      node.classList.add('ll-v14-reveal-pending');
      observer.observe(node);
    });
    state.revealObservers = state.revealObservers || new Map();
    state.revealObservers.set(runKey, observer);
    // Safety release: if the observer is disrupted by a browser/Streamlit DOM
    // replacement, reveal remaining content rather than leaving text hidden.
    host.setTimeout(() => {
      nodes.filter(node => node.dataset.llV14Revealed !== '1').forEach(reveal);
      observer.disconnect();
    }, 15000);
  }
  if (cfg.section === 'Model Evaluation' || cfg.section === 'About LesionLink') installScrollReveal();

  // ---------------- Metrics animate when their own panel enters the viewport ----------------
  function startMetricsForPanel(panel) {
    if (!panel) return;
    let panelKey = null;
    if (panel.classList.contains('micro-panel')) panelKey = 'micro';
    else if (panel.classList.contains('macro-panel')) panelKey = 'macro';
    else if (panel.classList.contains('baseline-panel')) panelKey = 'baseline';
    else if (panel.classList.contains('paired-panel')) panelKey = 'paired';
    if (!panelKey) return;

    const runKey = `metrics:${cfg.generation}:${panelKey}`;
    if (state.metricRuns.has(runKey)) return;
    const counters = Array.from(panel.querySelectorAll('.count-up[data-target]'));
    const bars = Array.from(panel.querySelectorAll('.bar-fill[data-bar-target]'));
    if (!counters.length && !bars.length) return;
    if (panelKey === 'baseline' && bars.length !== 3) {
      host.__lesionlinkMetricsDebugV15 = {
        status:'baseline-bars-not-found', generation:cfg.generation,
        panel:panelKey, counters:counters.length, bars:bars.length
      };
      return;
    }

    state.metricRuns.add(runKey);
    const format = (element, value) =>
      (element.dataset.prefix || '') + value.toFixed(Number(element.dataset.decimals || 0)) +
      (element.dataset.suffix || '');
    counters.forEach(element => { element.textContent = format(element, 0); });
    bars.forEach(bar => { bar.style.width = '0%'; });

    const duration = panelKey === 'baseline' ? 1750 : 1450;
    const startTime = host.performance.now();
    const debug = host.__lesionlinkMetricsDebugV15 = {
      status:'counting', generation:cfg.generation, panel:panelKey,
      counters:counters.length, bars:bars.length, progress:0
    };
    const panelDebug = host.__lesionlinkMetricPanelsV15 || (host.__lesionlinkMetricPanelsV15 = {});
    panelDebug[panelKey] = debug;
    const frame = now => {
      const progress = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - progress, 3.6);
      counters.forEach(element => {
        const target = Number(element.dataset.target);
        element.textContent = progress >= 1 ? element.dataset.final : format(element, target * eased);
      });
      bars.forEach(bar => {
        const target = Number(bar.dataset.barTarget);
        bar.style.width = `${(target * eased).toFixed(4)}%`;
      });
      debug.progress = progress;
      if (progress < 1) raf(frame);
      else {
        counters.forEach(element => { element.textContent = element.dataset.final; });
        bars.forEach(bar => { bar.style.width = `${Number(bar.dataset.barTarget).toFixed(4)}%`; });
        debug.status = 'completed';
        debug.progress = 1;
      }
    };
    raf(frame);
  }

  // ---------------- Visible moving scan beam, not a whole-image blink ----------------
  function createScanOverlay(frame, label) {
    frame.classList.add('ll-v11-scan-frame');
    Object.assign(frame.style, {position:'relative', overflow:'hidden', isolation:'isolate', borderRadius:host.getComputedStyle(frame).borderRadius || '14px'});
    frame.querySelectorAll(':scope > .ll-v11-scan-overlay').forEach(node => node.remove());
    const overlay = doc.createElement('div');
    overlay.className = 'll-v11-scan-overlay';
    overlay.setAttribute('aria-hidden','true');
    overlay.innerHTML = '<div class="ll-v11-scan-grid"></div><div class="ll-v11-scan-beam"><i></i></div><div class="ll-v11-scan-hud"></div>';
    overlay.querySelector('.ll-v11-scan-hud').textContent = label;
    frame.appendChild(overlay);
    return {overlay, beam:overlay.querySelector('.ll-v11-scan-beam'), grid:overlay.querySelector('.ll-v11-scan-grid'), hud:overlay.querySelector('.ll-v11-scan-hud')};
  }
  async function runBeam(frame, label, duration = 1050) {
    const parts = createScanOverlay(frame, label);
    const height = Math.max(110, frame.getBoundingClientRect().height);
    const band = Math.max(34, Math.min(64, height * .18));
    const animations = [
      parts.beam.animate([
        {transform:`translate3d(0,${-band}px,0)`, opacity:0},
        {transform:'translate3d(0,0,0)', opacity:1, offset:.12},
        {transform:`translate3d(0,${height+band}px,0)`, opacity:1, offset:.90},
        {transform:`translate3d(0,${height+2*band}px,0)`, opacity:0}
      ], {duration, easing:'cubic-bezier(.22,1,.36,1)', fill:'forwards'}),
      parts.grid.animate([{opacity:0},{opacity:.30,offset:.2},{opacity:.12,offset:.84},{opacity:0}], {duration, easing:'ease-out', fill:'forwards'}),
      parts.hud.animate([{opacity:0,transform:'translateY(-5px)'},{opacity:1,transform:'translateY(0)',offset:.14},{opacity:1,offset:.85},{opacity:0,transform:'translateY(-3px)'}], {duration, easing:'ease-out', fill:'forwards'})
    ];
    await Promise.all(animations.map(animation => animation.finished.catch(() => undefined)));
    parts.overlay.remove();
  }

  async function waitForNativeImage(image, timeoutMs = 2600) {
    if (!image) return false;
    const started = host.performance.now();
    while (host.performance.now() - started < timeoutMs) {
      if (image.isConnected && image.complete && image.naturalWidth > 0) {
        try { if (image.decode) await image.decode(); } catch (_) {}
        return image.naturalWidth > 0;
      }
      await delay(40);
    }
    return false;
  }

  async function scanQueryImage(token, attempt = 0) {
    const runKey = `query:${token}`;
    if (!token || state.queryScanRuns.has(runKey)) return;
    const stage = doc.querySelector(`[class*="st-key-query-stage-scan-${token}"]`);
    const image = stage && stage.querySelector('[data-testid="stImage"] img');
    if (!stage || !image) {
      if (attempt < 100) { await delay(50); return scanQueryImage(token, attempt + 1); }
      host.__lesionlinkQueryScanDebugV14 = {status:'query-image-not-found', token};
      return;
    }
    const frame = image.closest('[data-testid="stImage"]') || image.parentElement;
    if (!frame) { host.__lesionlinkQueryScanDebugV14 = {status:'query-frame-not-found', token}; return; }
    if (!(await waitForNativeImage(image))) {
      host.__lesionlinkQueryScanDebugV14 = {status:'query-image-not-ready', token};
      return;
    }
    state.queryScanRuns.add(runKey);
    host.__lesionlinkQueryScanDebugV14 = {status:'scanning', token};
    await runBeam(frame, 'SCANNING QUERY IMAGE', 720);
    host.__lesionlinkQueryScanDebugV14 = {status:'completed', token};
  }

  // ---------------- Scroll gate: stop at Find pre-search, lock during work, unlock after ALL effects ----------------
  const getWorkspace = () => doc.querySelector('.st-key-workspace');
  const getFindButton = () => {
    const workspace = getWorkspace();
    if (!workspace) return null;
    return Array.from(workspace.querySelectorAll('button')).find(button => /Find Similar Images/i.test(button.innerText || button.textContent || '')) || null;
  };
  const isDoc = element => element === doc.scrollingElement || element === doc.documentElement || element === doc.body;
  const getScrollElement = () => {
    let node = getWorkspace() ? getWorkspace().parentElement : null;
    while (node && node !== doc.body && node !== doc.documentElement) {
      const css = host.getComputedStyle(node);
      if (/(auto|scroll|overlay)/.test(css.overflowY) && node.scrollHeight > node.clientHeight + 2) return node;
      node = node.parentElement;
    }
    return doc.scrollingElement || doc.documentElement;
  };
  // ---------------- Stable top-window scroll manager ----------------
  // The controller iframe is re-rendered by Streamlit. Store only plain state
  // and one persistent manager on window.top so event handlers never retain a
  // stale per-iframe closure.
  const gate = host.__lesionlinkScrollGateManagerV14 || (function createScrollGateManager() {
    const s = host.__lesionlinkScrollGateStateV14 || (host.__lesionlinkScrollGateStateV14 = {
      enabled:false, autoScrolling:false, scroller:null, scrollTarget:null,
      touchY:null, raf:0, stopTop:0
    });
    const isDoc = element => element === doc.scrollingElement || element === doc.documentElement || element === doc.body;
    const getWorkspace = () => doc.querySelector('.st-key-workspace');
    const getFindButton = () => {
      const workspace = getWorkspace();
      if (!workspace) return null;
      return Array.from(workspace.querySelectorAll('button')).find(button => /Find Similar Images/i.test(button.innerText || button.textContent || '')) || null;
    };
    const getScrollElement = () => {
      let node = getWorkspace() ? getWorkspace().parentElement : null;
      while (node && node !== doc.body && node !== doc.documentElement) {
        const css = host.getComputedStyle(node);
        if (/(auto|scroll|overlay)/.test(css.overflowY) && node.scrollHeight > node.clientHeight + 2) return node;
        node = node.parentElement;
      }
      return doc.scrollingElement || doc.documentElement;
    };
    const current = () => !s.scroller || isDoc(s.scroller) ? (host.scrollY || doc.documentElement.scrollTop || 0) : s.scroller.scrollTop;
    const viewport = () => !s.scroller || isDoc(s.scroller) ? host.innerHeight : s.scroller.clientHeight;
    const scrollMax = () => Math.max(0, (s.scroller || doc.scrollingElement).scrollHeight - ((!s.scroller || isDoc(s.scroller)) ? host.innerHeight : s.scroller.clientHeight));
    const setTop = value => {
      if (!s.scroller || isDoc(s.scroller)) host.scrollTo(0, Math.max(0, value));
      else s.scroller.scrollTop = Math.max(0, value);
    };
    const refresh = () => {
      const next = getScrollElement();
      if (next === s.scroller) return;
      if (s.scrollTarget) s.scrollTarget.removeEventListener('scroll', clampAfterScroll);
      s.scroller = next;
      s.scrollTarget = isDoc(next) ? host : next;
      s.scrollTarget.addEventListener('scroll', clampAfterScroll, {passive:true});
    };
    const measure = () => {
      const button = getFindButton();
      if (!button || !s.scroller) return 0;
      const top = current(), h = viewport();
      // Allow scrolling only far enough to bring the Find action fully into view.
      const visibleLimit = top + button.getBoundingClientRect().bottom - h * .78;
      return Math.min(scrollMax(), Math.max(0, visibleLimit));
    };
    const inPopup = target => !!(target && target.closest && target.closest('[role="listbox"],[role="option"],[data-baseweb="popover"],[data-testid*="VirtualDropdown"]'));
    const inEditableControl = target => !!(target && target.closest && target.closest('input,textarea,select,button,[role="button"],[contenteditable="true"],[role="combobox"]'));
    const scrollKeys = ['ArrowDown','ArrowUp','PageDown','PageUp','Home','End',' '];
    const wheel = event => {
      if (!s.enabled) return;
      if (s.autoScrolling) {
        if (event.cancelable) event.preventDefault();
        event.stopImmediatePropagation();
        return;
      }
      if (inPopup(event.target)) return;
      if (event.deltaY <= 0) return;
      const limit = s.stopTop = measure();
      if (current() + event.deltaY > limit + 1) {
        if (event.cancelable) event.preventDefault();
        setTop(limit);
      }
    };
    const touchStart = event => { if (event.touches && event.touches.length) s.touchY = event.touches[0].clientY; };
    const touchMove = event => {
      if (!s.enabled || !event.touches || !event.touches.length) return;
      if (s.autoScrolling) { if (event.cancelable) event.preventDefault(); event.stopImmediatePropagation(); return; }
      if (inPopup(event.target)) return;
      const y = event.touches[0].clientY;
      const delta = s.touchY == null ? 0 : s.touchY - y;
      s.touchY = y;
      if (delta > 0 && current() + delta > measure() + 1) {
        if (event.cancelable) event.preventDefault();
        setTop(s.stopTop = measure());
      }
    };
    const keydown = event => {
      if (!s.enabled || inEditableControl(event.target) || inPopup(event.target) || !scrollKeys.includes(event.key)) return;
      if (s.autoScrolling) { event.preventDefault(); event.stopImmediatePropagation(); return; }
      if (['ArrowUp','PageUp','Home'].includes(event.key)) return;
      const limit = s.stopTop = measure();
      const amount = event.key === 'ArrowDown' ? 48 : viewport() * .9;
      if (event.key === 'End' || current() + amount > limit + 1) { event.preventDefault(); setTop(limit); }
    };
    function clampAfterScroll() {
      if (!s.enabled || s.autoScrolling || s.raf) return;
      s.raf = raf(() => {
        s.raf = 0;
        const limit = s.stopTop = measure();
        if (current() > limit + 1) setTop(limit);
      });
    }
    const resize = () => { if (s.enabled) { refresh(); clampAfterScroll(); } };
    const manager = {
      state:s,
      set(enabled) {
        s.enabled = !!enabled;
        doc.documentElement.classList.toggle('lesionlink-scroll-gated', s.enabled);
        if (s.enabled) {
          refresh();
          raf(() => raf(() => { s.stopTop = measure(); clampAfterScroll(); }));
        } else {
          s.autoScrolling = false;
          if (s.scrollTarget) s.scrollTarget.removeEventListener('scroll', clampAfterScroll);
          s.scrollTarget = null; s.scroller = null; s.touchY = null;
        }
        host.__lesionlinkScrollGateDebugV14 = {
          enabled:s.enabled, autoScrolling:s.autoScrolling,
          stopTop:measure(), mode:s.autoScrolling ? 'locked-during-search-and-review' : (s.enabled ? 'find-visible' : 'unlocked')
        };
      },
      measure,
      getScroller:() => { refresh(); return s.scroller; },
      startAutoScroll() {
        s.enabled = true;
        s.autoScrolling = true;
        doc.documentElement.classList.add('lesionlink-scroll-gated');
        refresh();
        host.__lesionlinkScrollGateDebugV14 = {enabled:true, autoScrolling:true, mode:'locked-during-search-and-review'};
      },
      finishAutoScroll() {
        s.autoScrolling = false;
        host.__lesionlinkScrollGateDebugV14 = {enabled:s.enabled, autoScrolling:false, mode:s.enabled ? 'find-visible' : 'unlocked'};
      }
    };
    // Install once on the stable top-level document. Every later iframe instance
    // updates this shared state instead of creating competing stale listeners.
    doc.addEventListener('wheel', wheel, {passive:false, capture:true});
    doc.addEventListener('touchstart', touchStart, {passive:true, capture:true});
    doc.addEventListener('touchmove', touchMove, {passive:false, capture:true});
    doc.addEventListener('keydown', keydown, true);
    host.addEventListener('resize', resize, {passive:true});
    return manager;
  })();

  // Reset every scrollable ancestor only on an actual section change. This
  // prevents a scroll position/hash from Model Evaluation being carried into
  // About LesionLink and opening the new page at its bottom.
  function resetSectionScroll() {
    doc.documentElement.classList.remove('lesionlink-scroll-gated');
    const candidates = new Set([
      doc.scrollingElement, doc.documentElement, doc.body,
      ...Array.from(doc.querySelectorAll('[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"],.stApp'))
    ]);
    let node = doc.querySelector(`[class~="st-key-page-content-${cfg.generation}"]`);
    while (node && node !== doc.body && node !== doc.documentElement) {
      const style = host.getComputedStyle(node);
      if (/(auto|scroll|overlay)/.test(style.overflowY) || node.scrollHeight > node.clientHeight + 2) candidates.add(node);
      node = node.parentElement;
    }
    candidates.forEach(element => {
      if (!element) return;
      try { element.scrollTop = 0; element.scrollLeft = 0; } catch (_) {}
    });
    try { host.scrollTo({top:0, left:0, behavior:'instant'}); } catch (_) { host.scrollTo(0,0); }
    doc.documentElement.scrollTop = 0;
    if (doc.body) doc.body.scrollTop = 0;
    // Streamlit heading anchors can otherwise restore the previous section's
    // last heading position after the segmented control causes a rerun.
    if (host.location.hash) {
      try { host.history.replaceState(host.history.state, '', host.location.pathname + host.location.search); } catch (_) {}
    }
  }
  const navigationChanged = state.lastSectionGeneration !== cfg.generation;
  if (navigationChanged) {
    gate.set(false);
    resetSectionScroll();
    state.lastSectionGeneration = cfg.generation;
    host.__lesionlinkNavigationDebugV14 = {status:'scroll-reset', generation:cfg.generation, section:cfg.section};
    raf(() => raf(resetSectionScroll));
  }

  const resultId = cfg.resultId || 'initial';
  const sequenceAlreadyCompleted = resultId !== 'initial' && state.completedSequences.has(resultId);
  const shouldGate = cfg.section === 'Try Retrieval' && cfg.scrollGate && !sequenceAlreadyCompleted;
  gate.set(shouldGate);
  host.__lesionlinkScrollGateDebugV14 = {enabled:gate.state.enabled, autoScrolling:gate.state.autoScrolling, stopTop:gate.measure(), mode:gate.state.autoScrolling ? 'locked-during-search-and-review' : (gate.state.enabled ? 'find-visible' : 'unlocked')};

  function getScrollSurface(element) {
    let node = element.parentElement;
    while (node && node !== doc.body && node !== doc.documentElement) {
      const css = host.getComputedStyle(node);
      if (/(auto|scroll|overlay)/.test(css.overflowY) && node.scrollHeight > node.clientHeight + 2) return node;
      node = node.parentElement;
    }
    return doc.scrollingElement || doc.documentElement;
  }
  async function scrollToResults(resultId, attempt = 0) {
    const runKey = `scroll:${resultId}`;
    if (state.scrollRuns.has(runKey)) return;
    const target = doc.getElementById(`lesionlink-results-${resultId}`);
    if (!target) {
      if (attempt < 100) { await delay(50); return scrollToResults(resultId, attempt + 1); }
      host.__lesionlinkScrollDebugV14 = {status:'results-anchor-not-found', resultId};
      return;
    }
    state.scrollRuns.add(runKey);
    gate.startAutoScroll();
    const anchor = target.closest(`[class*="st-key-results-anchor-${resultId}"]`) || target.parentElement;
    const images = anchor ? Array.from(anchor.querySelectorAll('img')) : [];
    await Promise.all(images.map(image => image.decode ? image.decode().catch(() => undefined) : Promise.resolve()));
    await new Promise(resolve => raf(() => raf(resolve)));
    const scroller = gate.getScroller() || getScrollSurface(target);
    const documentScroll = scroller === doc.scrollingElement || scroller === doc.documentElement || scroller === doc.body;
    const current = () => documentScroll ? (host.scrollY || doc.documentElement.scrollTop || 0) : scroller.scrollTop;
    const setTop = value => documentScroll ? host.scrollTo(0, value) : (scroller.scrollTop = value);
    const offset = () => documentScroll ? 0 : scroller.getBoundingClientRect().top;
    const from = current();
    const to = Math.max(0, from + target.getBoundingClientRect().top - offset() - 28);
    const distance = to - from;
    const duration = Math.max(1150, Math.min(2200, Math.abs(distance) * 1.12));
    host.__lesionlinkScrollDebugV14 = {status:'scrolling', resultId, from, to, duration};
    if (Math.abs(distance) < 8) {
      setTop(to);
      host.__lesionlinkScrollDebugV14.status = 'already-at-results';
      return;
    }
    const startTime = host.performance.now();
    await new Promise(resolve => {
      const frame = now => {
        const progress = Math.min(1, (now - startTime) / duration);
        // Smooth quintic ease-in-out: gentle start, continuous travel, soft landing.
        const eased = progress < .5 ? 16 * Math.pow(progress,5) : 1 - Math.pow(-2*progress+2,5)/2;
        setTop(from + distance * eased);
        if (progress < 1) raf(frame);
        else { setTop(to); host.__lesionlinkScrollDebugV14.status = 'completed'; resolve(); }
      };
      raf(frame);
    });
  }

  async function scanTopFive(resultId, attempt = 0) {
    const runKey = `scan:${resultId}`;
    if (state.scanRuns.has(runKey)) return;
    const gallery = doc.querySelector(`[class*="st-key-gallery-${resultId}"]`);
    if (!gallery) {
      if (attempt < 100) { await delay(50); return scanTopFive(resultId, attempt + 1); }
      host.__lesionlinkTop5DebugV14 = {status:'gallery-not-found', resultId, scanned:0, total:5};
      return;
    }
    const candidates = [];
    for (let rank = 1; rank <= 5; rank++) {
      const card = gallery.querySelector(`.st-key-rank${rank}`) || gallery.querySelector(`[class*="st-key-rank${rank}"]`);
      const image = card && card.querySelector('[data-testid="stImage"] img');
      const frame = image && (image.closest('[data-testid="stImage"]') || image.parentElement);
      if (card && image && frame) candidates.push({rank, card, image, frame});
    }
    const ready = await Promise.all(candidates.map(async item =>
      (await waitForNativeImage(item.image, 2600)) ? item : null
    ));
    const items = ready.filter(Boolean);
    if (items.length !== 5) {
      host.__lesionlinkTop5DebugV14 = {status:'incomplete-gallery', resultId, scanned:items.length, total:5};
      return;
    }
    state.scanRuns.add(runKey);
    const debug = host.__lesionlinkTop5DebugV14 = {status:'scanning', resultId, scanned:0, total:5, order:[]};
    for (const item of items) {
      debug.activeRank = item.rank;
      item.card.classList.add('ll-v11-card-scan-active');
      animateAndRestore(item.card, [
        {opacity:.55, transform:'translate3d(0,14px,0) scale(.985)'},
        {opacity:1, transform:'translate3d(0,0,0) scale(1)'}
      ], {duration:560, easing:ease});
      await runBeam(item.frame, `SCANNING ${String(item.rank).padStart(2,'0')} / 05`, 600);
      item.card.classList.remove('ll-v11-card-scan-active');
      item.card.classList.add('ll-v11-card-scan-complete');
      debug.scanned = item.rank;
      debug.order.push(item.rank);
      debug.activeRank = null;
      if (item.rank < 5) await delay(80);
    }
    debug.status = 'completed';
    debug.scanned = 5;
  }

  // Keep the page locked until query scan, smooth scroll, and ALL five image scans finish.
  async function runSearchSequence(resultId, queryToken) {
    const runKey = `sequence:${resultId}`;
    if (!resultId || resultId === 'initial' || state.completedSequences.has(resultId) || state.activeSequences.has(runKey)) return;
    state.activeSequences.add(runKey);
    gate.set(true);
    gate.startAutoScroll(); // Keep all manual scrolling locked until all five review scans complete.
    host.__lesionlinkSequenceDebugV14 = {status:'started', resultId};
    try {
      if (queryToken) await scanQueryImage(queryToken);
      await scrollToResults(resultId);
      await scanTopFive(resultId);
      state.completedSequences.add(resultId);
      host.__lesionlinkSequenceDebugV14 = {status:'completed', resultId};
    } catch (error) {
      host.__lesionlinkSequenceDebugV14 = {status:'failed', resultId, error:String(error)};
    } finally {
      // Never trap the visitor if an image fails to decode or a scan element is missing.
      gate.finishAutoScroll();
      gate.set(false);
      state.activeSequences.delete(runKey);
      host.__lesionlinkScrollGateDebugV14 = {enabled:false, autoScrolling:false, mode:'fully-unlocked-after-sequence'};
    }
  }

  if (cfg.section === 'Try Retrieval' && cfg.scrollToResults && resultId !== 'initial') {
    runSearchSequence(resultId, cfg.queryToken || null);
  }
  host.__lesionlinkRuntimeDebugV14 = {status:'ready', section:cfg.section, generation:cfg.generation, motionEnabled:true};
})();
</script></body></html>"""
    return html.replace("__V14_CONFIG__", payload)


# Emit the generation-specific entrance stylesheet BEFORE the page DOM is
# created. This prevents the first page's text from painting visibly and only
# then fading; all three sections use the same first-paint animation.
if active_section == "Try Retrieval":
    page_animation_css = f"""
<style>
@keyframes lesionlink-home-root-v23-{NAV_GENERATION} {{
  from {{ opacity:0; transform:translate3d(0,18px,0); filter:blur(1.2px); }}
  to   {{ opacity:1; transform:translate3d(0,0,0); filter:blur(0); }}
}}
@keyframes lesionlink-home-item-v23-{NAV_GENERATION} {{
  from {{ opacity:0; transform:translate3d(0,20px,0); filter:blur(1.4px); }}
  to   {{ opacity:1; transform:translate3d(0,0,0); filter:blur(0); }}
}}
.stApp .st-key-page-content-{NAV_GENERATION} {{
  backface-visibility:hidden; will-change:opacity,transform,filter;
  animation:lesionlink-home-root-v23-{NAV_GENERATION} 820ms cubic-bezier(.22,1,.36,1) both !important;
}}
.stApp .st-key-page-content-{NAV_GENERATION} .hero-kicker {{
  opacity:0; will-change:opacity,transform,filter;
  animation:lesionlink-home-item-v23-{NAV_GENERATION} 760ms 70ms cubic-bezier(.22,1,.36,1) both !important;
}}
.stApp .st-key-page-content-{NAV_GENERATION} .demo-head {{
  opacity:0; will-change:opacity,transform,filter;
  animation:lesionlink-home-item-v23-{NAV_GENERATION} 820ms 120ms cubic-bezier(.22,1,.36,1) both !important;
}}
.stApp .st-key-page-content-{NAV_GENERATION} .hero-subtitle {{
  opacity:0; will-change:opacity,transform,filter;
  animation:lesionlink-home-item-v23-{NAV_GENERATION} 760ms 180ms cubic-bezier(.22,1,.36,1) both !important;
}}
.stApp .st-key-page-content-{NAV_GENERATION} .st-key-workspace {{
  opacity:0; will-change:opacity,transform,filter;
  animation:lesionlink-home-item-v23-{NAV_GENERATION} 860ms 250ms cubic-bezier(.22,1,.36,1) both !important;
}}
</style>
"""
else:
    # Keep the already-approved page 2 and page 3 entrance behavior unchanged.
    page_animation_css = f"""
<style>
@keyframes lesionlink-page-root-v16-{NAV_GENERATION} {{
  0%   {{ opacity:0; transform:translate3d(0,16px,0) scale(.994); filter:blur(2px); }}
  58%  {{ opacity:.86; transform:translate3d(0,3px,0) scale(.999); filter:blur(.35px); }}
  100% {{ opacity:1; transform:translate3d(0,0,0) scale(1); filter:blur(0); }}
}}
@keyframes lesionlink-page-item-v16-{NAV_GENERATION} {{
  0%   {{ opacity:0; transform:translate3d(0,26px,0) scale(.988); filter:blur(2.4px); }}
  68%  {{ opacity:.94; transform:translate3d(0,-1px,0) scale(1.001); filter:blur(.2px); }}
  100% {{ opacity:1; transform:translate3d(0,0,0) scale(1); filter:blur(0); }}
}}
.stApp .st-key-page-content-{NAV_GENERATION} {{
  transform-origin:50% 0%; backface-visibility:hidden; will-change:transform,opacity,filter;
  animation:lesionlink-page-root-v16-{NAV_GENERATION} 1040ms cubic-bezier(.22,1,.36,1) both !important;
}}
</style>
"""

st.markdown(page_animation_css, unsafe_allow_html=True)

with st.container(key=f"page-content-{NAV_GENERATION}"):
    st.markdown(
        f'<span data-lesionlink-page-generation="{NAV_GENERATION}" class="ll-page-generation-marker" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    if active_section == "Try Retrieval":
        try:
            retrieval()
        except service.IntegrityError as exc:
            reset()
            st.error(str(exc))
    elif active_section == "Model Evaluation":
        model_evaluation(NAV_GENERATION)
    else:
        about_lesionlink(NAV_GENERATION)

# One same-origin iframe owns the always-on browser motion runtime and
# coordinates scroll locking through query scan, smooth auto-scroll, and Top-5 scan.
scroll_gate_enabled = active_section == "Try Retrieval"
result_id = st.session_state.get("result_motion_id", "initial") if active_section == "Try Retrieval" else "initial"
scroll_to_results = bool(st.session_state.pop("_scroll_to_results", False)) if active_section == "Try Retrieval" else False
runtime_config = {
    "section": active_section,
    "generation": NAV_GENERATION,
        "scrollGate": scroll_gate_enabled,
    "resultId": result_id,
    "queryToken": st.session_state.get("_scan_token") if active_section == "Try Retrieval" else None,
    "scrollToResults": scroll_to_results,
}
with st.container(key="ll-motion-runtime-v14"):
    st.iframe(
        _browser_runtime_html(runtime_config),
        width=1,
        height=1,
        tab_index=-1,
        alt="LesionLink motion controller",
    )
