suppressMessages(library(shiny))
app <- source("app.R")$value
stopifnot(inherits(app, "shiny.appobj"))

# data integrity
stopifnot(nrow(dat) == nrow(unique(dat[, c("facility","date","series")])))
stopifnot(!anyNA(dat$value), all(dat$value > 0), inherits(dat$date, "Date"))
stopifnot(all(c("Citywide") %in% dat$facility), POP_SERIES %in% dat$series)

# known values from the reports
v <- function(f, s, y) {   # exactly one value must exist: a missing value is an error, not a silent pass
  x <- dat$value[dat$facility == f & dat$series == s & format(dat$date, "%Y") == y]
  if (length(x) != 1) stop(sprintf("expected one value for %s, %s, %s but found %d", f, s, y, length(x)), call. = FALSE)
  x
}
stopifnot(v("Citywide", "Bathers (all establishments)", "1917") == 1239135)
stopifnot(v("Citywide", "Bathers (all establishments)", "1900") == 754689)
stopifnot(v("Citywide", "Washers (all wash-houses)", "1916") == 1057877)
stopifnot(v("Citywide", "Population (as printed in reports)", "1913") == 1015717)
stopifnot(v("Maryhill", "Swimmers (swimming ponds)", "1916") == 65132)
# wash-house washers by establishment, read on the page scans: data/clean/baths_long.csv must be the merged dataset
if (!"Washers by machine (wash-house)" %in% dat$series)
  stop("data/clean/baths_long.csv is the old dataset: copy baths_long_merged.csv over it (RUN_STEPS section H) and run the test again", call. = FALSE)
if (nrow(dat) < 1789)
  stop(sprintf("baths_long.csv has %d rows but the merged dataset has 1,789: run build_phase2.py (RUN_STEPS section I)", nrow(dat)), call. = FALSE)
stopifnot(v("Woodside", "Washers (wash-house)", "1910") == 54524, v("Stobcross", "Washers (wash-house)", "1910") == 48311)
stopifnot(v("Cranstonhill", "Washers (wash-house)", "1920") == 64636, v("Greenhead", "Washers (wash-house)", "1920") == 37640)
stopifnot(v("Whiteinch", "Washers (wash-house)", "1927") == 20411, v("Kingston", "Washers by machine (wash-house)", "1927") == 16322)
wash_years <- sort(unique(dat$year[dat$series == "Washers (wash-house)" & dat$facility != "Citywide"]))
stopifnot(length(setdiff(1900:1927, wash_years)) == 0)   # no gap from 1900 to 1927
# values checked by hand or by sum in the validated dataset, which the automatic rebuild (939 rows) does not contain
stopifnot(v("Cranstonhill", "Swimmers (swimming ponds)", "1922") == 103979, v("Gorbals", "Swimmers (swimming ponds)", "1922") == 111571,
          v("Kinning Park", "Swimmers (swimming ponds)", "1909") == 66491)
stopifnot(v("Gorbals", "Washers (wash-house)", "1914") == 45183)
stopifnot(v("Citywide", "Bathers (all establishments)", "1960") == 3627218)
stopifnot(v("Citywide", "Washers (all wash-houses)", "1961") == 1318688)
stopifnot(v("Citywide", "Bathers (all establishments)", "1946") == 3249930)   # corrected figure
stopifnot(v("Citywide", "Total expenditure (GBP)", "1950") == 407635)
stopifnot(v("Citywide", "Revenue (GBP)", "1955") == 156537)
stopifnot(!any(dat$facility == "Citywide" & dat$series == "Washers (all wash-houses)" & format(dat$date, "%Y") == "1956"))   # not published
# values read by eye from the page scans
stopifnot(v("Woodside", "Swimmers (swimming ponds)", "1907") == 55913)
stopifnot(v("Kinning Park", "Swimmers (swimming ponds)", "1909") == 66491)
stopifnot(v("Whitevale", "Swimmers (swimming ponds)", "1923") == 146010)
stopifnot(v("Kennedy Street", "Washers (wash-house)", "1906") == 42222)
stopifnot(v("Gorbals", "Washers (wash-house)", "1911") == 39443)
# facility years sum to the printed totals
fs <- function(s, y) sum(dat$value[dat$series == s & dat$facility != CITY & format(dat$date, "%Y") == y])
stopifnot(fs("Swimmers (swimming ponds)", "1902") == 384795, fs("Swimmers (swimming ponds)", "1923") == 1173849,
          fs("Washers (wash-house)", "1906") == 531114, fs("Washers (wash-house)", "1911") == 736514)

