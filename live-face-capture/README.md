Run docker build using the below command to supply the build time argument

docker build -t live-face-capture:2.0 .

Optional build-time settings (put them in `app/.env`, which is git-ignored):

- `REACT_APP_API_ENDPOINT` – upload URL (default `https://localhost:8080/upload`)
- `REACT_APP_API_KEY` – sent as `X-API-Key` when the API is started with `API_KEY`.
  It is embedded in the JavaScript bundle, so use it only on a trusted network.
