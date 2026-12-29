# Troubleshooting & Error Classification Reference

| Error Code | Retryable | Cause | Recovery |
| --- | --- | --- | --- |
| `DEPENDENCY_MISSING` | No | FFmpeg / Python missing | Re-run Windows installer Repair or `install-worker.sh` |
| `LATEX_UNAVAILABLE` | No | `pdflatex`/`dvisvgm` absent | Use default Unicode/Pango fallback or install optional TinyTeX pack |
| `FONT_MISSING` | No | Requested custom font unavailable | Bundled Noto Sans / Noto Sans Telugu fallback activates automatically |
| `OUT_OF_MEMORY` | Yes | RAM pressure on 8 GB systems | Enable Low-Memory sequential mode and retry at `480p15` or `720p30` |
| `TIMEOUT` | Yes | Long/complex scene exceeded cap | Reduce FPS/resolution or split into shorter scenes |
| `PLUGIN_BLOCKED` | No | AST guard caught AI/network/subprocess import | Remove forbidden imports; custom Python is local desktop only |
| `INVALID_DSL` | No | Contradiction or broken object reference | Open Validation badge in Workspace to fix |
| `CANCELLED` | No | User cancelled render | Already rendered scene cache segments remain preserved |
| `TRANSIENT_IO` | Yes | Disk/network blip | Check free disk (>2 GB recommended) and click Retry |
