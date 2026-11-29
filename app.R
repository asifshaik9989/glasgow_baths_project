# Glasgow Baths and Wash-houses, 1886 to 1961: time-series explorer
# Run in R Studio: open this file and click "Run App" (working directory = this folder).
# Needs: install.packages(c("shiny", "ggplot2", "dplyr", "readr", "DT", "bslib", "plotly"))
#
# Data: data/clean/baths_long.csv, columns
#   facility, date (year ended 31 May), series, value, unit, check_status, source

library(shiny)
library(bslib)
library(ggplot2)
library(plotly)
library(dplyr)
library(readr)
library(DT)

DATA_PATH      <- file.path("data", "clean", "baths_long.csv")
REQUIRED_COLS  <- c("facility", "date", "series", "value", "check_status")
CITY           <- "Citywide"
POP_SERIES     <- "Population (as printed in reports)"
RATE_SERIES    <- c("Bathers (all establishments)",
                    "Washers (all wash-houses)",
                    "Bathers (five older establishments only)")
BOUNDARY_YEAR  <- 1913L  # printed population basis jumps between 1912 and 1913
ARCHIVE_URL    <- paste0("https://www.bathsandwashhouses.co.uk/archive/your-local-buildings/glasgow/",
                         "glasgow-corporation-baths-and-wash-houses-annual-reports/")
REPORT_BASE    <- "https://www.bathsandwashhouses.co.uk/wp-content/uploads/2025/07/"
REPORTS <- data.frame(
  label = c("Reports 1891 and 1892, Annual Reports 1900 to 1907",
            "Annual Reports 1908 to 1917",
            "Annual Reports 1918 to 1927",
            "Annual Reports 1928 to 1940",
            "Annual Reports 1941 to 1951",
            "Annual Reports 1952 to 1961"),
  file  = c("Glasgow-Baths-Department-Reports-1891-1892-Annual-Reports-1900-1907.pdf",
            "Glasgow-Baths-Department-Annual-Reports-1908-1917.pdf",
            "Glasgow-Baths-Department-Annual-Reports-1918-1927.pdf",
            "Glasgow-Baths-Department-Annual-Reports-1928-1940.pdf",
            "Glasgow-Baths-Department-Annual-Reports-1941-1951.pdf",
            "Glasgow-Baths-Department-Annual-Reports-1952-1961.pdf"),
  stringsAsFactors = FALSE
)
REPORTS$url <- paste0(REPORT_BASE, REPORTS$file)

load_data <- function(path = DATA_PATH) {
  if (!file.exists(path)) {
    stop("Data file not found: ", path,
         ". Run the app from the project folder that contains data/clean/baths_long.csv.")
  }
  df <- read_csv(
    path,
    col_types = cols(.default = col_character(), date = col_date(), value = col_double()),
    show_col_types = FALSE
  )
  missing_cols <- setdiff(REQUIRED_COLS, names(df))
  if (length(missing_cols) > 0) {
    stop("baths_long.csv is missing column(s): ", paste(missing_cols, collapse = ", "))
  }
  df %>% mutate(year = as.integer(format(date, "%Y")))
}

filter_series <- function(df, sel_series, sel_fac, yrs) {
  df %>%
    filter(series %in% sel_series, facility %in% sel_fac,
           year >= yrs[1], year <= yrs[2]) %>%
    arrange(series, facility, date)
}

# Attendances per 1,000 population: citywide bathers and washers only
per_1000 <- function(df, all_data) {
  pop <- all_data %>%
    filter(facility == CITY, series == POP_SERIES) %>%
    select(date, population = value)
  df %>%
    filter(facility == CITY, series %in% RATE_SERIES) %>%
    inner_join(pop, by = "date") %>%
    mutate(value = value / population * 1000) %>%
    select(-population)
}

