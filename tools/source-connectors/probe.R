# Manual package smoke probe. This does not schedule, write data, or export records.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L || !args[1] %in% c("pgatourR", "golfastr") ||
    !grepl("^[0-9]{4}$", args[2])) {
  stop("Usage: Rscript probe.R pgatourR|golfastr YEAR", call. = FALSE)
}
year <- as.integer(args[2])
tryCatch({
  if (args[1] == "pgatourR") {
    result <- pgatouR::pga_schedule(year = year, tour = "R")
  } else {
    result <- golfastr::load_schedule(year = year, tour = "pga")
  }
  if (!is.data.frame(result) || nrow(result) < 1L) stop("No schedule rows")
  cat("Source:", args[1], "\nRows:", nrow(result), "\nColumns:", paste(names(result), collapse=", "), "\n")
  cat("Identity and coverage require review before ingestion.\n")
}, error = function(e) {
  # Do not print upstream error contents that could include credentials.
  cat("Source probe failed:", class(e)[1], "\n", file = stderr())
  quit(status = 1L)
})