# filter and per-1000 logic
f <- filter_series(dat, "Bathers (all establishments)", CITY, c(1900L, 1905L))
stopifnot(nrow(f) == 6, !is.unsorted(f$date))
p <- per_1000(f, dat)
stopifnot(abs(p$value[format(p$date, "%Y") == "1900"] - 754689 / 755730 * 1000) < 1e-9)
stopifnot(nrow(per_1000(filter_series(dat, "Swimmers (swimming ponds)", "Greenhead", c(1900L, 1905L)), dat)) == 0)

# finance identity: expenditure = revenue + deficit within 1 pound, every year
g <- function(s) { x <- dat[dat$facility == CITY & dat$series == s, ]; setNames(x$value, format(x$date, "%Y")) }
e <- g("Total expenditure (GBP)"); r <- g("Revenue (GBP)"); d <- g("Deficit met from rates (GBP)")
stopifnot(identical(names(e), names(r)), identical(names(e), names(d)), all(abs(e - r - d) <= 1))
# full period present for the main citywide series (1900 to 1960 = 61 years)
for (s in c("Bathers (all establishments)", "Population (as printed in reports)", "Revenue (GBP)"))
  stopifnot(all(as.character(1900:1960) %in% names(g(s))))

# server logic
testServer(server, {
  session$setInputs(series = "Bathers (all establishments)", fac = CITY,
                    yrs = c(1900L, 1917L), rate = FALSE, free_y = TRUE)
  stopifnot(nrow(filtered()) == 18)
  stopifnot(!is.null(output$plot), !is.null(output$preview))
  session$setInputs(rate = TRUE)
  stopifnot(nrow(filtered()) == 18, all(filtered()$value > 600 & filtered()$value < 1300))
  session$setInputs(yrs = c(1900L, 1960L))
  stopifnot(nrow(filtered()) == 61, all(filtered()$value > 600 & filtered()$value < 4000))
  session$setInputs(series = "Swimmers (swimming ponds)")
  r <- tryCatch(filtered(), shiny.silent.error = function(e) "validation")
  stopifnot(identical(r, "validation"))
  session$setInputs(rate = FALSE, series = character(0))
  r <- tryCatch(filtered(), shiny.silent.error = function(e) "validation")
  stopifnot(identical(r, "validation"))
})

# coverage table and source links (added for the Coverage and About tabs)
stopifnot(nrow(coverage) > 0, all(coverage$First <= coverage$Last))
cov_w <- coverage[coverage$Series == "Washers (all wash-houses)" & coverage$Facility == CITY, ]
stopifnot(nrow(cov_w) == 1, grepl("1956", cov_w[["Gaps (years missing within span)"]]))
stopifnot(nrow(REPORTS) == 6,
          all(startsWith(REPORTS$url, "https://www.bathsandwashhouses.co.uk/wp-content/uploads/2025/07/")),
          all(endsWith(REPORTS$url, ".pdf")))
stopifnot(plural(1, "facility", "facilities") == "facility", plural(2, "facility", "facilities") == "facilities")

# informational (not a failure): facility washers (stalls plus machine washing) against the citywide washers total, year by year
wf <- dat %>% filter(series %in% c("Washers (wash-house)", "Washers by machine (wash-house)"), facility != CITY) %>%
  group_by(year) %>% summarise(rows_sum = sum(value), n = n(), .groups = "drop")