dat            <- load_data()
all_series     <- sort(unique(dat$series))
all_fac        <- c(CITY, sort(setdiff(unique(dat$facility), CITY)))
y_min          <- min(dat$year, na.rm = TRUE)
y_max          <- max(dat$year, na.rm = TRUE)
DEFAULT_SERIES <- intersect("Bathers (all establishments)", all_series)

plural <- function(n, one, many) if (n == 1) one else many

# Facility coverage sentence for the About tab, computed from the data so it stays correct when rows are added
year_list <- function(x, word = "and") {
  x <- as.character(x)
  if (length(x) == 1) x else paste(paste(x[-length(x)], collapse = ", "), word, x[length(x)])
}
facility_span <- function(df, series_name) {
  yrs <- sort(unique(df$year[df$series == series_name & df$facility != CITY &
                               !is.na(df$value) & !is.na(df$year)]))
  if (length(yrs) == 0) return(NULL)
  gaps <- setdiff(seq(min(yrs), max(yrs)), yrs)
  paste0(min(yrs), " to ", max(yrs),
         if (length(gaps) > 0) paste0(" (not ", year_list(gaps, "or"), ")") else "")
}
ponds_span <- facility_span(dat, "Swimmers (swimming ponds)")
wash_span  <- facility_span(dat, "Washers (wash-house)")
FAC_COVERAGE_TEXT <- paste0(
  "Facility series currently cover ",
  paste(c(if (!is.null(ponds_span)) paste0("swimming ponds for ", ponds_span),
          if (!is.null(wash_span))  paste0("wash-houses for ", wash_span)), collapse = " and "), ".")

# Coverage: years with a plotted value for every series and facility (whole dataset)
coverage <- dat %>%
  filter(!is.na(value), !is.na(year)) %>%
  group_by(Series = series, Facility = facility) %>%
  summarise(
    First = min(year),
    Last = max(year),
    `Years with data` = n_distinct(year),
    `Gaps (years missing within span)` = {
      gaps <- setdiff(seq(min(year), max(year)), year)
      if (length(gaps) == 0) "none" else paste(gaps, collapse = ", ")
    },
    .groups = "drop"
  ) %>%
  arrange(Series, Facility)

