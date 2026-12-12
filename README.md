# Medical School

Сайт, на котором молодые врачи смогут прокачивать свои навыки, решая интерактивные задачи (по аналогии со спортивным программированием)

Responsive Vue 3 + Vite frontend prototype based on the supplied Figma frames.

## Publish to GitHub Pages

1. Push the project to the `main` branch of a GitHub repository.
2. In **Settings → Pages**, set the source to **GitHub Actions**.
3. The workflow in `.github/workflows/deploy.yml` builds and deploys the site on each push to `main`. It can also be started manually from the Actions tab.

The build automatically sets the base path for a project repository. Hash-based routes support direct links and page refreshes on GitHub Pages. If your default branch is not `main`, update the workflow trigger to match it.
