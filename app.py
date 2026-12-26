import os
import traceback

import lightkurve as lk
import numpy as np
from astropy.timeseries import BoxLeastSquares
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static")


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.get("/healthz")
def health():
    return jsonify(status="ok", service="tess-id")


@app.errorhandler(404)
def handle_not_found(error):
    # Keep API errors machine-readable instead of returning Flask's HTML 404 page.
    if request.path.startswith("/api/"):
        return jsonify(error=f"API route not found: {request.path}"), 404
    return error


@app.get("/api/analyze")
def analyze():
    raw_tic = (request.args.get("tic") or "").strip()
    if not raw_tic.isdigit() or len(raw_tic) > 12:
        return jsonify(error="Enter a valid numeric TIC ID."), 400

    tic = int(raw_tic)
    try:
        search = lk.search_lightcurve(f"TIC {tic}", mission="TESS", author="SPOC")
        if len(search) == 0:
            search = lk.search_lightcurve(f"TIC {tic}", mission="TESS")
        if len(search) == 0:
            return jsonify(error=f"No public TESS light curves found for TIC {tic}."), 404

        products = search[:5]
        collection = products.download_all(flux_column="pdcsap_flux")
        if collection is None or len(collection) == 0:
            return jsonify(error="MAST returned no downloadable calibrated light curves."), 502

        light_curve = collection.stitch().remove_nans().remove_outliers(sigma=5).normalize()
        time = np.asarray(light_curve.time.value, dtype=float)
        flux = np.asarray(light_curve.flux.value, dtype=float)
        valid = np.isfinite(time) & np.isfinite(flux)
        time, flux = time[valid], flux[valid]

        if len(time) < 100:
            return jsonify(error="Too few usable measurements for a meaningful search."), 422

        baseline = float(np.max(time) - np.min(time))
        max_period = min(20.0, baseline / 2.0)
        if max_period <= 0.6:
            return jsonify(error="Available observations are too short for this search."), 422

        model = BoxLeastSquares(time, flux)
        periods = np.linspace(0.5, max_period, 3000)
        durations = np.array([0.5, 1, 1.5, 2, 3, 4, 5, 6]) / 24.0
        result = model.power(periods, durations, oversample=5)
        best = int(np.nanargmax(result.power))

        def thin(x, y, limit=1800):
            if len(x) <= limit:
                return x.tolist(), y.tolist()
            indices = np.linspace(0, len(x) - 1, limit).astype(int)
            return x[indices].tolist(), y[indices].tolist()

        period = float(result.period[best])
        duration = float(result.duration[best])
        epoch = float(result.transit_time[best])
        phase = ((time - epoch + period / 2) % period) - period / 2
        order = np.argsort(phase)

        return jsonify(
            tic=tic,
            search_results=len(search),
            downloaded_products=len(collection),
            points=len(time),
            baseline_days=round(baseline, 3),
            period_days=period,
            duration_hours=duration * 24,
            depth_fraction=float(result.depth[best]),
            depth_percent=float(result.depth[best]) * 100,
            bls_power=float(result.power[best]),
            time=thin(time, flux)[0],
            flux=thin(time, flux)[1],
            phase=thin(phase[order], flux[order])[0],
            phase_flux=thin(phase[order], flux[order])[1],
            note=("Preliminary automated BLS screen only. A peak is not a confirmed planet; "
                  "inspect aliases, stellar variability, eclipsing binaries, and known-target literature."),
        )
    except Exception as exc:
        traceback.print_exc()
        return jsonify(error=f"MAST retrieval or analysis failed: {str(exc)[:500]}"), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))
