# Medical School

Responsive Vue 3 + Vite frontend prototype based on the supplied Figma frames.

## Run locally

```sh
npm install
npm run dev
```

Create a production build with `npm run build`.

The prototype uses in-memory demonstration data. Navigation, archive/forum search, task answer submission, and forum replies work in the browser; it does not connect to a backend or provide real clinical answer evaluation.

## Publish to GitHub Pages

1. Push the project to the `main` branch of a GitHub repository.
2. In **Settings → Pages**, set the source to **GitHub Actions**.
3. The workflow in `.github/workflows/deploy.yml` builds and deploys the site on each push to `main`. It can also be started manually from the Actions tab.

The build automatically sets the base path for a project repository. Hash-based routes support direct links and page refreshes on GitHub Pages. If your default branch is not `main`, update the workflow trigger to match it.
