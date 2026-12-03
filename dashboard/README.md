# LesionLink local research demo

From the project root, activate the existing Python environment. Install the pinned dashboard dependency during setup only, constraining installed packages to their current versions. NumPy and Pillow come from the research environment.

~~~powershell
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS="false"
$env:STREAMLIT_SERVER_FILE_WATCHER_TYPE="none"
streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
~~~

Open http://127.0.0.1:8501 locally. Select a Validation case, inspect its earlier visit and choose **Find Similar Images**. Reveal the recorded match only after reviewing the ranks.

The service reuses the evaluation manifest validator and local image resolver. Initialization checks the pinned provenance, receipt and score ledgers, gallery alignment and coverage of all 4,285 feature files. Only the selected query and its gallery embeddings are read during scoring. Each displayed image is decoded from receipt-verified bytes. The complete dot-product vector must agree with saved Validation scores before stable descending ranking. Images and identifiers remain local. Keep clinical data and generated caches out of version control.

The Model Evaluation tab displays verified Validation model-selection metrics and an Independent Test verification-blocked notice. It never scores Test cases. Rank and visual similarity cannot establish diagnosis or clinical confidence.

Set `LESIONLINK_RUNTIME_ROOT` to a dedicated, independently approved private Validation-only bundle following `lesionlink-validation-bundle-v1`. Do not point it to the full original project or a mixed Validation/Test directory. No private runtime assets are included in this public copy.

Also set `LESIONLINK_RUNTIME_DESCRIPTOR_SHA256` to the independently supplied SHA-256 of `bundle.json`. The loader verifies this value before parsing the descriptor and fails closed on missing or mismatched hashes.