wc <- dat %>% filter(series == "Washers (all wash-houses)", facility == CITY) %>%
  select(year, citywide = value)
chk <- inner_join(wf, wc, by = "year") %>% mutate(diff_pct = 100 * (rows_sum - citywide) / citywide)
off <- chk %>% filter(abs(diff_pct) > 0.1)
if (nrow(off) > 0) {
  message("Note: facility washers differ from the citywide total by more than 0.1% in: ",
          paste(off$year, collapse = ", "))
} else {
  message("Facility washers agree with the citywide total within 0.1% in all ", nrow(chk), " years.")
}

# missing-file and missing-column handling
e <- tryCatch(load_data("nope.csv"), error = function(e) conditionMessage(e)); stopifnot(grepl("not found", e))
tmp <- tempfile(fileext = ".csv"); readr::write_csv(data.frame(facility = "x", date = as.Date("1900-05-31"), series = "s", value = 1), tmp)
e <- tryCatch(load_data(tmp), error = function(e) conditionMessage(e)); stopifnot(grepl("missing column", e))

# Phase 2 additions
stopifnot(sum(dat$value[dat$series == "Washers (wash-house)" & format(dat$date, "%Y") == "1928"]) +
          sum(dat$value[dat$series == "Washers by machine (wash-house)" & format(dat$date, "%Y") == "1928"]) == 1356707)
stopifnot(v("Greenhead", "Washers (wash-house)", "1928") == 40603)
stopifnot(v("Citywide", "Admission charge, swimming ponds (pence)", "1920") == 3, v("Citywide", "Admission charge, swimming ponds (pence)", "1959") == 10)
stopifnot(v("Citywide", "Wash-house charge per hour (pence)", "1956") == 6)
stopifnot(nrow(dat) == 1789)
stopifnot(sum(dat$value[dat$series == "Swimmers (swimming ponds)" & format(dat$date, "%Y") == "1925"]) == 1200235,
          sum(dat$value[dat$series == "Swimmers (swimming ponds)" & format(dat$date, "%Y") == "1926"]) == 1384016,
          sum(dat$value[dat$series == "Swimmers (swimming ponds)" & format(dat$date, "%Y") == "1927"]) == 1434997)
stopifnot(sum(dat$value[dat$series == "Swimmers (swimming ponds)" & format(dat$date, "%Y") == "1932"]) == 1888901,
          sum(dat$value[dat$series == "Swimmers (swimming ponds)" & format(dat$date, "%Y") == "1956"]) == 2121028)
stopifnot(abs(v("Citywide", "Admission charge, swimming ponds (pence at 1939 prices)", "1939") - 4) < 0.01)
stopifnot(v("Citywide", "Mean air temperature, Scotland West (degrees C)", "1940") > 0)
# Notes carried by the data
cs <- function(f, s, y) dat$check_status[dat$facility == f & dat$series == s & format(dat$date, "%Y") == y]
stopifnot(grepl("note: ", cs("Citywide", "Population (as printed in reports)", "1913"), fixed = TRUE),
          grepl("note: ", cs("Citywide", "Population (as printed in reports)", "1922"), fixed = TRUE),
          grepl("note: ", cs("Citywide", "Population (as printed in reports)", "1944"), fixed = TRUE),
          grepl("booking was re-organised", cs("Citywide", "Washers (all wash-houses)", "1957"), fixed = TRUE))
# Seasonal temperature (year ended 31 May 1900: June to August 1899; December 1899 to February 1900)
stopifnot(abs(v("Citywide", "Mean air temperature, Scotland West, summer June to August (degrees C)", "1900") - 13.94) < 0.005,
          abs(v("Citywide", "Mean air temperature, Scotland West, winter December to February (degrees C)", "1900") - 1.82) < 0.005)
stopifnot(length(unique(dat$series)) == 20)
cat("ALL TESTS PASSED\n")
