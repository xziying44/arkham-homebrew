# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.5.4] - 2026-12-20

### Added
- Cards can now be rendered in Russian. The project includes the required fonts and a Russian README.

### Changed
- Packaging now builds the frontend from source to keep the bundled UI up to date. All platforms in a release share the same frontend build, and Git no longer tracks `static/`.

## [3.5.3] - 2026-12-01

### Added
- **Art version selector for all card types**: Every non-card-back type (support, location, investigator, scenario reference, etc.) can now choose Season 1 / Season 2 at the top of the editor. Types without Season 2 art fall back to Season 1 art under Season 2.

### Fixed
- **Season 2 bracket semantics**: Bracketed text such as `[Fast]` in Season 2 card bodies is kept as written instead of being converted to flavor text. Season 1 behavior is unchanged.
- **Legacy save compatibility**: Only an explicit `art_version: "2.0"` renders as Season 2; saves missing the field always render as Season 1.
- **New card default version**: New cards explicitly write `art_version: "2.0"` and default to Season 2.

## [3.5.2] - 2026-11-30

### Fixed
- **Missing new UI in packaged builds**: Rebuilt the frontend and synced it into `static/`, fixing missing "Create from Template" / "Art Version" options in the installed app.

### Credits
- Thanks to @梦花吹雪 for providing the Season 2 card templates.

## [3.5.1] - 2026-11-30

### Fixed
- **macOS DMG build**: Switched the DMG compression format from `UDBZ` to `UDZO` for compatibility with newer dmgbuild releases, fixing the GitHub Actions `Create DMG` failure.

## [3.5.0] - 2026-11-30

### Added
- **Official 2.0 player card templates**: Updated event, skill, weakness event/enemy card art with matching new layouts.
- **Season 1 / Season 2 art switch**: Added the `art_version` field and a top-of-editor switch; card types without Season 2 art default to Season 1.
- **2.0 template gallery**: New "Create from Template" entry in the file tree "+" menu, covering event/skill/weakness × six classes with prefilled type, class, level, cost, enemy damage/horror and other defaults.
- **Localization**: Template gallery, art version, season options, hints and card editor header fields are bilingual (zh/en).

### Improved
- Unified skill card text box at left=22; aligned weakness enemy text box, victory points, enemy label and damage/horror icons with the new art.
- Split the card editor header into two rows (language/card type + art version) to avoid crowding in English.
- Moved the Season 2 weakness event basic-weakness icon to the top-right, aligned with other player card class icons.

### Fixed
- Cards without `art_version` now default to Season 2 instead of showing an empty art version.
- Fixed the English language-saved toast showing a raw i18n key.

## [3.4.2] - 2026-06-27

### Fixed
- **Card Back Export Size**: Fixed image-only card backs (player back, encounter back, etc.) not scaling to the front size when the bleed DPI exceeds 300. The DPI target-size scaling lived inside the text-layer drawing step, so card backs without a text layer returned early and skipped scaling, staying at the 300 DPI size.

## [3.4.1] - 2026-03-15

### Added
- **Steam Cloud Upload**: Added a new `Steam Cloud` upload mode alongside Cloudinary and ImgBB. It reuses the local HTTP service to generate TTS-loadable image URLs without requiring any third-party host configuration.
- **Quick Export From Upload Page**: After uploads complete, you can export TTS items directly from the upload page without going back to the content package editor.
- **Steam Cloud Guide**: Added an in-page Steam Cloud upload tutorial with built-in instructions and guide images.

### Fixed
- **Auto Numbering**: Fixed player-card auto-numbering rules with stable class order, investigator-signature grouping, bonded card adjacency, full-art card base-type sorting, and ignored investigator mini cards.
- **Large Art Skill Cards**: Fixed the top-left type label on large art skill cards incorrectly showing as “Event”.

## [3.4.0] - 2025-11-24

### Added
- **Rich Text Editor**: Added `BodyRichTextEditor` with support for paragraphs, non-breaking spaces (nbsp), and keyword tags.
- **UI Components**: Added special UI components with color adaptation; introduced editor grouping; replaced the numeric click component with a dial interface.
- **Card Configuration**: Added individual bottom icon configuration; Investigator card bottom info supports Full Art mode; added a new back name tag; bottom illustration info now supports Chinese characters.
- **Editor UX**: The editor remembers the selected tab when switching; export parameters are now saved.

### Improved
- **Full Art Cards**: Reduced the glow range and optimized script support.
- **Visual Polish**: Optimized fonts for Chinese bottom info; adjusted component order for Asset card values; fixed element offset issues.
- **Workflow & Performance**: Card images are no longer generated automatically on save to improve speed; optimized navigation position after uploads.

### Fixed
- **Editor**: Fixed jumping in editor groups; fixed a crash when calling `getFieldValue` on the mini-card back editor; fixed an issue where font size tags did not recognize negative numbers.
- **System Stability**: Implemented strong data isolation for saved card files to prevent corruption; fixed a persistence issue when reference IDs were empty during script generation; fixed the upload button getting stuck after a failure; added missing localization strings.

## [3.3.0] - 2025-11-17

### Added
- **Unofficial Large Art Card Templates**: Added three new unofficial large art card templates (Asset, Event, and Skill cards)
- **Linux Platform Support**: Official support for Linux distributions

### Changed
- Updated Rule Reference Mini Card type

## [3.2.1] - 2025-11-15

### Added
- **Custom Card Language Configuration**: Added support for custom card language configuration

### Changed
- **Deck Builder Feature Removed**: The deck builder feature has been officially deprecated. Users are advised to use the new Content Package module for related operations

### Improved
- **TTS Export Optimization**: Optimized card names and type tags when exporting to Tabletop Simulator (TTS)
- **File Size Limit Removed**: Removed file size restrictions when scanning card types
- **Visual Alignment**: Improved icon centering alignment on Location cards

### Fixed
- **TTS Export Fix**: Fixed incorrect tags when exporting Enemy and Treachery cards to TTS
- **Icon Misalignment**: Fixed bleed and misalignment issues with the "Commit" icon on Event cards
- **Text Tag Conflict**: Fixed conflict between `<size>` tag and `<font>` tag in text styles

---

## Version Notes

- **Major version (X.0.0)**: Incompatible API changes
- **Minor version (0.X.0)**: Backwards-compatible new features
- **Patch version (0.0.X)**: Backwards-compatible bug fixes
