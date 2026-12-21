# UX Architectural Decisions

## UX-001: Left Workspace Rail + Breadcrumb Context Bar
- **Problem**: Previous top-only tab bar mixed core drawing tools with secondary administrative dialogs and hid Asset Library, Help, and System Health inside menus.
- **Decision**: Provide a collapsible macOS-style left Workspace Rail (`Home`, `Story`, `Storyboard`, `Characters`, `Animate`, `Assets`, `Help`, `Health`) paired with a top breadcrumb bar (`Project ▸ Scene ▸ Frame ▸ Save State`) while preserving `MainWindow.workspace_tabs` compatibility for programmatic navigation.

## UX-002: Distraction-Free Canvas Mode (`Ctrl+\`)
- **Problem**: Prolonged frame-by-frame drawing benefits from maximizing canvas screen area on 13"–14" M1 MacBooks.
- **Decision**: Allow one-shortcut toggling of the left rail, layer dock, and right inspector while keeping the drawing canvas and minimal playback/stroke shortcuts active.

## UX-003: Virtualized Exposure-Sheet Timeline
- **Problem**: Widget-per-frame timelines degrade visually and computationally past ~100 frames and prevent smooth click-and-drag scrubbing.
- **Decision**: Paint timeline cells directly with `QPainter` inside a virtualized strip showing frame indices, keyframe (`K`) vs hold (`—`) blocks, playhead needle, total scene duration in seconds, drag-to-scrub, and right-click context actions.

## UX-004: Contextual Help Without Modal Friction
- **Problem**: New animators may not know terms like *Onion Skin*, *Hold (+1)*, or *CRF*, while experienced animators do not want intrusive popups.
- **Decision**: Provide rich tooltips on every animation control, `?` contextual deep-links opening the exact topic in the searchable In-App Help Centre, and an optional dismissible Tutorial Banner that drives real application controls.

## UX-005: Structured Error Recovery Instead of Stack Traces
- **Problem**: Raw exception messages cause anxiety about whether creative work was lost.
- **Decision**: Map every operational failure to a stable `ErrorCode` in `ERROR_CATALOG`, state explicitly whether project data is safe, suggest concrete next steps, offer one-click recovery where applicable, and place diagnostic IDs inside a collapsible technical details section.
