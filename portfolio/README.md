# Portfolio

This directory is the source of truth for the live personal website. The GitHub Actions workflow `.github/workflows/portfolio-pages.yml` publishes this static HTML and its assets on pushes to this directory, as well as daily when refreshing Medium.

- Edit `portfolio/index.html` and `portfolio/assets/` on `main` for future site changes. Do not deploy design updates only to `gh-pages`: the scheduled workflow would publish the files from `main` again.
- The favicon is `portfolio/favicon.ico` with SVG and PNG variants in `assets/`. The LinkedIn link preview is `assets/social-preview.png`.
- Serve this directory with a static HTTP server. To refresh Medium cards locally, run `python3 scripts/refresh_medium.py` from this directory. If the feed is unavailable, the workflow publishes the existing snapshot.
- The original React source and the previous published site remain in the repository and backup branches.
