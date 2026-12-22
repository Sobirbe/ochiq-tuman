# Data publication policy

Official aggregate SIAT/stat.uz statistics may be reused with attribution under paragraphs 21–22 of the official dissemination policy: https://stat.uz/en/legal-acts/ensuring-the-quality-of-official-statistics

Baseline: 206 units; 51,707 official observations; 8,296 supplementary observations. Local SQLite integrity check passed. Supplementary data must not be published until provider-specific terms are verified. Preserve original source URLs, units, reference years, missingness and SOATO codes. Never infer district GRP from regional GRP.

Architecture: local SQLite research database, reproducible Python exports, static JSON/GeoJSON on GitHub Pages. Publish only explicitly approved tables; do not commit the full mixed-source database. District boundaries require separate provenance and licence checks.

Status: official data reuse policy verified; approved SIAT tables published and deployed at https://sobirbe.github.io/ochiq-tuman/. Supplementary data remain unpublished until provider terms are verified.
