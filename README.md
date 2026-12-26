# TESS ID

A browser-based, TIC-ID-only interface for retrieving public TESS light curves from MAST and running a preliminary transit search.

## What it does

1. Accepts a numeric TESS Input Catalog (TIC) ID.
2. Searches public TESS light-curve products through Lightkurve/MAST.
3. Downloads up to five available products, preferring SPOC products.
4. Stitches and cleans the light curve.
5. Runs an Astropy Box Least Squares (BLS) period search.
6. Displays the normalized light curve, phase-folded curve, and candidate signal metrics.

## Deploy to Render

This repository includes `render.yaml`.

1. Create a new repository on GitHub.
2. Upload all files and folders from this repository's root.
3. In Render, choose **New → Web Service** and connect the GitHub repository.
4. Confirm the build command `pip install -r requirements.txt`.
5. Confirm the start command `gunicorn app:app`.
6. Deploy, then open the public Render URL.

The first request on a free hosted instance may be slow if the service has been sleeping.

## Run locally (optional)

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:10000`.

## Scientific limitations

This is a prototype screening tool, not a validated exoplanet discovery pipeline. A BLS peak can be caused by stellar variability, eclipsing binaries, aliases, instrumental systematics, or noise. It does not calculate a calibrated probability that a signal is a planet, nor does it establish a confirmed discovery.

For research use, document the exact TIC, sectors/products, cleaning choices, search grid, and software version. Validate candidate signals against authoritative catalogs and perform injection/recovery tests before drawing scientific conclusions.

## Project structure

```text
tess-id/
├── app.py
├── requirements.txt
├── render.yaml
├── README.md
├── LICENSE
├── .gitignore
└── static/
    └── index.html
```


## Deployment troubleshooting

After deployment, open `https://YOUR-SERVICE.onrender.com/healthz`.
A healthy deployment returns JSON similar to `{"status":"ok","service":"tess-id"}`.
If `/healthz` shows an HTML 404 page, the public URL is not serving this Flask app or the deployment did not use the repository root. Check the Render service's **Root Directory**, **Build Command**, **Start Command**, and deploy logs. The Root Directory should be blank when the repository files are at the repository root.
