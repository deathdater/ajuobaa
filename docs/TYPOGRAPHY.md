# Ajuobaa — Typography System

See also [`assets/branding/typography/typography-guidelines.md`](../assets/branding/typography/typography-guidelines.md).

## 1. System Typeface Stack
Ajuobaa uses Apple's native macOS UI font stack:
```css
font-family: ".AppleSystemUIFont", "Helvetica Neue", "Arial";
```
For technical logs, diagnostic IDs, and filesystem paths:
```css
font-family: "SF Mono", "Menlo", "Monaco", monospace;
```

## 2. Wordmark Proportions
In SVG brand assets (`assets/branding/logo/*.svg`), the **Ajuobaa** wordmark is set in `SF Pro Display` / `Helvetica Neue` Bold (`700`) with tight `-0.5 px` tracking for a confident editorial silhouette, balanced by uppercase `1.5 px` tracked supporting descriptors (`BRING STORIES TO LIFE` / `2D ANIMATION STUDIO`).

## 3. UI Type Scale (`1.0x` Default, Scalable `0.85x–1.35x`)
- **Workspace Title (`16 px`, Bold `700`)**: Anchors each studio workspace without consuming vertical canvas space.
- **Section Heading (`12 px`, Semibold `600`)**: Organizes Layers, Inspector tabs, and Breadcrumb hierarchy.
- **Body & Controls (`13 px`, Regular `400`)**: Optimized for multi-hour reading comfort on Retina Mac displays.
- **Metadata & Badges (`11 px`, Medium `500`)**: Compact exposure counts, durations, and keyboard shortcut hints.
