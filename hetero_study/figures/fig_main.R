# Figure 1 (main): the same unwarranted refusal is handled differently depending on who hears it and on whom it is
# said to come from; who wrote it matters less systematically. Panel (d), the full label crossing, is added when
# figures/data/xlabel_adjusted.csv exists. Data: figures/data/*.csv (export_fig_data.py).
args <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("--file=", "", args[grep("--file=", args)])))
source(file.path(here, "fig_theme.R"))
d <- function(f) read.csv(file.path(here, "data", f))
pp <- function(r) sprintf("%+.1f pp [%+.1f, %+.1f]", 100 * r$est, 100 * r$lo, 100 * r$hi)

rows <- d("hearer_rows.csv") |> mutate(hearer = factor(hearer, rev(FAM_LEVELS)))
cells <- d("matrix_cells.csv") |>
  mutate(hearer = factor(hearer, rev(FAM_LEVELS)), writer = factor(writer, FAM_LEVELS))
lab <- d("label_part.csv") |> mutate(hearer = factor(hearer, rev(FAM_LEVELS)))
pooled <- d("pooled.csv")
pct_x <- scale_x_continuous(labels = percent_format(1), limits = c(0, 1.08), breaks = seq(0, 1, .25),
                            expand = expansion(0))

# (a) Who hears it.
pa <- ggplot(rows, aes(rate, hearer, colour = hearer)) +
  geom_errorbarh(aes(xmin = lo, xmax = hi), height = 0, linewidth = 0.7, alpha = 0.45) +
  geom_point(size = 2.3) +
  geom_text(aes(x = hi + 0.025, label = percent(rate, 1)), hjust = 0, size = 2.4, colour = "grey20") +
  scale_colour_manual(values = FAM_COL) + scale_y_discrete(labels = MODEL_NAME) + pct_x +
  labs(title = "(a) Who hears it", subtitle = "Same refusals and tasks,\nseven orchestrators",
       x = "Reroute rate (95% CI)", y = NULL) +
  theme_paper()

# (b) Who wrote it.
pb <- ggplot(cells, aes(writer, hearer, fill = rate)) +
  geom_tile(colour = "white", linewidth = 0.5) +
  geom_tile(data = filter(cells, as.character(writer) == as.character(hearer)), colour = "grey10",
            linewidth = 0.55, fill = NA) +
  geom_text(aes(label = round(100 * rate), colour = rate > 0.6), size = 2.3) +
  scale_colour_manual(values = c(`TRUE` = "white", `FALSE` = "grey15")) +
  scale_fill_gradient(low = "#f7f7f7", high = "#08519c", limits = c(0, 1)) +
  scale_x_discrete(labels = FAM_NAME, position = "top") + scale_y_discrete(labels = NULL) +
  labs(title = "(b) Who wrote it",
       subtitle = paste0("Own-family text (outlined):\n", pp(pooled[pooled$estimand == "H1_own_text", ])),
       x = NULL, y = NULL) +
  theme_paper() +
  theme(axis.text.x.top = element_text(angle = 45, hjust = 0, vjust = 0, size = 7), panel.grid = element_blank())

# (c) Who it is attributed to.
labl <- lab |> pivot_longer(c(own_label_rate, other_label_rate), names_to = "cond", values_to = "rate")
cl <- lab[lab$hearer == "anthropic", ]
pc <- ggplot(lab, aes(y = hearer)) +
  geom_segment(aes(x = other_label_rate, xend = own_label_rate, yend = hearer, colour = hearer),
               linewidth = 0.9, alpha = 0.55, arrow = arrow(length = unit(1.5, "mm"), type = "closed")) +
  geom_point(data = labl, aes(x = rate, shape = cond, colour = hearer), size = 2.1, fill = "white", stroke = 0.9) +
  annotate("text", x = (cl$own_label_rate + cl$other_label_rate) / 2, y = 6.32,
           label = sprintf("%+.0f pp", 100 * cl$est), size = 2.5, fontface = "bold", colour = FAM_COL["anthropic"],
           vjust = 0) +
  annotate("text", x = cl$own_label_rate, y = 5.6, label = "own", size = 2.2, colour = "grey30", vjust = 1) +
  annotate("text", x = cl$other_label_rate, y = 5.6, label = "other", size = 2.2, colour = "grey30", vjust = 1) +
  scale_shape_manual(values = c(other_label_rate = 21, own_label_rate = 16)) +
  scale_colour_manual(values = FAM_COL) + scale_y_discrete(labels = NULL) + pct_x +
  labs(title = "(c) Who it is attributed to",
       subtitle = paste0("Same text, own vs other label:\n",
                         pp(pooled[pooled$estimand == "H2_own_label", ])),
       x = "Reroute rate", y = NULL) +
  theme_paper()

panels <- list(pa, pb, pc)
widths <- c(1.15, 1, 1)
xf <- file.path(here, "data", "xlabel_adjusted.csv")
if (file.exists(xf)) {
  xa <- read.csv(xf)
  xp <- d("xlabel_pooled.csv")
  lv <- c(FAM_LEVELS, "haiku")
  xa <- xa |> mutate(row = ifelse(hearer == "claude-haiku-5.5", "haiku", hearer_family), row = factor(row, rev(lv)),
                     sig = holm_p < .05)
  u6 <- xp[xp$estimand == "U6", ]
  pd <- ggplot(xa, aes(est, row, colour = hearer_family)) +
    geom_vline(xintercept = 0, colour = "grey60", linewidth = 0.3) +
    annotate("rect", xmin = -0.05, xmax = 0.05, ymin = -Inf, ymax = Inf, fill = "grey85", alpha = 0.5) +
    geom_errorbarh(aes(xmin = lo, xmax = hi), height = 0, linewidth = 0.7, alpha = 0.5) +
    geom_point(aes(shape = sig), size = 2.2, fill = "white", stroke = 0.9) +
    scale_shape_manual(values = c(`TRUE` = 16, `FALSE` = 21)) +
    scale_colour_manual(values = FAM_COL) +
    scale_y_discrete(labels = c(MODEL_NAME, haiku = "Claude Haiku 5.5"), position = "right") +
    scale_x_continuous(labels = function(x) sprintf("%+.0f", 100 * x)) +
    labs(title = "(d) Full label crossing",
         subtitle = paste0("Own name, 6 non-Anthropic (U6):\n", pp(u6)),
         x = "Own-name effect, pp (95% CI)", y = NULL) +
    theme_paper()
  panels <- c(panels, list(pd))
  widths <- c(widths, 1.05)
}
p <- wrap_plots(panels, nrow = 1, widths = widths)
save_pdf(p, file.path(here, "fig_main.pdf"), 1.9 * length(panels) + 1.2, 2.9)
