# Ajuobaa — Logo & Icon Usage

## 1. Logo System (`assets/branding/logo/`)
1. **`ajuobaa-primary.svg`**: Horizontal lockup pairing the Midnight Indigo squircle badge, wordmark, and *"BRING STORIES TO LIFE"* descriptor. Use on primary hero headers and documentation covers.
2. **`ajuobaa-dark.svg`**: Open symbol + light wordmark (`#F8FAFC`) for dark surfaces (`#10131B`–`#1F2432`).
3. **`ajuobaa-light.svg`**: High-contrast warm amber symbol + deep slate wordmark (`#0F172A`) for light paper surfaces.
4. **`ajuobaa-symbol.svg`**: Standalone mark without text for compact UI headers (`22 px`–`64 px`).
5. **`ajuobaa-monochrome.svg`**: Single-colour `currentColor` vector lockup for print, embossing, or monochrome watermarks.

## 2. macOS Application Icon (`assets/branding/icons/`)
- **`app-icon-source.svg`**: Scalable `1024×1024` vector master.
- **`app-icon-1024.png`**: High-resolution `1024×1024` RGBA PNG with continuous-curvature macOS squircle transparency.
- **`macos/Ajuobaa.iconset/` & `macos/Ajuobaa.icns`**: Complete 10-slice Retina iconset (`16×16` through `512×512@2x`) compiled via `/usr/bin/iconutil` and bundled automatically by `scripts/package_macos.sh`.

## 3. Clear Space & Minimum Size
- **Clear Space**: Maintain at least `25%` of the symbol's height as unobstructed padding around all four sides.
- **Minimum Sizes**:
  - Horizontal lockup with tagline: `180 px` wide minimum.
  - Standalone symbol / app icon: `16×16 px` minimum.

## 4. Incorrect Usage (Do Not)
- Do not stretch, skew, or alter the aspect ratio of the symbol or wordmark.
- Do not place a large watermark or logo inside the central animation drawing canvas.
- Do not replace the warm amber/cobalt palette with neon or low-contrast combinations.
- Do not add drop shadows or busy backgrounds behind the horizontal wordmark.
