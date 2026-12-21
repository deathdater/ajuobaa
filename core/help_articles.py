"""Structured in-app Help Centre knowledge base covering beginner to advanced workflows."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HelpArticle:
    topic_id: str
    category: str
    title: str
    keywords: tuple[str, ...]
    purpose: str
    when_to_use: str
    steps: tuple[str, ...]
    expected_outcome: str
    common_mistakes: tuple[str, ...]
    troubleshooting: str
    related_topics: tuple[str, ...]

    def to_html(self) -> str:
        steps_html = "".join(f"<li>{s}</li>" for s in self.steps)
        mistakes_html = "".join(f"<li>{m}</li>" for m in self.common_mistakes)
        related_html = ", ".join(f"<code>{r}</code>" for r in self.related_topics)
        return (
            f"<h2>{self.title}</h2>"
            f"<p><b>Category:</b> {self.category}</p>"
            f"<h3>Purpose</h3><p>{self.purpose}</p>"
            f"<h3>When to Use</h3><p>{self.when_to_use}</p>"
            f"<h3>Step-by-Step Instructions</h3><ol>{steps_html}</ol>"
            f"<h3>Expected Outcome</h3><p>{self.expected_outcome}</p>"
            f"<h3>Common Mistakes to Avoid</h3><ul>{mistakes_html}</ul>"
            f"<h3>Troubleshooting</h3><p>{self.troubleshooting}</p>"
            f"<p><b>Related Topics:</b> {related_html}</p>"
        )


HELP_ARTICLES: tuple[HelpArticle, ...] = (
    HelpArticle(
        topic_id="getting_started",
        category="Getting Started",
        title="Welcome & Creating Your First Animation in Ajuobaa",
        keywords=("start", "beginner", "first project", "welcome", "new", "save", "open", "ajuobaa"),
        purpose="Guide you from opening Ajuobaa to drawing, playing, saving, and exporting your first hand-drawn 2D animation.",
        when_to_use="Use this guide on your first session or whenever starting a fresh traditional animation project.",
        steps=(
            "Open the <b>Home</b> workspace in the left sidebar and click <b>+ New Project</b> (or press <code>Cmd+N</code>).",
            "Enter a Project Name (e.g., <i>Bouncing Ball</i>), keep Frame Rate at <code>12 FPS</code> and Canvas Size at <code>1280 × 720</code>, and click <b>OK</b>.",
            "Switch to <b>Animate</b>, pick <b>Pencil</b> (<code>P</code>) or <b>Brush</b> (<code>B</code>), and draw your first pose on Frame 1.",
            "Click <b>+ Frame</b> (<code>Cmd+J</code>) on the bottom timeline. Notice your Frame 1 drawing appears as a translucent red Onion Skin ghost.",
            "Draw Frame 2 slightly shifted, repeat for 4–6 frames, then click <b>Play</b> (<code>Cmd+Return</code>) to watch your animation loop.",
            "Press <code>Cmd+S</code> to save your editable project, or <code>Cmd+E</code> to export an MP4 video.",
        ),
        expected_outcome="A saved project folder containing project.json, project.db, editable JSON stroke drawings, and a playable animation.",
        common_mistakes=(
            "Drawing background scenery on the same layer as the moving character — keep backgrounds on a dedicated bottom layer.",
            "Closing without saving a scratch workspace — check the title bar for an asterisk (*) indicating unsaved changes.",
        ),
        troubleshooting="If strokes do not appear, check the Layers panel on the left to ensure the selected layer is visible (checked) and not marked [Locked].",
        related_topics=("animation_fundamentals", "timeline_and_onion_skin", "audio_and_export"),
    ),
    HelpArticle(
        topic_id="animation_fundamentals",
        category="Animation Fundamentals",
        title="Frames, Exposures, Keyframes, In-Betweens & FPS",
        keywords=("frame", "exposure", "hold", "2s", "keyframe", "in-between", "inbetween", "fps", "timing", "arcs", "squash"),
        purpose="Explain core traditional 2D hand-drawn animation concepts and how Ajuobaa represents them.",
        when_to_use="Consult when planning motion timing, deciding between 12 FPS and 24 FPS, or adding holds and in-betweens.",
        steps=(
            "<b>Drawing vs. Frame Exposure:</b> A <i>Drawing</i> is your artwork; an <i>Exposure</i> is how many timeline frames that drawing stays on screen. Clicking <b>Hold +1</b> (<code>Cmd+H</code>) exposes one drawing across 2 frames ('animating on 2s').",
            "<b>Keyframes (KEY):</b> Storytelling extreme poses (e.g., standing, crouched anticipation, mid-air stretch, landing). Draw or generate Keyframes first.",
            "<b>In-Betweens:</b> Intermediate drawings placed between Keyframes to create smooth motion arcs and slow-in / slow-out spacing.",
            "<b>FPS (Frames Per Second):</b> <code>12 FPS</code> is classic hand-drawn timing (12 drawings = 1 second). Set FPS in the Timeline spinbox.",
        ),
        expected_outcome="Clear control over movement speed, holds, and expressive hand-drawn timing without duplicating identical artwork.",
        common_mistakes=(
            "Using 'Duplicate' when you only wanted to hold a still pose — use 'Hold +1' to share the same drawing without extra memory.",
        ),
        troubleshooting="If an edit changes two adjacent frames unexpectedly, check if the second frame is a HOLD sharing the same 4-character drawing ID.",
        related_topics=("timeline_and_onion_skin", "story_and_ai"),
    ),
    HelpArticle(
        topic_id="story_and_ai",
        category="Story and AI Workflows",
        title="Story Director, Keyframes, In-Betweens & Human Approvals",
        keywords=("story", "ai", "keyframe", "in-between", "add an in-between", "approve", "storyboard", "character", "regenerate"),
        purpose="Transform a written story into scenes, shots, character reference sheets, editable keyframes, and smooth in-betweens while keeping full creative control.",
        when_to_use="Use when starting from a script or story idea, or when asking the engine to generate pose-to-pose keyframes and in-betweens.",
        steps=(
            "Open <b>Story</b> in the left rail, enter your story (or click <b>Load Example Story</b>), and click <b>Analyze with Local AI (MLX)</b> or <b>Quick Local Parse (No Model)</b>.",
            "Review and edit the Title and Summary, then click <b>Approve Story & Unlock Storyboard</b>.",
            "Open <b>Storyboard</b>, adjust Shot Types (Wide, Medium, Close-Up), durations, and poses, then click <b>Approve Storyboard</b>.",
            "Open <b>Characters</b>, click <b>Import from Story</b>, click <b>Generate Reference Sheets</b> to build 15 editable turnaround/expression/pose sheets, and click <b>Approve Character</b>.",
            "Choose <b>AI -> Generate Keyframes from Character</b> to populate editable key poses on the timeline. Inspect or hand-edit any stroke!",
            "Choose <b>AI -> Approve Keyframes & Generate In-Betweens</b> to interpolate intermediate drawings with cubic easing and movement arcs.",
        ),
        expected_outcome="A complete multi-layer editable 2D animated sequence with reusable room background and tracked props.",
        common_mistakes=(
            "Skipping an approval button — mandatory approval gates protect your project from unreviewed downstream generation.",
        ),
        troubleshooting="If 'Analyze with Local AI' prompts for a model, either install Qwen3 0.6B MLX in Model Manager or click 'Quick Local Parse (No Model)'.",
        related_topics=("model_management", "character_design", "drawing_and_editing"),
    ),
    HelpArticle(
        topic_id="drawing_and_editing",
        category="Drawing and Editing",
        title="Canvas Navigation, Brushes, Presets & Layers",
        keywords=("draw", "brush", "pencil", "eraser", "layer", "lock", "opacity", "zoom", "pan", "distraction"),
        purpose="Master smooth vector-stroke drawing, layer organization, and canvas navigation.",
        when_to_use="Reference while sketching, inking, colouring, or organizing multi-layer frames.",
        steps=(
            "Select <b>Pencil</b> (<code>P</code>), <b>Brush</b> (<code>B</code>), or <b>Eraser</b> (<code>E</code>) in the right Inspector (<b>Draw</b> tab), or pick a ready-made <b>Preset</b>.",
            "Adjust <b>Size</b> (<code>1–80 px</code>), <b>Opacity</b> (<code>5–100%</code>), and <b>Smoothing</b> (Catmull-Rom spline smoothing; raw points are always preserved).",
            "Hold <code>Space</code> and drag (or middle-mouse drag) to pan; scroll the trackpad/wheel to zoom; press <code>Cmd+0</code> to Fit Canvas.",
            "Press <code>Cmd+\\</code> to enter <b>Distraction-Free Canvas Mode</b> when focusing purely on drawing.",
            "In the <b>Layers</b> panel, click <b>+ Add</b> for separate Ink/Sketch/Background layers, uncheck to hide, or click <b>Lock</b> to protect finished linework.",
        ),
        expected_outcome="Clean, non-destructive multi-layer drawings where rough blue sketches can be hidden before final export.",
        common_mistakes=(
            "Erasing on the wrong layer — check which row is highlighted in the Layers panel before erasing.",
        ),
        troubleshooting="If drawing is blocked with 'Layer is locked', click the 'Locked' button at the top of the Layers panel to unlock it.",
        related_topics=("timeline_and_onion_skin", "performance_tuning"),
    ),
    HelpArticle(
        topic_id="timeline_and_onion_skin",
        category="Drawing and Editing",
        title="Virtualized Timeline, Exposure Sheet & Onion Skin",
        keywords=("timeline", "onion skin", "ghost", "scrub", "duplicate", "hold", "delete frame"),
        purpose="Navigate frames effortlessly, manage drawing exposures, and align motion arcs using Onion Skin ghosts.",
        when_to_use="Use whenever stepping across frames, timing holds, or checking pose spacing.",
        steps=(
            "Click or drag horizontally across cells in the bottom Timeline strip to scrub instantly across hundreds of frames.",
            "Right-click any frame cell for quick actions: <b>Insert Blank Frame</b>, <b>Duplicate Drawing</b>, <b>Extend Exposure (Hold +1)</b>, or <b>Toggle Keyframe/Hold</b>.",
            "Press <code>O</code> (or click <b>Onion Skin</b>) to toggle translucent reference ghosts: earlier drawings appear in warm red, upcoming drawings in cool blue.",
            "Fine-tune how many previous/next drawings appear (<code>0–5</code>) and their Ghost Opacity in the Inspector's <b>Frame</b> tab.",
        ),
        expected_outcome="Accurate visual alignment between consecutive poses and clear visibility into KEY vs HOLD timing.",
        common_mistakes=(
            "Leaving 5 previous and 5 next Onion Skin ghosts active on dense scenes — 1 or 2 ghosts is usually clearest.",
        ),
        troubleshooting="Onion Skin ghosts automatically hide during active playback so you see clean motion, then reappear when stopped.",
        related_topics=("animation_fundamentals", "drawing_and_editing"),
    ),
    HelpArticle(
        topic_id="character_design",
        category="Story and AI Workflows",
        title="Character Studio & Identity Consistency",
        keywords=("character", "turnaround", "expression", "proportion", "head-to-body", "consistency", "palette"),
        purpose="Maintain consistent character proportions, colour palettes, and reference sheets across every scene.",
        when_to_use="Use before keyframe generation or whenever designing a reusable character.",
        steps=(
            "Open <b>Characters</b> in the left rail and click <b>Import from Story</b> or <b>+ New Character</b>.",
            "Set <b>Head-to-Body Ratio</b> (e.g., <code>4.5</code> for a young child, <code>7.0</code> for an adult), Hair, and Clothing, then click <b>Apply Profile Changes</b>.",
            "Click <b>Generate Reference Sheets</b> to build editable turnaround views, facial expressions, and action poses.",
            "Click <b>Check Consistency</b> to verify stroke palette and proportion compliance, then click <b>Approve Character</b>.",
        ),
        expected_outcome="Versioned character profiles stored under characters/<id>/ with 15 editable reference drawings.",
        common_mistakes=(
            "Modifying profile traits after approval — editing traits increments the version and resets approval so downstream frames stay synchronized.",
        ),
        troubleshooting="If Check Consistency reports off-palette strokes, either use swatches from the character's palette or keep rough guides on a Sketch/Construction layer.",
        related_topics=("story_and_ai", "getting_started"),
    ),
    HelpArticle(
        topic_id="audio_and_export",
        category="Audio and Export",
        title="Exporting MP4 Video, Animated GIF & PNG Sequences",
        keywords=("export", "mp4", "gif", "png", "ffmpeg", "video", "crf", "render"),
        purpose="Render your editable animation project into shareable video or frame-sequence formats without flattening your source project.",
        when_to_use="Use when sharing previews or delivering final rendered animation.",
        steps=(
            "Press <code>Cmd+E</code> (or choose <b>File -> Export...</b>).",
            "Select <b>MP4 Video (FFmpeg H.264)</b> for smooth playback, <b>Animated GIF</b> for quick loops, or <b>PNG Frame Sequence</b> for external compositing/audio editing.",
            "For MP4, set <b>CRF Quality</b> (<code>18</code> is near-lossless; higher numbers produce smaller files).",
            "Click <b>Export</b>. Frames stream incrementally to disk in a background worker so memory stays low and you can cancel anytime.",
        ),
        expected_outcome="Validated output files inside your project's exports/ folder while your editable strokes and layers remain untouched.",
        common_mistakes=(
            "Assuming exporting saves your editable project — also press Cmd+S to save your latest stroke edits.",
        ),
        troubleshooting="If MP4 export reports FFmpeg not found, install it locally on macOS via `brew install ffmpeg`, or export a PNG sequence / GIF.",
        related_topics=("getting_started", "troubleshooting"),
    ),
    HelpArticle(
        topic_id="model_management",
        category="Model Management",
        title="Local Apple Silicon AI Models & Unified Memory Lifecycle",
        keywords=("model", "mlx", "qwen", "download", "install", "unload", "memory", "ram", "offline"),
        purpose="Manage optional local quantized MLX models safely within a 16 GB Apple Silicon unified memory budget.",
        when_to_use="Use when installing Qwen3 0.6B MLX for AI story analysis or checking model RAM consumption.",
        steps=(
            "Open <b>AI -> Model Manager...</b> to inspect the local model store (<code>~/.ajuobaa/models/</code>; legacy models in <code>~/.offline_animation_studio/models/</code> are also detected automatically).",
            "Select <b>Qwen3 0.6B (MLX 4-bit)</b> (~420 MB disk, ~650 MB RAM) and click <b>Download & Install</b> (requires explicit confirmation; never automatic).",
            "Click <b>Health Test</b> to run a fast offline JSON generation check on Apple Silicon Metal.",
            "Models load on demand, cannot be unloaded mid-inference (<code>IN_USE</code> guard), and automatically unload after idle timeout (configurable in Settings).",
        ),
        expected_outcome="100% local, private inference with zero cloud API keys and automatic unified memory reclamation when idle.",
        common_mistakes=(
            "Thinking an AI model is required to draw or animate — all drawing, onion-skinning, pose keyframing, and MP4 export work with zero models installed.",
        ),
        troubleshooting="If Metal GPU reports unavailable in a restricted headless terminal, launch the desktop app normally on macOS so Metal is accessible.",
        related_topics=("performance_tuning", "offline_operation"),
    ),
    HelpArticle(
        topic_id="performance_tuning",
        category="Advanced Topics",
        title="Memory Efficiency & Performance Tuning on 16 GB Macs",
        keywords=("performance", "memory", "slow", "lag", "cache", "proxy", "preview", "16gb", "m1"),
        purpose="Keep canvas drawing, playback, and long projects fast and within unified memory limits.",
        when_to_use="Use when working on 100+ frame scenes or running alongside other heavy macOS apps.",
        steps=(
            "Open <b>Settings & Personalization</b> (<code>Cmd+,</code>) -> <b>Animation</b> and switch <b>Canvas Preview Resolution</b> to <code>Medium Proxy (75%)</code> or <code>Fast Low-Memory Proxy (50%)</code>. Final exports always render at 100% quality!",
            "In <b>AI & Performance</b>, adjust <b>QImage Render Cache Limit</b> (default <code>256 MB</code>) and <b>Unload Idle AI Model After</b> (default <code>300 sec</code>).",
            "Open <b>Health</b> in the left rail at any time to view live Process RSS, Cache hit rate, and click <b>Trim Render Caches</b>.",
        ),
        expected_outcome="Smooth 12–24 FPS preview and sub-3ms stroke responsiveness without unbounded RAM growth.",
        common_mistakes=(
            "Setting cache limits above 1024 MB when multiple heavy external apps are open on a 16 GB Mac.",
        ),
        troubleshooting="When available system RAM drops below your configured warning threshold, the studio automatically trims cached thumbnails/frames while preserving all unsaved strokes.",
        related_topics=("model_management", "troubleshooting"),
    ),
    HelpArticle(
        topic_id="backup_and_recovery",
        category="Troubleshooting",
        title="Autosave, Checkpoints, Integrity Validation & Crash Recovery",
        keywords=("recovery", "crash", "checkpoint", "backup", "autosave", "corrupt", "missing", "restore"),
        purpose="Protect your creative work against power loss, accidental deletions, or interrupted operations.",
        when_to_use="Use before major experimental edits or if a session was interrupted.",
        steps=(
            "Use <b>File -> Save Recovery Checkpoint</b> before large structural edits to create an immutable snapshot in <code>checkpoints/</code>.",
            "Enable <b>Incremental Background Autosave</b> in <code>Cmd+,</code> (default every <code>120 sec</code>).",
            "Open <b>Home</b> or <b>Health</b> to see non-destructive <b>Project Integrity</b> checks (SQLite <code>PRAGMA integrity_check</code> + drawing reference verification).",
            "If needed, choose <b>File -> Restore Latest Checkpoint</b> to roll back safely.",
        ),
        expected_outcome="Verified asset referential integrity and zero lost drawings across unexpected restarts.",
        common_mistakes=(
            "Manually renaming JSON files inside scenes/scene_001/drawings/ in Finder — always manage frames inside the studio.",
        ),
        troubleshooting="Ajuobaa never silently discards broken references; inspect the exact missing file path in the Health workspace.",
        related_topics=("troubleshooting", "advanced_topics"),
    ),
    HelpArticle(
        topic_id="offline_operation",
        category="Advanced Topics",
        title="Offline Guarantees & Privacy Architecture",
        keywords=("offline", "privacy", "network", "internet", "telemetry", "security"),
        purpose="Explain how Ajuobaa guarantees 100% air-gapped creative production.",
        when_to_use="Consult when verifying studio compliance for offline or privacy-sensitive environments.",
        steps=(
            "Disconnect Wi-Fi / Ethernet after installing dependencies (and optional model weights).",
            "All project files remain in your chosen local folder; logs rotate locally in <code>~/.ajuobaa/logs/</code>.",
            "Diagnostic exports exclude your story text and drawings by default.",
        ),
        expected_outcome="Complete Story -> Keyframe -> In-Between -> Hand-Edit -> MP4 production with zero network sockets.",
        common_mistakes=("Attempting to click 'Download & Install' in Model Manager while Wi-Fi is disabled.",),
        troubleshooting="Pre-install models on an internet-connected machine or copy the model folder into ~/.ajuobaa/models/.",
        related_topics=("model_management", "advanced_topics"),
    ),
    HelpArticle(
        topic_id="troubleshooting",
        category="Troubleshooting",
        title="Troubleshooting Common Studio & Export Issues",
        keywords=("error", "fail", "startup", "stutter", "ffmpeg", "help", "fix", "diagnostic"),
        purpose="Quickly diagnose and resolve common drawing, playback, model, or export problems.",
        when_to_use="Consult whenever an error dialog directs you here or something behaves unexpectedly.",
        steps=(
            "Open the <b>Health</b> workspace in the left rail to inspect live Database, Asset, Memory, and Error Pattern diagnostics.",
            "Match any displayed Error Code (e.g., <code>EXPORT_FAILED</code>, <code>MODEL_NOT_INSTALLED</code>) against its Recommended Action.",
            "Click <b>Export Privacy-Safe Diagnostics</b> if saving a local snapshot for engineering review.",
        ),
        expected_outcome="Clear identification of what happened, why, whether your project is safe, and how to recover.",
        common_mistakes=("Deleting a project folder when an export fails — export errors never corrupt your editable project.",),
        troubleshooting="Run `.venv/bin/python scripts/verify_environment.py` in Terminal to verify Python, PySide6, MLX, and FFmpeg.",
        related_topics=("backup_and_recovery", "performance_tuning", "audio_and_export"),
    ),
    HelpArticle(
        topic_id="advanced_topics",
        category="Advanced Topics",
        title="Project Data Format, Agent Tool Registry & Logs",
        keywords=("architecture", "json", "sqlite", "tool registry", "logs", "format", "advanced"),
        purpose="Reference the open disk format (`project.json`, `project.db`, drawing JSON) and deterministic agent architecture.",
        when_to_use="Use when archiving projects, inspecting drawing JSON files, or reviewing rotating JSONL logs.",
        steps=(
            "Inspect <code>project.json</code> for top-level FPS and canvas dimensions, and <code>scenes/scene_001/drawings/*.json</code> for vector strokes.",
            "Review <code>~/.ajuobaa/logs/studio.jsonl</code> and <code>diagnostics.jsonl</code> (capped at 5 MB × 5 rotating files).",
        ),
        expected_outcome="Transparent, human-inspectable project storage with zero vendor lock-in.",
        common_mistakes=("Editing project.db manually while the project is open in the studio.",),
        troubleshooting="Use 'Save As...' to create a clean compacted copy of any project.",
        related_topics=("backup_and_recovery", "offline_operation"),
    ),
)


def search_help_articles(query: str) -> list[HelpArticle]:
    q = query.strip().lower()
    if not q:
        return list(HELP_ARTICLES)

    tokens = [tok for tok in q.replace("?", " ").split() if len(tok) > 1]
    scored: list[tuple[int, HelpArticle]] = []
    for art in HELP_ARTICLES:
        hay_title = art.title.lower()
        hay_kw = " ".join(art.keywords).lower()
        hay_body = f"{art.purpose} {art.when_to_use} {' '.join(art.steps)} {art.troubleshooting}".lower()

        score = 0
        if q in hay_title:
            score += 12
        if q in hay_kw:
            score += 10
        if q in hay_body:
            score += 6
        for tok in tokens:
            if tok in hay_title:
                score += 4
            if tok in hay_kw:
                score += 3
            if tok in hay_body:
                score += 1
        if score > 0:
            scored.append((score, art))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [art for _, art in scored]


def get_help_article(topic_id: str) -> HelpArticle:
    for art in HELP_ARTICLES:
        if art.topic_id == topic_id:
            return art
    return HELP_ARTICLES[0]
