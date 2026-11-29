# OCR comparison for the Glasgow annual report PDFs (part d of the meeting pack)
# Compares three text sources for the same pages:
#   embedded_text = the text layer already inside the PDF
#   tess_default  = Tesseract OCR, default settings
#   tess_psm6     = Tesseract OCR, page-segmentation mode 6 (one uniform block, spacing kept)
#
# One-time setup:   install.packages(c("pdftools", "tesseract"))
#
# How to run (R Studio): set the working directory to the project folder (the one that holds pdf/),
# edit the settings below, then run   source("ocr_test.R")
# The table is printed, shown in the Viewer and saved to results/ocr_comparison.csv.
#
# Accuracy columns need hand-typed text for each page, saved as truth/page_<N>.txt
# (N = the PDF page number, not the number printed on the page). Without truth files you still get
# chars and numbers_found, but char_accuracy and number_recall are NA.

# ---- settings (edit these) ---------------------------------------------------
PDF_PATH  <- file.path("pdf", "Glasgow-Baths-Department-Annual-Reports-1908-1917.pdf")
PAGES     <- c(5, 20, 40)
TRUTH_DIR <- "truth"
DPI       <- 300
RUN_NOW   <- TRUE      # set to FALSE to only load the functions

# ---- accuracy helpers (base R only) -----------------------------------------
norm_text <- function(x) {
  x <- gsub("[[:space:]]+", " ", x)
  trimws(x)
}

# 1 - (edit distance / length of truth). Very long pages are skipped (NA) because the
# edit-distance matrix would need too much memory.
char_accuracy <- function(ocr, truth, max_cells = 4e7) {
  ocr <- norm_text(ocr); truth <- norm_text(truth)
  if (nchar(truth) == 0) return(NA_real_)
  if (as.numeric(nchar(ocr)) * as.numeric(nchar(truth)) > max_cells) {
    message("  page too long for the edit-distance check; char_accuracy set to NA")
    return(NA_real_)
  }
  max(0, 1 - drop(utils::adist(ocr, truth)) / nchar(truth))
}

number_tokens <- function(x) {
  m <- regmatches(x, gregexpr("[0-9][0-9,.]*[0-9]|[0-9]", x))[[1]]
  gsub("[,.]+$", "", m)
}

# share of numbers in the truth that also appear in the OCR text (each counted once)
number_recall <- function(ocr, truth) {
  t <- number_tokens(truth); o <- number_tokens(ocr)
  if (length(t) == 0) return(NA_real_)
  hit <- 0L
  for (tok in t) {
    i <- match(tok, o)
    if (!is.na(i)) { hit <- hit + 1L; o <- o[-i] }
  }
  hit / length(t)
}

# ---- optional helper: draft truth files to correct by hand -------------------
# Writes the embedded text of each page to truth/page_<N>.txt (existing files are never overwritten).
# WARNING: these are only drafts. Correct every line against the page image, otherwise the
# embedded_text method will look more accurate than it really is.
make_truth_drafts <- function(pdf_path = PDF_PATH, pages = PAGES, truth_dir = TRUTH_DIR) {
  stopifnot(file.exists(pdf_path))
  embedded <- pdftools::pdf_text(pdf_path)
  dir.create(truth_dir, showWarnings = FALSE, recursive = TRUE)
  for (p in pages) {
    if (p < 1 || p > length(embedded)) next
    tf <- file.path(truth_dir, sprintf("page_%d.txt", p))
    if (file.exists(tf)) { message("Kept existing ", tf); next }
    writeLines(embedded[p], tf)
    message("Draft written: ", tf, "  (now correct it by hand)")
  }
  invisible(NULL)
}

# ---- main comparison ---------------------------------------------------------
compare_ocr <- function(pdf_path, pages, truth_dir = NULL, dpi = 300,
                        out_csv = file.path("results", "ocr_comparison.csv")) {
  if (!file.exists(pdf_path)) {
    stop("PDF not found: ", pdf_path, " (working directory is ", getwd(), ")")
  }
  if (!requireNamespace("pdftools", quietly = TRUE)) stop("Install pdftools")
  if (!requireNamespace("tesseract", quietly = TRUE)) stop("Install tesseract")
  
  # make sure the English language data is available for Tesseract
  have_eng <- tryCatch("eng" %in% tesseract::tesseract_info()$available,
                       error = function(e) FALSE)
  if (!have_eng) tesseract::tesseract_download("eng")
  
  message("Reading the embedded text layer ...")
  embedded <- pdftools::pdf_text(pdf_path)           # text layer, if the scan already has one
  engines <- list(
    tess_default = tesseract::tesseract("eng"),
    tess_psm6    = tesseract::tesseract("eng", options = list(
      tessedit_pageseg_mode = 6, preserve_interword_spaces = 1))
  )
  img_dir <- tempfile("pages_"); dir.create(img_dir)
  on.exit(unlink(img_dir, recursive = TRUE), add = TRUE)
  
  rows <- list()
  for (p in pages) {
    if (p < 1 || p > length(embedded)) { warning("Page ", p, " out of range"); next }
    message("Page ", p, ": converting and running OCR ...")
    img <- pdftools::pdf_convert(pdf_path, pages = p, format = "png", dpi = dpi,
                                 filenames = file.path(img_dir, sprintf("page_%04d.png", p)),
                                 verbose = FALSE)
    truth <- NULL
    if (!is.null(truth_dir)) {
      tf <- file.path(truth_dir, sprintf("page_%d.txt", p))
      if (file.exists(tf)) {
        truth <- paste(readLines(tf, warn = FALSE), collapse = "\n")
      } else {
        message("  no truth file ", tf, " (accuracy columns will be NA for this page)")
      }
    }
    candidates <- c(list(embedded_text = embedded[p]),
                    lapply(engines, function(e) tesseract::ocr(img, engine = e)))
    for (nm in names(candidates)) {
      txt <- candidates[[nm]]
      rows[[length(rows) + 1]] <- data.frame(
        pdf = basename(pdf_path), page = p, method = nm,
        chars = nchar(norm_text(txt)),
        numbers_found = length(number_tokens(txt)),
        char_accuracy = if (is.null(truth)) NA_real_ else char_accuracy(txt, truth),
        number_recall = if (is.null(truth)) NA_real_ else number_recall(txt, truth),
        stringsAsFactors = FALSE)
    }
  }
  if (length(rows) == 0) stop("No pages were processed; check the page numbers.")
  res <- do.call(rbind, rows)
  dir.create(dirname(out_csv), showWarnings = FALSE, recursive = TRUE)
  write.csv(res, out_csv, row.names = FALSE)
  message("Saved: ", normalizePath(out_csv, mustWork = FALSE))
  res
}

# mean accuracy per method (only pages that have a truth file)
summarise_ocr <- function(res) {
  if (all(is.na(res$char_accuracy)) && all(is.na(res$number_recall))) {
    message("No truth files were found, so there are no accuracy figures yet. ",
            "Type the correct text of each page into ", TRUTH_DIR, "/page_<N>.txt and run again.")
    return(invisible(NULL))
  }
  aggregate(cbind(char_accuracy, number_recall) ~ method, data = res, FUN = mean)
}

# ---- run ---------------------------------------------------------------------
if (RUN_NOW) {
  res <- compare_ocr(PDF_PATH, PAGES, truth_dir = TRUTH_DIR, dpi = DPI)
  print(res)
  summ <- summarise_ocr(res)
  if (!is.null(summ)) { cat("\nMean accuracy by method:\n"); print(summ) }
  if (interactive()) View(res)
}