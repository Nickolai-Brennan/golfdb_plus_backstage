# Install reviewed, pinned user forks on a separate R ingestion worker.
# This is an explicit manual install, not run by Backstage or FastAPI.
if (!requireNamespace("remotes", quietly = TRUE)) install.packages("remotes", repos="https://cloud.r-project.org")
remotes::install_github("Nickolai-Brennan/pgatouR@74551e5bebc9e189781d75a88d57c68c87ec4860", upgrade="never")
remotes::install_github("Nickolai-Brennan/golfastr_copy@008caa2a8b3223cdd8fa1ee7406f1df7ee10e534", upgrade="never")
