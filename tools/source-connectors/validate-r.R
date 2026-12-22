# Isolated, read-only live smoke test. Never opens a database or writes raw rows.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1L || !args[1] %in% c("pgatouR", "golfastr"))
  stop("Usage: Rscript validate-r.R pgatouR|golfastr", call. = FALSE)
pkg <- args[1]
pins <- c(pgatouR = "74551e5bebc9e189781d75a88d57c68c87ec4860",
          golfastr = "008caa2a8b3223cdd8fa1ee7406f1df7ee10e534")
repos <- c(pgatouR = "Nickolai-Brennan/pgatouR",
           golfastr = "Nickolai-Brennan/golfastr_copy")
options(timeout = 90)
# Install from the exact reviewed revision; never install into FastAPI.
if (!requireNamespace("remotes", quietly = TRUE))
  install.packages("remotes")
remotes::install_github(paste0(repos[[pkg]], "@", pins[[pkg]]),
                        upgrade = "never", dependencies = NA)
if (!requireNamespace("jsonlite", quietly = TRUE)) install.packages("jsonlite")
stopifnot(as.character(packageVersion(pkg)) == "0.3.0",
          identical(packageDescription(pkg, fields = "RemoteSha"), pins[[pkg]]))
check <- function(ok, label) {
  if (!isTRUE(ok)) stop(label, call. = FALSE)
}
stage <- "schedule"
tryCatch({
  # Exactly one logical schedule call per package. No Python schedule probe.
  if (pkg == "pgatouR") {
    result <- pgatouR::pga_schedule(year = 2026L, tour = "R")
    keys <- c("tournament_id", "tournament_name", "year")
    check(all(keys %in% names(result)), "PGA schedule contract changed")
    check(nrow(result) > 0, "PGA schedule empty")
    id <- result$tournament_id
    check(all(!is.na(id) & grepl("^R2026[0-9]{3}$", id)), "PGA event identity")
    check("R2026011" %in% id, "Expected 2026 event absent")
    check(all(!is.na(result$year) & as.character(result$year) == "2026"),
          "Season mismatch")
  } else {
    result <- golfastr::load_schedule(year = 2026L, tour = "pga")
    keys <- c("event_id", "tournament_name", "start_date", "end_date")
    check(all(keys %in% names(result)), "ESPN schedule contract changed")
    check(nrow(result) > 0, "ESPN schedule empty")
    id <- result$event_id
    check(all(!is.na(id) & grepl("^[0-9]+$", id)), "ESPN event identity")
    check(all(!is.na(result$start_date) & !is.na(result$end_date) &
              result$start_date <= result$end_date), "ESPN date range")
    check(any(format(result$start_date, "%Y") == "2026"), "Requested season absent")
  }
  check(!anyDuplicated(id), "Duplicate event IDs")
  check(all(!is.na(result$tournament_name) & nzchar(trimws(result$tournament_name))),
        "Missing event names")
  report <- list(package = pkg, revision = pins[[pkg]],
                 version = as.character(packageVersion(pkg)), season = 2026L,
                 operation = "schedule", status = "passed", rows = nrow(result),
                 unique_event_ids = length(unique(id)), columns = names(result),
                 ingestion_enabled = FALSE)
  dir.create("validation-results", showWarnings = FALSE)
  jsonlite::write_json(report, file.path("validation-results", paste0(pkg, ".json")),
                       auto_unbox = TRUE, pretty = TRUE)
  cat(jsonlite::toJSON(report, auto_unbox = TRUE, pretty = TRUE), "\n")
}, error = function(e) {
  # Do not dump upstream response bodies, request headers or secrets in public CI.
  cat("Validation failed:", pkg, stage, class(e)[1], "\n", file = stderr())
  quit(status = 1L)
})
