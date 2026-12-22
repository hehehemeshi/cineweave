# Run the code stages + live evaluation on the Codespace; results appear in Langfuse (localhost:3300).
# Only touches the Codespace copy of the repo, never local files.
$cs = 'cineweave-langfuse-qv6rp4vggqpjhwjw'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$remote = 'cd /workspaces/MLOPS_FINAL/cineweave && export LANGFUSE_HOST=http://localhost:3300 LANGFUSE_PUBLIC_KEY=pk-lf-cineweave-local LANGFUSE_SECRET_KEY=sk-lf-cineweave-local PYTHONDONTWRITEBYTECODE=1 && mkdir -p upload-g4/storyboard upload-g4/tale-doc && R=runs/pipe-elder-thirty && rm -f $R/storyboard.json $R/video/video.json $R/report.md $R/package.json && python3 memory.py pipeline worlds/elder-thirty run && python3 observability/live_eval.py worlds/elder-thirty $R'
gh codespace ssh -c $cs -- $remote
exit $LASTEXITCODE