app_css <- "
  .app-header { background: linear-gradient(135deg, #2c3e50, #3b6e8f); color: #fff;
                padding: 1.25rem 1.5rem; border-radius: .5rem; margin: 1rem 0 1.25rem; }
  .app-header h1 { font-size: clamp(1.25rem, 4vw, 1.6rem); margin: 0 0 .25rem; font-weight: 600; }
  .app-header p  { margin: 0; opacity: .85; }
  .side-card { background: #f8f9fa; border: 1px solid #e3e7ea; border-radius: .5rem; padding: 1rem; }
  .side-card h6 { text-transform: uppercase; letter-spacing: .04em; font-size: .72rem;
                  color: #6c757d; margin: 1rem 0 .4rem; }
  .side-card h6:first-child { margin-top: 0; }
  .preset-row .btn { margin: 0 .25rem .25rem 0; }
  .stat-row { margin: .25rem 0 1rem; }
  .stat { display: inline-block; background: #eef3f7; border-radius: 1rem;
          padding: .25rem .8rem; margin: 0 .4rem .4rem 0; font-size: .85rem; color: #2c3e50; }
  .hint { font-size: .8rem; color: #6c757d; margin: -.25rem 0 .5rem; }
  .hint-warn { color: #b94a48; }
  .note { color: #555; font-size: .9rem; margin-top: .75rem; }
  .tab-pane { padding-top: 1rem; }
  .container-fluid { max-width: 1600px; margin: 0 auto; }
  .btn-row { display: flex; flex-wrap: wrap; gap: .5rem; }
  .btn-row .btn { margin: 0; }
  .nav-tabs { flex-wrap: nowrap; overflow-x: auto; overflow-y: hidden; white-space: nowrap; }
  .nav-tabs .nav-link { white-space: nowrap; }
  .dataTables_wrapper { font-size: .9rem; }
  @media (max-width: 575.98px) {
    .app-header { padding: 1rem; margin: .5rem 0 1rem; }
    .selectize-input, .selectize-input input, .form-control { font-size: 16px; }
    .stat { font-size: .78rem; padding: .2rem .6rem; }
    .dataTables_filter, .dataTables_length { text-align: left !important; float: none !important; }
  }
  @media (pointer: coarse) {
    .btn-sm { padding: .5rem .9rem; font-size: .95rem; }
    .checkbox label, .form-check-label { padding: .15rem 0; }
  }
"

ui <- fluidPage(
  title = "Glasgow Baths and Wash-houses",
  theme = bs_theme(version = 5, bootswatch = "flatly"),
  tags$head(
    tags$meta(name = "viewport", content = "width=device-width, initial-scale=1"),
    tags$style(HTML(app_css))
  ),
  div(class = "app-header",
      h1("Glasgow Baths and Wash-houses"),
      p("Annual report data, 1886 to 1961")),
  fluidRow(
    div(
      class = "col-12 col-lg-3 mb-3",
      tags$button("Show / hide filters", type = "button",
                  class = "btn btn-outline-primary w-100 mb-2 d-lg-none",
                  `data-bs-toggle` = "collapse", `data-bs-target` = "#filters"),
      div(id = "filters", class = "collapse show d-lg-block",
          div(class = "side-card",
      h6("Series"),
      selectizeInput("series", NULL, choices = all_series, selected = DEFAULT_SERIES,
                     multiple = TRUE,
                     options = list(plugins = list("remove_button"),
                                    placeholder = "Choose one or more series")),
      h6("Facility"),
      selectizeInput("fac", NULL, choices = all_fac, selected = CITY, multiple = TRUE,
                     options = list(plugins = list("remove_button"),
                                    placeholder = "Choose one or more facilities")),
      uiOutput("fac_hint"),
      actionButton("fac_all", "Select all available", class = "btn-outline-secondary btn-sm mb-2"),
      h6("Years"),
      sliderInput("yrs", NULL, min = y_min, max = y_max, value = c(y_min, y_max),
                  step = 1, sep = "", width = "100%"),
      div(class = "preset-row",
          actionButton("p_pre",  paste0(y_min, "\u2013", BOUNDARY_YEAR - 1L),
                       class = "btn-outline-secondary btn-sm"),
          actionButton("p_post", paste0(BOUNDARY_YEAR, "\u2013", y_max),
                       class = "btn-outline-secondary btn-sm"),
          actionButton("p_all",  "All years", class = "btn-outline-secondary btn-sm")),
      h6("Display"),
      checkboxInput("rate", "Per 1,000 population", FALSE),
      uiOutput("rate_hint"),
      checkboxInput("free_y", "Separate y-axis for each series", TRUE),
      hr(),
      div(class = "btn-row",
          downloadButton("dl", "Download selected data (CSV)", class = "btn-primary btn-sm"),
          actionButton("reset", "Reset", icon = icon("rotate-left"),
                       class = "btn-outline-secondary btn-sm"))
          ))
    ),
    div(
      class = "col-12 col-lg-9",
      uiOutput("summary"),
      tabsetPanel(
        tabPanel("Time series",
                 uiOutput("plot_ui"),
                 p(class = "note",
                   "Each point is a year ended 31 May. The printed population basis jumps from 800,000 (1912)",
                   "to 1,015,717 (1913), the 1912 amalgamation of Govan, Partick and Pollokshaws with Glasgow (Maver 2004; confirmed by the supervisor; Govan's baths first appear in",
                   "the facility tables in 1913). Citywide bathers rose only 5.7% in 1913, so the printed",
                   "attendance per 1,000 falls from 1,146 to 953: treat 1913 as a break in both the raw and the",
                   "per-1,000 series. The printed population also drops in 1922 and 1944, so per-1,000 values",
                   "are not strictly comparable across those years either. The 1922 drop is the 1921 census count (1,034,174)",
                   "replacing earlier estimates. The 1944 drop is the Registrar-General's wartime estimate (993,700) replacing the pre-war figure carried forward, as the Medical Officer of Health report for 1945 explains (which year of that series the figure belongs to is not established).")),
        tabPanel("Coverage",
                 p(class = "note",
                   "Years with a plotted value for each series and facility across the whole dataset",
                   "(the year slider does not apply). Gaps are years missing between the first and last year."),
                 downloadButton("dl_cov", "Download coverage table (CSV)", class = "btn-outline-secondary btn-sm"),
                 DTOutput("coverage")),
        tabPanel("Data and checks", DTOutput("preview")),
        tabPanel("About",
                 h5("Source"),
                 p("Glasgow Corporation Baths and Wash-houses Department annual reports, 1891 to 1961,",
                   "scanned and published by the Baths and Wash Houses Historical Archive.",
                   "The archive notes that blank pages were removed from the scans to minimise file size."),
                 p("Source page: ",
                   tags$a(href = ARCHIVE_URL, target = "_blank", rel = "noopener", ARCHIVE_URL)),
                 p("PDF downloads (six volumes):"),
                 tags$ol(lapply(seq_len(nrow(REPORTS)), function(i) {
                   tags$li(tags$a(href = REPORTS$url[i], target = "_blank", rel = "noopener",
                                  REPORTS$label[i]))
                 })),
                 h5("Checks and notes"),
                 p("Every value shown has passed a check: citywide values agree across several reports",
                   "(or were checked on the page scan); facility values sum to the printed total or come within 1% of it,",
                   "with the difference stated. Where reports print a figure differently, a difference of 1% or less takes",
                   "the latest report's figure and a larger one is judged and recorded. The column check_status says which."),
                 p("Notes: money is in whole pounds (pre-decimal). Washers for 1956 are not published.",
                   "Bathers for 1918 rise 32% in one year and washers for 1957 rise 30% after the 1956 gap;",
                   "the 1957 rise is not directly comparable with 1955: the 1956 report (volume 6 p. 83) says wash-house booking was re-organised half way",
                   "through the year, so no wash-house attendance was given. The 1918 rise is not yet explained. The 1946 bathers figure",
                   "was reprinted corrected in the 1956 report; the corrected value is used."),
                 p(FAC_COVERAGE_TEXT,
                   "The per-establishment tables continue in every report; the swimming-pond tables after 1927",
                   "and the wash-house tables after 1928 are not yet extracted. The 1928 wash-house table is included and sums to its printed total. Swimming-pond tables are included for 1900-1927, 1932 and 1956.",
                   "Machine washing is shown as a separate series (1926 to 1928); the printed wash-house totals include it.",
                   "Admission-charge series (pence, citywide) are read from the charges pages; years without a printed charge are gaps, not zeros. The 1939-prices series divide by the Bank of England consumer price index (1915 onwards).",
                   "The temperature series (annual, summer June to August, winter December to February) are not from the reports: they are the Met Office areal mean for Scotland West, not Glasgow alone. The price index is the Bank of England consumer price index (FRED series CPIUKQ).",
                   "Some values were read by eye from the page scans (see check_status).",
                   "The text layer could not validate 31 figures; all were checked against the page scans.",
                   "29 were resolved on the scans. The other 2 (wash-house facility totals for 1910 and 1912) are now",
                   "included: 1910 was read on the page scan and its rows come within 20 washers of the printed total;",
                   "1912 differs by 1 washer. Both differences are stated in check_status."),
                 p("Where to check (PDF page numbers): the yearly summary table is on volume 6 p. 93 (1956 washers",
                   "blank there and a dash on p. 119, 143, 167, 190 and 213; the reason, a booking re-organisation, is on p. 83). The 1946 bathers figure is 3,248,700",
                   "in reports up to 1955 (volume 6 p. 14, 33, 52, 71) and 3,249,930 from the 1956 report (volume 6",
                   "p. 93). The 1912 and 1913 population and rates are on volume 2 p. 97 and 118."))
      )
    )
  )
)

server <- function(input, output, session) {

  # Facility choices follow the selected series: only facilities with data are offered
  fac_choices <- reactive({
    if (length(input$series) == 0) {
      all_fac
    } else {
      avail <- unique(dat$facility[dat$series %in% input$series])
      all_fac[all_fac %in% avail]
    }
  })

  observeEvent(input$series, {
    choices <- fac_choices()
    sel <- intersect(input$fac, choices)
    if (length(sel) == 0 && length(choices) > 0) {
      sel <- if (CITY %in% choices) CITY else choices[1]
    }
    updateSelectizeInput(session, "fac", choices = choices, selected = sel)
  }, ignoreNULL = FALSE)

  # Select every facility that has data for the chosen series
  observeEvent(input$fac_all, {
    updateSelectizeInput(session, "fac", choices = fac_choices(), selected = fac_choices())
  })

  output$fac_hint <- renderUI({
    ch <- fac_choices()
    est <- setdiff(ch, CITY)
    if (length(est) == 0) {
      div(class = "hint",
          "The selected series exists for the whole city only. Choose \u201cSwimmers (swimming ponds)\u201d or ",
          "\u201cWashers (wash-house)\u201d under Series to compare individual establishments.")
    } else {
      div(class = "hint",
          paste0(length(est), " ", if (length(est) == 1) "establishment has" else "establishments have",
                 " data for the selected series", if (CITY %in% ch) " (plus Citywide)." else "."))
    }
  })

  # Year presets
  observeEvent(input$p_pre,  updateSliderInput(session, "yrs",
                                               value = c(y_min, min(BOUNDARY_YEAR - 1L, y_max))))
  observeEvent(input$p_post, updateSliderInput(session, "yrs",
                                               value = c(max(BOUNDARY_YEAR, y_min), y_max)))
  observeEvent(input$p_all,  updateSliderInput(session, "yrs", value = c(y_min, y_max)))

  # Reset all inputs
  observeEvent(input$reset, {
    updateSelectizeInput(session, "series", selected = DEFAULT_SERIES)
    updateSelectizeInput(session, "fac", selected = CITY,
                         choices = all_fac[all_fac %in% unique(dat$facility[dat$series %in% DEFAULT_SERIES])])
    updateSliderInput(session, "yrs", value = c(y_min, y_max))
    updateCheckboxInput(session, "rate", value = FALSE)
    updateCheckboxInput(session, "free_y", value = TRUE)
  })

  filtered <- reactive({
    validate(need(length(input$series) > 0, "Choose at least one series."),
             need(length(input$fac) > 0, "Choose at least one facility."),
             need(!is.null(input$yrs) && !anyNA(input$yrs), "Choose a valid range of years."))
    out <- filter_series(dat, input$series, input$fac, input$yrs)
    if (isTRUE(input$rate)) {
      out <- per_1000(out, dat)
      validate(need(nrow(out) > 0,
                    "Per 1,000 population needs a citywide bathers or washers series and the Citywide facility."))
    }
    validate(need(nrow(out) > 0, "No data for this selection. Not every facility has every series."))
    out
  })

  output$rate_hint <- renderUI({
    if (!isTRUE(input$rate)) return(NULL)
    ok <- any(input$series %in% RATE_SERIES) && CITY %in% input$fac
    if (ok) {
      div(class = "hint", "Shows citywide bathers and washers only; other selections are ignored.")
    } else {
      div(class = "hint hint-warn", "Select Citywide and a bathers or washers series to use this option.")
    }
  })

  output$summary <- renderUI({
    d <- tryCatch(filtered(), error = function(e) NULL)
    if (is.null(d)) return(NULL)
    yrs <- range(d$year, na.rm = TRUE)
    div(class = "stat-row",
        span(class = "stat", strong(format(nrow(d), big.mark = ",")),
             plural(nrow(d), " observation", " observations")),
        span(class = "stat", strong(n_distinct(d$series)), " series"),
        span(class = "stat", strong(n_distinct(d$facility)),
             plural(n_distinct(d$facility), " facility", " facilities")),
        span(class = "stat", strong(yrs[1]), " to ", strong(yrs[2])))
  })

  # plot container height follows the number of stacked series
  output$plot_ui <- renderUI({
    n <- max(1, length(input$series))
    plotlyOutput("plot", height = paste0(min(max(380, 280 * n), 2600), "px"))
  })

  output$plot <- renderPlotly({
    digits <- if (isTRUE(input$rate)) 1 else 0
    # break the line wherever a year is missing, so gaps are not drawn as if they were data;
    # in the per-1,000 view also break it at 1913, 1922 and 1944, where the printed population jumps (rates are not comparable across those years)
    pop_break <- if (isTRUE(input$rate)) c(1913, 1922, 1944) else numeric(0)
    d <- filtered() %>%
      group_by(series, facility) %>%
      arrange(date, .by_group = TRUE) %>%
      mutate(run = cumsum(c(TRUE, diff(year) > 1 | year[-1] %in% pop_break))) %>%
      ungroup() %>%
      mutate(tip = paste0(
        "<b>", facility, "</b><br>",
        "Year ended 31 May ", year, "<br>",
        "Value: ", formatC(value, format = "f", digits = digits, big.mark = ","), "<br>",
        "Check: ", check_status))
    p <- ggplot(d, aes(date, value, colour = facility, group = interaction(facility, run))) +
      geom_line(linewidth = 0.8) +
      geom_point(aes(text = tip), size = 1.8) +
      facet_wrap(~ series, ncol = 1, scales = if (isTRUE(input$free_y)) "free_y" else "fixed") +
      scale_colour_viridis_d(end = 0.9) +
      scale_y_continuous(labels = scales::label_comma()) +
      labs(x = "Year ended 31 May",
           y = if (isTRUE(input$rate)) "Attendances per 1,000 population" else "Value",
           colour = "Facility") +
      theme_minimal(base_size = 12) +
      theme(strip.text = element_text(face = "bold", hjust = 0),
            panel.grid.minor = element_blank())
    suppressWarnings(ggplotly(p, tooltip = "text")) %>%
      layout(legend = list(orientation = "h", x = 0, y = -0.12),
             hoverlabel = list(align = "left")) %>%
      config(displaylogo = FALSE, responsive = TRUE)
  })

  output$coverage <- renderDT({
    datatable(coverage, rownames = FALSE, filter = "top", selection = "none",
              class = "compact stripe hover",
              options = list(pageLength = 15, lengthMenu = c(10, 15, 25, 50, 100),
                             scrollX = TRUE))
  })

  output$dl_cov <- downloadHandler(
    filename = function() paste0("glasgow_baths_coverage_", Sys.Date(), ".csv"),
    content  = function(file) write_csv(coverage, file)
  )

  output$preview <- renderDT({
    d <- filtered()
    digits <- if (isTRUE(input$rate)) 1 else 0
    tbl <- data.frame(
      Facility = d$facility, Year = format(d$date, "%Y"), Series = d$series,
      Value = d$value, Check = d$check_status, Source = d$source,
      check.names = FALSE
    )
    datatable(tbl, rownames = FALSE, filter = "top", selection = "none",
              class = "compact stripe hover",
              options = list(pageLength = 25, lengthMenu = c(10, 25, 50, 100),
                             scrollX = TRUE)) %>%
      formatRound("Value", digits = digits, mark = ",")
  })

  output$dl <- downloadHandler(
    filename = function() paste0("glasgow_baths_selection_", Sys.Date(), ".csv"),
    content  = function(file) write_csv(select(filtered(), -year), file)
  )
}

shinyApp(ui, server)
